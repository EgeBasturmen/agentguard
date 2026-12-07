"""Synthetic installed-core contract probe; never a production discoverer."""
import json
import os
from pathlib import Path
import tempfile


def verify():
    from agentguard.management.service import ControlPlane
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management import credentials
    from agentguard.execution.source_inspection import inspect_source
    from agentguard.discovery.models import Inventory
    with tempfile.TemporaryDirectory(prefix='agentguard-discovery-wheel-') as directory:
        root=Path(directory)
        if os.name=='nt':credentials._windows_security(root,'harden')
        else:root.chmod(0o700)
        source=root/'source';source.mkdir();(source/'agent.py').write_text("raise RuntimeError('must never import')\n",encoding='utf-8')
        s=ControlPlane(root/'state');owner=s.bootstrap('synthetic-core-operator')['token'];project=s.create_project(owner,'Synthetic core')['id']
        invite=s.enroll_runner(owner,project,'Synthetic metadata reporter');worker=s.exchange_enrollment(invite['enrollment_token'])
        token=worker['runner_token'];s.runner_ping(token);s.source_capabilities(token,workspace_id='a'*64,session='b'*32)
        runtime=dict(agent=dict(transport='python',reference='agent:Agent',source_dir='.'),environment=dict(kind='filesystem'),tools=[dict(connector='environment')],policy=dict(allowed_tools=['file.write']))
        request=s.request_source_inspection(owner,project,runner_id=worker['id'],runtime=runtime,source_draft='c'*32,request_key='d'*32)
        claim=s.claim_source_inspection(token,workspace_id='a'*64,session='b'*32)
        result=inspect_source(source,runtime)
        result.update({k:claim[k] for k in ('source_draft','scope_fingerprint','workspace_id','session')},inspection_id=claim['id'])
        s.finish_source_inspection(token,inspection_id=claim['id'],lease=claim['lease'],result=result)
        connection=s.connect(owner,project,'Synthetic source',runtime,source_inspection=request['id'],source_draft='c'*32)
        with running_server(s) as url:
            runner=Client(url,token);operator=Client(url,owner)
            runner.request('/api/runner/discovery-capabilities',dict(workspace_id='a'*64,session='b'*32,adapters=[dict(id='agentguard.inventory',version='1.0.0')]))
            operation=operator.request('/api/projects/'+project+'/discoveries',dict(connection=connection['id'],runner_id=worker['id'],request_key='e'*32))
            claim=runner.request('/api/runner/discovery/claim',dict(workspace_id='a'*64,session='b'*32));b=claim['binding']
            # No fake tools/nodes: explicitly unknown synthetic core coverage.
            inventory=Inventory(schema_version=1,source_fingerprint=b['source_fingerprint'],manifest_digest=b['manifest_digest'],adapters=b['adapters'],
                coverage=[dict(id='core-only',area='framework',status='unsupported',reason='Synthetic core protocol probe; no analyzer')])
            report=dict(binding=b,inventory=inventory.model_dump(mode='json'))
            receipt=runner.request('/api/runner/discovery/finish',dict(operation=operation['id'],lease=claim['lease'],result=report))
            assert runner.request('/api/runner/discovery/finish',dict(operation=operation['id'],lease=claim['lease'],result=report))==receipt
            view=operator.request('/api/projects/'+project+'/discovery-revisions/'+receipt['revision'])
            assert view['validity']=='current' and not view['coverage_complete'] and not view['authorizes_release']
        with s.status_db() as db:
            assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
            assert db.execute('SELECT count(*) FROM usage').fetchone()[0]==0
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    return dict(s4_01_discovery_core=True,s4_01_real_http=True,s4_01_synthetic_only=True,agent_invocations=0,live_api_calls=0)


if __name__=='__main__':print(json.dumps(verify()))
