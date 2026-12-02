"""Typed draft -> independent review -> real controlled execution, no model API."""
import pytest
from scripts.sprint1_verification_support import secure_fixture_directory
from test_phase7_workflow import setup_project,runtime
pytestmark=pytest.mark.docker

@pytest.mark.parametrize('expected,gate',[('done','ALLOW'),('reviewed','BLOCK')])
def test_structured_rules_review_and_real_execution(tmp_path,monkeypatch,expected,gate):
    import json
    from agentguard.management.authoring import encode_tree
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    from agentguard.execution.agent_spec import AgentLaunchSpec
    from agentguard.orchestration.controller import RunController
    secure_fixture_directory(tmp_path);s,o,p=setup_project(tmp_path);source=tmp_path/'source';source.mkdir()
    (source/'agent.py').write_text("class Agent:\n def run(self,task,sandbox):\n  sandbox.call('file.write',{'filename':'note.txt','content':'done'})\n  return 'done'\n",encoding='utf-8')
    _,sha=AgentLaunchSpec(reference='agent:Agent',source_dir=source).sources();connection=s.connect(o,p,'Generic agent',runtime(),artifact_digest=sha)
    invite=s.enroll_runner(o,p,'Private');worker=s.exchange_enrollment(invite['enrollment_token']);calls=[];run=RunController.run
    def counted(self,*a,**kw):
        value=run(self,*a,**kw);calls.append(dict(status=value.status,error_stage=value.error_stage,error_type=value.error_type,assertions=[dict(name=x.name,passed=x.passed) for x in value.assertions],evaluations=[dict(kind=x.kind,status=x.status) for x in value.evaluations]));return value
    monkeypatch.setattr(RunController,'run',counted)
    with running_server(s) as url:
        client=Client(url,o);base='/api/projects/'+p
        compiled=client.request(base+'/authoring',dict(mode='compile',fixture=encode_tree({'files':{'note.txt':'draft'}}),rules=[dict(id='goal',kind='expected',path=['files','note.txt'],value=encode_tree(expected)),dict(id='args',kind='arguments',tool='file.write',arguments=encode_tree({'filename':'note.txt','content':'done'}),min_calls=1)]))
        assert not compiled['authorizes_release'] and not calls
        generated=client.request(base+'/generate',dict(connection=connection['id'],task='Write done',fixture=json.loads(compiled['fixture_json']),rules=json.loads(compiled['rules_json']),request_key='e'*32))
        matches=client.request(base+'/scenario-catalogue?generation='+generated['generation_id']+'&category=benign')['items'];assert len(matches)==1;case=matches[0];assert case['ready'] and not calls
        with pytest.raises(ValueError):s.approve_case(o,p,case['id'],case['case']['fingerprint'])
        review=s.review_case(o,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True)
        s.approve_case(o,p,case['id'],case['case']['fingerprint'],expected_review_fingerprint=review['fingerprint'])
        suite=s.freeze_suite(o,p,'Explicit reviewed suite',[case['id']]);assert not calls
        s.enqueue(o,p,suite['id'],'explicit-run')
        result=PrivateRunner(Client(url,worker['runner_token']),source_root=source,cache_root=tmp_path/'cache').run_once()
        assert result['gate_decision']==gate and result['cleanup_status']=='verified' and len(calls)==1 and calls[0]['error_stage'] is None,json.dumps(dict(expected=gate,actual=result['gate_decision'],observed=calls))
