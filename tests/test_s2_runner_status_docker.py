"""Real Docker execution count is unchanged by status queries.
PYTEST_DONT_REWRITE: synthetic credentials and leases.
"""
import pytest
from test_phase7_workflow import setup_project
from test_phase7_queue import runner
from test_phase7_docker import prepare
from scripts.sprint1_verification_support import secure_fixture_directory

pytestmark=pytest.mark.docker


def test_status_does_not_run_or_recover_real_agent(tmp_path,monkeypatch):
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    from agentguard.management.cache import EvidenceCache
    from agentguard.orchestration.controller import RunController
    secure_fixture_directory(tmp_path)
    service,owner,project=setup_project(tmp_path)
    source=tmp_path/'source';source.mkdir()
    (source/'agent.py').write_text("class Agent:\n def run(self,task,sandbox):\n  sandbox.call('file.write',{'filename':'note.txt','content':'done'})\n  return 'done'\n")
    _,suite=prepare(service,owner,project,source);worker=runner(service,owner,project)
    job=service.enqueue(owner,project,suite['id'],'status-proof')
    invocations=[];original=RunController.run
    def observed(self,*args,**kwargs):
        invocations.append(1);return original(self,*args,**kwargs)
    monkeypatch.setattr(RunController,'run',observed)
    with running_server(service) as url:
        client=Client(url,worker['runner_token'])
        assert client.request('/api/runner/status')['status']['execution']=='not_observed'
        assert not invocations
        result=PrivateRunner(client,source_root=source,cache_root=tmp_path/'cache').run_once()
        assert result['id']==job['id'] and result['gate_decision']=='ALLOW'
        for _ in range(3):
            status=client.request('/api/runner/status')['status']
            local=EvidenceCache.inspect(tmp_path/'cache',server=url,credential=worker['runner_token'])
            assert status['delivery']=='not_reported' and not status['authorizes_release']
            assert local['records'][0]['state']=='acknowledged'
    assert len(invocations)==1
