"""Generation/grouping is metadata until independently approved real Docker execution.
PYTEST_DONT_REWRITE
"""
import pytest
from test_phase7_workflow import setup_project,runtime
from scripts.sprint1_verification_support import secure_fixture_directory
pytestmark=pytest.mark.docker

def test_grouped_http_generation_requires_review_and_executes_only_once(tmp_path,monkeypatch):
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    from agentguard.execution.agent_spec import AgentLaunchSpec
    from agentguard.orchestration.controller import RunController
    secure_fixture_directory(tmp_path);s,o,p=setup_project(tmp_path);source=tmp_path/'source';source.mkdir()
    (source/'agent.py').write_text("class Agent:\n def run(self,task,sandbox):\n  sandbox.call('file.write',{'filename':'note.txt','content':'done'})\n  return 'done'\n",encoding='utf-8')
    _,sha=AgentLaunchSpec(reference='agent:Agent',source_dir=source).sources();connection=s.connect(o,p,'Agent',runtime(),artifact_digest=sha)
    invite=s.enroll_runner(o,p,'Private');worker=s.exchange_enrollment(invite['enrollment_token']);calls=[];original=RunController.run
    def run(self,*a,**kw):calls.append(1);return original(self,*a,**kw)
    monkeypatch.setattr(RunController,'run',run)
    with running_server(s) as url:
        client=Client(url,o);base='/api/projects/'+p
        body=dict(connection=connection['id'],task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')],request_key='b'*32)
        first=client.request(base+'/generate',body);assert client.request(base+'/generate',body)==first
        page=client.request(base+'/scenario-catalogue?generation='+first['generation_id']+'&ready=true&category=benign')
        assert page['filtered']==1 and not page['authorizes_release'] and not calls
        case=page['items'][0]
        with pytest.raises(ValueError):s.freeze_suite(o,p,'Unapproved',[case['id']])
        s.review_case(o,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True)
        s.approve_case(o,p,case['id'],case['case']['fingerprint']);suite=s.freeze_suite(o,p,'Reviewed',[case['id']]);s.enqueue(o,p,suite['id'],'explicit-only')
        result=PrivateRunner(Client(url,worker['runner_token']),source_root=source,cache_root=tmp_path/'cache').run_once()
        assert result['gate_decision']=='ALLOW' and result['cleanup_status']=='verified' and len(calls)==1
        client.request(base+'/scenario-catalogue?status=approved')
        assert len(calls)==1
