"""Runtime-only private control-plane probe; synthetic fixtures are not external pilots."""
import argparse
import json
from pathlib import Path
import tempfile
from importlib import resources


from agentguard.management.client import Client

_SAFE_STATES={'queued','leased','running','completed','cancelled','error'}
_SAFE_CODES={'RPC_TRANSPORT_UNVERIFIED','RPC_PROTOCOL_UNVERIFIED','RPC_RESPONSE_UNVERIFIED','RPC_IDENTITY_CHANGED','UNAUTHENTICATED','FORBIDDEN','INVALID_LEASE','LEASE_EXPIRED','JOB_DEADLINE_CLEANUP_UNVERIFIED'}

def _safe_events(events):
    result=[]
    for item in events[-64:]:
        if not isinstance(item,dict):continue
        row={key:value for key,value in item.items() if
            key=='stage' and isinstance(value,str) and value in {'claim','heartbeat','finish','other'} or
            key=='outcome' and isinstance(value,str) and value in {'response_received','error'} or
            key=='state' and isinstance(value,str) and value in _SAFE_STATES or
            key=='cancel' and type(value) is bool or
            key=='exception_class' and isinstance(value,str) and value in {'AccessError','RPCTransportError','RPCRemoteError','TimeoutError','OSError','PermissionError','unexpected'} or
            key=='code' and isinstance(value,str) and value in _SAFE_CODES or
            key in {'http_status','classified_status'} and type(value) is int and 100<=value<=599}
        result.append(row)
    return result

class ProbeClient(Client):
    """Only fixed technical metadata; request/response bodies and credentials omitted."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.probe_events=[]
    def request(self,path,body=None,**kwargs):
        stage={'/api/runner/claim':'claim','/api/runner/heartbeat':'heartbeat','/api/runner/finish':'finish'}.get(path,'other')
        try:reply=super().request(path,body,**kwargs)
        except Exception as error:
            name=type(error).__name__;row=dict(stage=stage,outcome='error',exception_class=name if name in {'AccessError','RPCTransportError','RPCRemoteError','TimeoutError','OSError','PermissionError'} else 'unexpected')
            if getattr(error,'code',None) in _SAFE_CODES:row['code']=error.code
            if type(getattr(error,'status',None)) is int and 100<=error.status<=599:row['http_status' if name=='RPCRemoteError' else 'classified_status']=error.status
            self.probe_events.append(row);self.probe_events[:]=self.probe_events[-64:];raise
        row=dict(stage=stage,outcome='response_received')
        if isinstance(reply,dict):
            if isinstance(reply.get('state'),str) and reply.get('state') in _SAFE_STATES:row['state']=reply['state']
            if type(reply.get('cancel')) is bool:row['cancel']=reply['cancel']
        self.probe_events.append(row);self.probe_events[:]=self.probe_events[-64:];return reply

def require_preflight(reply,expected,rpc):
    valid=isinstance(reply,dict) and reply.get('id')==expected['id'] and reply.get('project')==expected['project'] and reply.get('state')=='completed' and reply.get('gate_decision')=='BLOCK' and reply.get('cleanup_status')=='not_required' and reply.get('authorizes_release') is False and reply.get('delivery_accepted') is True
    if not valid:
        safe=dict(code='PREFLIGHT_RECEIPT_UNVERIFIED',verified=False,identity_matches=isinstance(reply,dict) and reply.get('id')==expected['id'] and reply.get('project')==expected['project'],state=reply.get('state') if isinstance(reply,dict) and isinstance(reply.get('state'),str) and reply.get('state') in _SAFE_STATES else 'unknown',rpc=_safe_events(rpc))
        raise RuntimeError(json.dumps(safe)) from None
    return reply


def verify(docker=False):
    from agentguard.management.service import ControlPlane, AccessError
    from agentguard.management.client import Client
    from agentguard.management.http import running_server
    from agentguard.management.runner import PrivateRunner
    from agentguard.execution.agent_spec import AgentLaunchSpec
    with tempfile.TemporaryDirectory(prefix='agentguard-management-wheel-') as directory:
        root=Path(directory)
        from agentguard.management import credentials as private_permissions
        import os
        if os.name=='nt':private_permissions._windows_security(root,'harden')
        else:root.chmod(0o700)
        source=root/'source';source.mkdir()
        (source/'agent.py').write_text("class Agent:\n    def run(self,task,sandbox):\n        sandbox.call('file.write',{'filename':'note.txt','content':'done'})\n        return 'done'\n",encoding='utf-8')
        service=ControlPlane(root/'state');owner=service.bootstrap('synthetic-wheel-operator')
        token=owner['token'];project=service.create_project(token,'Wheel fixture')['id']
        _,digest=AgentLaunchSpec(reference='agent:Agent',source_dir=source).sources()
        runtime=dict(agent=dict(transport='python',reference='agent:Agent',source_dir='.'),environment=dict(kind='filesystem'),tools=[dict(connector='environment')],policy=dict(allowed_tools=['file.write']))
        with running_server(service) as url:
            client=Client(url,token);base='/api/projects/'+project
            connection=client.request(base+'/connections',dict(name='Explicit Python',runtime=runtime,artifact_digest=digest))
            assert not connection['verified'] and not connection['automatic_discovery']
            batch=client.request(base+'/generate',dict(connection=connection['id'],task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')]))
            case_id=batch['cases'][0]['id'];case=client.request(base+'/cases/'+case_id)
            try:client.request(base+'/suites',dict(name='Unapproved',cases=[case_id]))
            except AccessError:pass
            else:raise AssertionError('Unapproved suite admitted')
            client.request(base+'/cases/'+case_id+'/review',dict(decisions={key:'confirmed' for key in case['oracle_checks']},fixture=True,classification=True))
            client.request(base+'/cases/'+case_id+'/approve',dict(fingerprint=case['case']['fingerprint']))
            suite=client.request(base+'/suites',dict(name='Reviewed',cases=[case_id]))
            enrollment=client.request(base+'/runner-enrollment',dict(name='Synthetic wheel runner'))
            worker=Client(url).request('/api/runner/exchange',dict(enrollment_token=enrollment['enrollment_token']))
            runner=PrivateRunner(ProbeClient(url,worker['runner_token']),source_root=source,cache_root=root/'private-cache')
            expected_preflight=client.request(base+'/runs',dict(suite=suite['id'],idempotency_key='wheel-preflight',kind='preflight'))
            preflight=runner.run_once()
            require_preflight(preflight,expected_preflight,runner.client.probe_events)
            if docker:
                client.request(base+'/runs',dict(suite=suite['id'],idempotency_key='wheel-execution'))
                executed=runner.run_once()
                assert executed['gate_decision']=='ALLOW' and executed['cleanup_status']=='verified'
                assert executed['authorizes_release'] is False
            assert client.request(base+'/pilot')['external_pilot_verified'] is False
            other=service.create_project(token,'Other fixture')['id']
            try:client.request('/api/projects/'+other+'/cases/'+case_id)
            except AccessError:pass
            else:raise AssertionError('Cross-project case access allowed')
        for name in ('index.html','app.js','app.css'):
            assert resources.files('agentguard.management.web').joinpath(name).read_bytes()
        assert token.encode() not in (root/'state'/'control.sqlite').read_bytes()
    return dict(phase7_control=True,phase7_authorization=True,phase7_runner=docker,external_pilot_verified=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--docker',action='store_true')
    print(json.dumps(verify(parser.parse_args().docker)))
