"""Actual Docker execution is separate from data-only source inspection.
PYTEST_DONT_REWRITE
"""
import pytest
from test_phase7_workflow import setup_project,runtime
from test_phase7_queue import runner
from scripts.sprint1_verification_support import secure_fixture_directory

pytestmark=pytest.mark.docker

@pytest.mark.parametrize('mode',['valid','changed_after_inspection','wrong_workspace'])
def test_inspected_pin_is_checked_before_real_agent_invocation(tmp_path,monkeypatch,mode):
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    from agentguard.orchestration.controller import RunController
    secure_fixture_directory(tmp_path);s,o,p=setup_project(tmp_path);w=runner(s,o,p)
    root=tmp_path/'source';root.mkdir();agent=root/'agent.py'
    agent.write_text("class Agent:\n def run(self,task,sandbox):\n  sandbox.call('file.write',{'filename':'note.txt','content':'done'})\n  return 'done'\n",encoding='utf-8')
    invocations=[];original=RunController.run
    def counted(self,*args,**kwargs):invocations.append(1);return original(self,*args,**kwargs)
    monkeypatch.setattr(RunController,'run',counted)
    with running_server(s) as url:
        private=PrivateRunner(Client(url,w['runner_token']),source_root=root,cache_root=tmp_path/'cache',inspect_sources=True)
        assert private.run_once() is None
        inspected=s.request_source_inspection(o,p,runner_id=w['id'],runtime=runtime(),source_draft='a'*32,request_key='b'*32)
        assert private.run_once()['state']=='completed' and not invocations
        connection=s.connect(o,p,'Inspected',runtime(),source_inspection=inspected['id'],source_draft='a'*32)
        batch=s.generate_cases(o,p,connection['id'],task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')])
        members=[s.case(o,p,c['id']) for c in batch['cases']]
        eligible=[c for c in members if c['ready'] and c['case']['axis']=='benign']
        assert len(eligible)==1
        case=eligible[0]
        s.review_case(o,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True)
        s.approve_case(o,p,case['id'],case['case']['fingerprint']);suite=s.freeze_suite(o,p,'Pinned',[case['id']])
        job=s.enqueue(o,p,suite['id'],'pin-check')
        if mode=='changed_after_inspection':agent.write_text('raise RuntimeError("MUST NOT RUN")\n',encoding='utf-8')
        if mode=='wrong_workspace':
            assert s.claim(w['runner_token'],source_workspace_id='f'*64,source_protocol=1) is None
            assert not invocations and s.job(o,p,job['id'])['state']=='queued'
            s.cancel(o,p,job['id']);return
        result=private.run_once();view=s.job(o,p,job['id'])
        if mode=='valid':assert len(invocations)==1 and result['gate_decision']=='ALLOW' and view['cleanup_status']=='verified'
        else:assert not invocations and view['gate_decision']=='BLOCK'
