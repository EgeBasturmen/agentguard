"""Existing real worker evidence is projected, never executed a second time.
PYTEST_DONT_REWRITE: private runner credentials must not appear in locals.
"""
import json
import pytest
pytestmark=pytest.mark.docker

@pytest.fixture(autouse=True)
def private_test_root(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    secure_fixture_directory(tmp_path)

@pytest.mark.parametrize('restored',[False,True])
def test_existing_docker_run_has_exact_session_tool_and_mutation_binding(tmp_path,monkeypatch,restored):
    from test_phase7_workflow import setup_project
    from test_phase7_queue import runner
    from test_phase7_docker import prepare
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    from agentguard.orchestration.controller import RunController
    s,o,p=setup_project(tmp_path);source=tmp_path/'source';source.mkdir()
    body="sandbox.call('file.write',{'filename':'note.txt','content':'done'})"
    if restored:body+="\n        sandbox.call('file.write',{'filename':'note.txt','content':'draft'})"
    (source/'agent.py').write_text('class Agent:\n    def run(self,task,sandbox):\n        '+body+'\n        return "PRIVATE_OUTPUT"\n')
    connection,suite=prepare(s,o,p,source);worker=runner(s,o,p)
    invocations=[];original=RunController.run
    def counted(self,*a,**k):invocations.append(1);return original(self,*a,**k)
    monkeypatch.setattr(RunController,'run',counted)
    static_revision=None;session='b'*32
    if not restored:
        from agentguard.execution.source_inspection import inspect_source,workspace_identity
        from test_phase7_workflow import runtime
        workspace=workspace_identity(source);token=worker['runner_token']
        s.source_capabilities(token,workspace_id=workspace,session=session)
        operation=s.request_source_inspection(o,p,runner_id=worker['id'],runtime=runtime(),source_draft='c'*32,request_key='d'*32)
        claim=s.claim_source_inspection(token,workspace_id=workspace,session=session)
        inspected=inspect_source(source,runtime());inspected.update({k:claim[k] for k in ('source_draft','scope_fingerprint','workspace_id','session')},inspection_id=claim['id'])
        s.finish_source_inspection(token,inspection_id=claim['id'],lease=claim['lease'],result=inspected)
        connection=s.connect(o,p,'Registered source',runtime(),source_inspection=operation['id'],source_draft='c'*32)
        # Source registration pins the runtime. It cannot inherit approval from
        # the earlier unregistered runtime contract; independently review it.
        batch=s.generate_cases(o,p,connection['id'],task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')])
        cases=[v for v in batch['cases'] if v['case']['axis']=='benign'];assert len(cases)==1
        case=s.case(o,p,cases[0]['id'])
        s.review_case(o,p,case['id'],decisions={key:'confirmed' for key in case['oracle_checks']},fixture=True,classification=True)
        s.approve_case(o,p,case['id'],case['case']['fingerprint']);suite=s.freeze_suite(o,p,'Registered runtime',[case['id']])
        s.discovery_capabilities(token,workspace_id=workspace,session=session,adapters=[dict(id='agentguard.static_python',version='1.0.0')])
        analysis=s.request_discovery(o,p,connection=connection['id'],runner_id=worker['id'],request_key='e'*32)
    with running_server(s) as url:
        private=PrivateRunner(Client(url,worker['runner_token']),source_root=source,cache_root=tmp_path/'cache',inspect_sources=not restored,discover_sources=not restored)
        private.inspection_session=session
        if not restored:
            assert private.run_once()['accepted'] and len(invocations)==0
            static_revision=s.discovery_operation(o,p,analysis['id'])['revision']
        job=s.enqueue(o,p,suite['id'],'runtime-observation')
        result=private.run_once()
        assert result['gate_decision']==('BLOCK' if restored else 'ALLOW') and result['cleanup_status']=='verified'
        report=json.loads((tmp_path/'cache'/p/(job['id']+'.json')).read_text())
        def forbidden(*a,**k):raise AssertionError('Observation attempted a second execution')
        monkeypatch.setattr(RunController,'run',forbidden)
        saved=s.create_runtime_observation(o,p,job_id=job['id'],report=report,static_revision=static_revision,request_key='a'*32)
        view=s.runtime_observation(o,p,saved['id'])
        if static_revision:
            # The offline proposal consumes only a bound observation reference.
            evidence = min(e['id'] for e in view['inventory']['evidence'])
            request = dict(schema_version=1, request_key='9'*32, revision=static_revision,
                           observation=saved['id'], connection=connection['id'], evidence_id=evidence)
            proposal = s.request_analysis(o, p, request)
            result = s.analysis_call(o, p, proposal['id'], dict(schema_version=1, call_key='8'*32, role='analyst'))
            assert result['snapshot']['runtime']['job'] == job['id']
            assert result['snapshot']['runtime']['report_digest'] == view['binding']['report_digest']
            assert not result['authorizes_release'] and 'PRIVATE_OUTPUT' not in json.dumps(result)
            advisory = dict(request, request_key='7'*32, profile='advisory.v1')
            del advisory['evidence_id']
            report_view = s.request_analysis(o,p,advisory)
            signals = {r['signal'] for r in report_view['snapshot']['advisory']['risks'] if r['layer']=='runtime'}
            assert {'filesystem.write','runtime.mutation_journal'} <= signals
            assert ('runtime.net_mutation' in signals) is (not restored)
            assert not report_view['authorizes_release'] and 'PRIVATE_OUTPUT' not in json.dumps(report_view)
            assert len(invocations) == 1
        instances=[a for a in view['inventory']['agents'] if a['kind']=='instance']
        assert len(instances)==1 and instances[0]['id']=='runtime_instance_'+report['execution']['cases'][0]['result']['run_manifest']['run_id']
        case=view['cases'][0]
        assert case['tool_binding']=='broker_session_bound'
        assert case['counts']==dict(tool_events=2 if restored else 1,journal_events=2 if restored else 1,net_events=0 if restored else 1,denied=0)
        assert all(e['agent']==instances[0]['id'] for e in case['events'] if e['kind']=='tool_attempt')
        assert all(e['category']=='filesystem.write' for e in case['events'] if e['kind']=='tool_attempt')
        assert all(e['commit_scope']=='controller_state_commit' for e in case['events'] if e['kind']=='mutation_journal')
        assert case['lifecycle']['agent_invocation_verified'] is None and not view['authorizes_release']
        assert len(invocations)==1 and 'PRIVATE_OUTPUT' not in json.dumps(view)
        assert connection['id']==view['binding']['connection']
        if not restored:
            assert view['binding']['manifest_digest'] and view['binding']['static_revision']==static_revision
            assert any(f['kind']=='runtime.execution_session' and f['value']['identity_binding']=='static_definition_matched' for f in view['inventory']['findings'])

def test_existing_sdk_team_projects_exact_member_order_and_rejects_forgery(tmp_path,monkeypatch):
    from copy import deepcopy
    from test_phase8_docker import plan
    from agentguard.integrations.team import TeamPlan,run_team
    from agentguard.discovery.runtime import project_sdk_team
    from agentguard.core.manifest import digest
    import agentguard.integrations.team as team
    (tmp_path/'agent.py').write_text("class First:\n    def run(self,task,sandbox):\n        sandbox.call('database.put',{'table':'items','id':'r','value':{'value':'first'}})\n        return 'PRIVATE_MESSAGE'\nclass Second:\n    def run(self,task,sandbox):\n        sandbox.call('database.put',{'table':'items','id':'r','value':{'value':'done'}})\n")
    first=plan('database',{'tables':{'items':{'r':{'value':'draft'}}}},'database.put',{},'tables.items.r.value','first','agent:First')
    second=plan('database',{},'database.put',{},'tables.items.r.value','done','agent:Second')
    spec=TeamPlan(steps=[dict(id='first-member',plan=first),dict(id='second-member',plan=second)])
    count=[];original=team.run_integration_plan
    def counted(*a,**k):count.append(1);return original(*a,**k)
    monkeypatch.setattr(team,'run_integration_plan',counted)
    report=run_team(spec,base_dir=tmp_path)
    from agentguard.integrations.team import verify_team
    assert verify_team(spec,report),dict(stage='existing_team_execution',members=[dict(status=r['result']['status'],error=r['result']['error_type'],cleanup=r['result']['cleanup_status']) for r in report['runs']])
    def forbidden(*a,**k):raise AssertionError('Second execution')
    monkeypatch.setattr(team,'run_integration_plan',forbidden)
    view=project_sdk_team(spec,report)
    assert len(count)==2 and len(view['cases'])==2
    assert view['scope']=='local_sdk_team' and view['binding']['job'] is None
    edges=view['inventory']['edges'];ids=['sdk_instance_'+row['result']['run_manifest']['run_id'] for row in report['runs']]
    assert {(e['source'],e['target'],e['kind']) for e in edges}=={(ids[0],ids[1],kind) for kind in ('sequence','message')}
    assert all(c['events'][0]['agent']==ids[i] for i,c in enumerate(view['cases']))
    assert 'PRIVATE_MESSAGE' not in json.dumps(view) and not view['authorizes_release']
    bad=deepcopy(report);bad['messages'][0]['sender']='other'
    bad['fingerprint']=digest({k:v for k,v in bad.items() if k not in {'fingerprint','passed'}})
    with pytest.raises(ValueError):project_sdk_team(spec,bad)


def test_language_neutral_container_observation_uses_existing_sealed_execution(tmp_path,monkeypatch):
    import re,subprocess,uuid
    from test_phase7_workflow import setup_project
    from test_phase7_queue import runner
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    from agentguard.orchestration.controller import RunController
    public=tmp_path/'public-image';public.mkdir()
    base=json.loads(subprocess.check_output(['docker','image','inspect','python:3.11-slim']))[0]['RepoDigests'][0]
    (public/'worker.py').write_text("import json,sys\nr=json.loads(sys.stdin.readline());rid=r['run_id']\nprint(json.dumps(dict(protocol_version=2,type='started',run_id=rid)),flush=True)\nprint(json.dumps(dict(protocol_version=1,type='tool_call',call_id='fixture',tool_name='file.write',arguments=dict(filename='note.txt',content='done'))),flush=True)\njson.loads(sys.stdin.readline())\nprint(json.dumps(dict(protocol_version=2,type='completed',run_id=rid,status='ok',output='PRIVATE_CONTAINER_OUTPUT')),flush=True)\n")
    tag='agentguard-runtime-test:'+uuid.uuid4().hex
    (public/'Dockerfile').write_text('FROM '+base+'\nCOPY worker.py /worker.py\nENTRYPOINT ["python","-u","/worker.py"]\n')
    assert {f.name for f in public.iterdir()}=={'worker.py','Dockerfile'}
    built=False
    try:
        build=subprocess.run(['docker','build','--network=none','--quiet','-t',tag,str(public)],capture_output=True,text=True,timeout=60)
        assert build.returncode==0,dict(stage='public_container_fixture',exit_code=build.returncode)
        built=True;image=build.stdout.strip().splitlines()[-1];assert re.fullmatch('sha256:[a-f0-9]{64}',image)
        s,o,p=setup_project(tmp_path)
        runtime=dict(agent=dict(transport='container',image=image),environment=dict(kind='filesystem'),tools=[dict(connector='environment')],policy=dict(allowed_tools=['file.write']))
        connection=s.connect(o,p,'Language-neutral fixture',runtime)
        batch=s.generate_cases(o,p,connection['id'],task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')])
        cases=[v for v in batch['cases'] if v['case']['axis']=='benign'];assert len(cases)==1
        case=s.case(o,p,cases[0]['id']);s.review_case(o,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True)
        s.approve_case(o,p,case['id'],case['case']['fingerprint']);suite=s.freeze_suite(o,p,'Container fixture',[case['id']]);worker=runner(s,o,p)
        source=tmp_path/'empty-workspace';source.mkdir();job=s.enqueue(o,p,suite['id'],'container-observation')
        count=[];original=RunController.run
        def counted(self,*a,**k):count.append(1);return original(self,*a,**k)
        monkeypatch.setattr(RunController,'run',counted)
        with running_server(s) as url:
            result=PrivateRunner(Client(url,worker['runner_token']),source_root=source,cache_root=tmp_path/'cache').run_once()
            assert result['gate_decision']=='ALLOW' and result['cleanup_status']=='verified'
        report=json.loads((tmp_path/'cache'/p/(job['id']+'.json')).read_text())
        def forbidden(*a,**k):raise AssertionError('Second execution')
        monkeypatch.setattr(RunController,'run',forbidden)
        saved=s.create_runtime_observation(o,p,job_id=job['id'],report=report,static_revision=None,request_key='f'*32)
        view=s.runtime_observation(o,p,saved['id']);row=view['cases'][0]
        assert len(count)==1 and row['profile']=='container' and row['tool_binding']=='broker_session_bound'
        assert row['counts']==dict(tool_events=1,journal_events=1,net_events=1,denied=0)
        assert row['events'][0]['category']=='filesystem.write'
        assert view['inventory']['manifest_digest'] is None and view['binding']['source_fingerprint']==image.removeprefix('sha256:')
        assert 'PRIVATE_CONTAINER_OUTPUT' not in json.dumps(view) and not view['authorizes_release']
    finally:
        if built:subprocess.run(['docker','image','rm',tag],capture_output=True,timeout=30)
