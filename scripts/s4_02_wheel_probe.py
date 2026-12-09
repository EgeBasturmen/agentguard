"""Installed production parser worker; synthetic source, no framework execution."""
import json
from pathlib import Path
import tempfile


def verify():
    from agentguard.discovery.worker import bounded_analyze
    with tempfile.TemporaryDirectory(prefix='agentguard-static-wheel-') as directory:
        marker=Path(directory)/'must-not-exist'
        code=('from agents import Agent as SDKAgent\n'
              f'open({str(marker)!r}, "w").write("PRIVATE_LITERAL_CANARY")\n'
              'class Agent: pass\nassistant = SDKAgent()\n')
        result=bounded_analyze({'agent.py':code.encode()},reference='agent:Agent')
        assert any(f['kind']=='construction' and f.get('framework')=='openai_agents' for f in result['findings'])
        assert any(f['kind']=='entrypoint' for f in result['findings'])
        assert not marker.exists() and 'PRIVATE_LITERAL_CANARY' not in json.dumps(result)
        from agentguard.management.service import ControlPlane
        from agentguard.management.http import running_server
        from agentguard.management.client import Client
        from agentguard.management.runner import PrivateRunner
        from agentguard.management import credentials
        from agentguard.execution.source_inspection import inspect_source,workspace_identity
        import os
        root=Path(directory)
        if os.name=='nt':credentials._windows_security(root,'harden')
        else:root.chmod(0o700)
        source=root/'source';source.mkdir();(source/'agent.py').write_text(code,encoding='utf-8')
        workspace=workspace_identity(source);session='b'*32
        s=ControlPlane(root/'state');owner=s.bootstrap('synthetic-static-operator')['token']
        project=s.create_project(owner,'Synthetic static producer')['id']
        invitation=s.enroll_runner(owner,project,'Synthetic private runner')
        runner=s.exchange_enrollment(invitation['enrollment_token']);token=runner['runner_token']
        s.runner_ping(token);s.source_capabilities(token,workspace_id=workspace,session=session)
        runtime=dict(agent=dict(transport='python',reference='agent:Agent',source_dir='.'),environment=dict(kind='filesystem'),tools=[dict(connector='environment')],policy=dict(allowed_tools=['file.write']))
        inspection=s.request_source_inspection(owner,project,runner_id=runner['id'],runtime=runtime,source_draft='c'*32,request_key='d'*32)
        claim=s.claim_source_inspection(token,workspace_id=workspace,session=session)
        inspected=inspect_source(source,runtime)
        inspected.update({k:claim[k] for k in ('source_draft','scope_fingerprint','workspace_id','session')},inspection_id=claim['id'])
        s.finish_source_inspection(token,inspection_id=claim['id'],lease=claim['lease'],result=inspected)
        connection=s.connect(owner,project,'Synthetic static source',runtime,source_inspection=inspection['id'],source_draft='c'*32)
        s.discovery_capabilities(token,workspace_id=workspace,session=session,adapters=[dict(id='agentguard.static_python',version='1.0.0')])
        operation=s.request_discovery(owner,project,connection=connection['id'],runner_id=runner['id'],request_key='e'*32)
        with running_server(s) as url:
            worker=PrivateRunner(Client(url,token),source_root=source,cache_root=root/'cache',inspect_sources=True,discover_sources=True)
            worker.inspection_session=session
            delivered=worker.run_once()
            assert delivered['id']==operation['id'] and delivered['accepted'] is True
            assert not delivered['agent_invoked'] and not delivered['authorizes_release']
            operator=Client(url,owner)
            current=operator.request('/api/projects/'+project+'/discoveries/'+operation['id'])
            revision=operator.request('/api/projects/'+project+'/discovery-revisions/'+current['revision'])
            assert revision['binding']['connection']==connection['id'] and revision['validity']=='current'
            assert not revision['authorizes_release'] and not revision['behavioral_evidence']
            assert any(f['kind']=='python.construction' for f in revision['inventory']['findings'])
        assert not marker.exists() and 'PRIVATE_LITERAL_CANARY' not in json.dumps(revision)
        with s.status_db() as db:
            assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
            assert db.execute('SELECT count(*) FROM usage').fetchone()[0]==0
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    return dict(s4_02_static_worker=True,s4_02_static_producer=True,s4_02_real_http=True,s4_02_source_not_executed=True,s4_02_runtime_instances_observed=False)


if __name__=='__main__':print(json.dumps(verify()))
