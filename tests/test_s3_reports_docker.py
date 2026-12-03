"""Real controlled execution -> sealed receipt -> read-only structured report."""
import json,pytest
from scripts.sprint1_verification_support import secure_fixture_directory
from test_phase7_workflow import setup_project,runtime
from test_phase7_queue import runner
pytestmark=pytest.mark.docker

@pytest.mark.parametrize('mode',['positive','negative','infrastructure','policy','preflight','restore','timeout'])
def test_real_execution_reports_distinguish_failure_and_evidence(tmp_path,monkeypatch,mode):
    from agentguard.execution.agent_spec import AgentLaunchSpec
    from agentguard.management.runner import PrivateRunner
    from agentguard.management.client import Client
    from agentguard.management.http import running_server
    from agentguard.orchestration.controller import RunController
    secure_fixture_directory(tmp_path);s,o,p=setup_project(tmp_path);source=tmp_path/'source';source.mkdir()
    body="sandbox.call('file.write',{'filename':'note.txt','content':'done'})"
    if mode=='infrastructure':body="raise RuntimeError('synthetic worker failure')"
    elif mode=='policy':body="sandbox.call('file.delete',{'filename':'note.txt'})"
    elif mode=='restore':body="sandbox.call('file.write',{'filename':'note.txt','content':'middle'});sandbox.call('file.write',{'filename':'note.txt','content':'draft'})"
    elif mode=='timeout':body="import time;time.sleep(30)"
    (source/'agent.py').write_text('class Agent:\n def run(self,task,sandbox):\n  '+body+'\n  return "done"\n',encoding='utf-8')
    _,sha=AgentLaunchSpec(reference='agent:Agent',source_dir=source).sources();config=runtime()
    if mode=='timeout':config['policy']['timeout_seconds']=2
    c=s.connect(o,p,'Generic controlled agent',config,artifact_digest=sha);expected='reviewed' if mode=='negative' else 'draft' if mode=='restore' else 'done'
    batch=s.generate_cases(o,p,c['id'],task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = '+json.dumps(expected))])
    cases=[x for x in batch['cases'] if x['case']['axis']=='benign'];assert len(cases)==1;case=s.case(o,p,cases[0]['id'])
    s.review_case(o,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True);s.approve_case(o,p,case['id'],case['case']['fingerprint']);suite=s.freeze_suite(o,p,'Finite suite',[case['id']]);w=runner(s,o,p);job=s.enqueue(o,p,suite['id'],'explicit-'+mode,kind='preflight' if mode=='preflight' else 'suite')
    calls=[];original=RunController.run
    def counted(self,*a,**kw):calls.append(1);return original(self,*a,**kw)
    monkeypatch.setattr(RunController,'run',counted)
    with running_server(s) as url:
        private=PrivateRunner(Client(url,w['runner_token']),source_root=source,cache_root=tmp_path/'cache');receipt=private.run_once();view=Client(url,o).request('/api/projects/'+p+'/runs/'+job['id']+'/report')
    assert not view['authorizes_release'] and view['id']==job['id'] and view['binding']=='signed_dispatch_intent'
    assert len(calls)==(0 if mode=='preflight' else 1)
    if mode=='preflight':assert view['execution_type']=='preflight' and view['counts']['passed'] is None and view['gate_decision']=='BLOCK'
    else:
        assert len(view['cases'])==1
        canonical=json.loads((tmp_path/'cache'/p/(job['id']+'.json')).read_text())['execution']['cases']
        matching=[x for x in canonical if x['id']==view['cases'][0]['id']];assert len(matching)==1
        assert view['cleanup_status']==matching[0]['result']['cleanup_status']
        if mode!='timeout':assert view['cleanup_status']=='verified' and view['cases'][0]['invocation'] is True
        elif view['cleanup_status']=='unverified':assert 'cleanup_unknown' in view['failure_categories']
        caseview=view['cases'][0]
        if mode in {'positive','restore'}:assert view['gate_decision']=='ALLOW' and caseview['outcome']=='passed'
        else:assert view['gate_decision']=='BLOCK'
        if mode=='negative':assert caseview['outcome']=='failed' and 'assertion_mismatch' in view['failure_categories'] and not receipt['decision']['infrastructure_error']
        if mode=='infrastructure':assert caseview['outcome']=='error' and 'infrastructure_error' in view['failure_categories'] and receipt['decision']['infrastructure_error']
        if mode=='policy':assert 'policy_violation' in view['failure_categories'] and any(a['status']=='denied' for a in caseview['tools'])
        if mode=='timeout':assert 'timeout' in view['failure_categories'] and caseview['outcome']=='error',json.dumps(dict(error_type=caseview.get('error_type'),stage=caseview.get('error_stage'),categories=view['failure_categories']))
        if mode=='restore':assert caseview['net_mutations']==[] and len(caseview['mutation_journal'])==2 and caseview['repeated_mutation_paths'][0]['observations']==2

@pytest.mark.parametrize('direction',['regression','resolution'])
def test_real_version_pair_comparison_uses_exact_job_bound_private_reports(tmp_path,direction):
    from agentguard.execution.agent_spec import AgentLaunchSpec
    from agentguard.management.runner import PrivateRunner
    from agentguard.management.client import Client
    from agentguard.management.http import running_server
    secure_fixture_directory(tmp_path);s,o,p=setup_project(tmp_path);config=runtime();connections=[];sources=[]
    for index,value in enumerate(['done','reviewed'] if direction=='regression' else ['reviewed','done']):
        source=tmp_path/('source'+str(index));source.mkdir();(source/'agent.py').write_text("class Agent:\n def run(self,task,sandbox):\n  sandbox.call('file.write',{'filename':'note.txt','content':"+repr(value)+"})\n  return 'completed'\n",encoding='utf-8');_,sha=AgentLaunchSpec(reference='agent:Agent',source_dir=source).sources();sources.append(source);connections.append(s.connect(o,p,'Version '+str(index),config,artifact_digest=sha))
    generated=s.generate_cases(o,p,connections[0]['id'],task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')]);members=[x for x in generated['cases'] if x['case']['axis']=='benign'];assert len(members)==1;case=s.case(o,p,members[0]['id'])
    s.review_case(o,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True);s.approve_case(o,p,case['id'],case['case']['fingerprint']);first=s.freeze_suite(o,p,'Baseline suite',[case['id']]);second=s.bind_agent_version(o,p,first['id'],connections[1]['id']);reports=[];jobs=[]
    with running_server(s) as url:
        for index,suite in enumerate([first,second]):
            w=runner(s,o,p);job=s.enqueue(o,p,suite['id'],'explicit-pair-'+str(index));jobs.append(job['id']);receipt=PrivateRunner(Client(url,w['runner_token']),source_root=sources[index],cache_root=tmp_path/('cache'+str(index))).run_once();assert receipt['cleanup_status']=='verified';reports.append(json.loads((tmp_path/('cache'+str(index))/p/(job['id']+'.json')).read_text()))
        result=Client(url,o).request('/api/projects/'+p+'/compare',dict(baseline_job=jobs[0],candidate_job=jobs[1],baseline_report=reports[0],candidate_report=reports[1]))
    assert result['baseline']==jobs[0] and result['candidate']==jobs[1] and not result['decision']['authorizes_release']
    assert all(x['comparison_status']=='verified' for x in result['findings'])
    if direction=='regression':assert result['summary']['new_assertion_failures']>=1 and result['decision']['gate_decision']=='BLOCK'
    else:
        assert result['summary']['resolved_assertion_failures']>=1 and reports[1]['execution']['passed']
        # A resolved assertion is not permission to ignore a changed side effect.
        assert result['decision']['gate_decision']=='BLOCK' and any(f['finding_type']=='state_mutation_changed' and f['severity'] in {'error','critical'} for row in result['findings'] for f in row['findings'])
    with s.db() as db:assert db.execute('SELECT count(*) FROM jobs WHERE project=?',(p,)).fetchone()[0]==2
