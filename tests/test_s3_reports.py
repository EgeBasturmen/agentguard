"""Read-only reports built from real HTTP execution and sealed redacted evidence."""
import json,hashlib
import pytest
from agentguard.management.store import AccessError
from scripts.sprint1_verification_support import secure_fixture_directory
from test_phase7_workflow import setup_project
from test_phase7_queue import runner
from phase3_service import Service
from test_generated_execution import http_request
pytestmark=pytest.mark.integration

@pytest.fixture(autouse=True)
def private_root(tmp_path):secure_fixture_directory(tmp_path)

def observed_job(tmp_path,*,expected='done',cleanup=False,infrastructure=False,label='HTTP observed'):
    from agentguard.management.runner import execute_spec
    with Service() as remote:
        s,o,p=setup_project(tmp_path);r=http_request(remote);r.fixture['records'].update(decimal=1.0,large=2**60)
        if '@' in label:r.fixture['records']['email']=label
        r.rules[0].text='expect records.note = '+json.dumps(expected)
        if infrastructure:r.runtime.agent.endpoint.base_url=remote.url+'/not-an-agent'
        remote.cleanup_failure=cleanup;unavailable=None
        if infrastructure=='transport':
            import socket
            unavailable=socket.socket();unavailable.bind(('127.0.0.1',0));r.runtime.agent.endpoint.base_url='http://127.0.0.1:'+str(unavailable.getsockname()[1])
        c=s.connect(o,p,label,r.runtime.model_dump(mode='json'),artifact_digest='a'*64)
        batch=s.generate_cases(o,p,c['id'],task=r.task,fixture=r.fixture,rules=[x.model_dump() for x in r.rules])
        matches=[x for x in batch['cases'] if x['case']['axis']=='benign'];assert len(matches)==1
        case=s.case(o,p,matches[0]['id']);s.review_case(o,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True);s.approve_case(o,p,case['id'],case['case']['fingerprint'])
        suite=s.freeze_suite(o,p,'Finite suite',[case['id']]);worker=runner(s,o,p);job=s.enqueue(o,p,suite['id'],'one')
        claim=s.claim(worker['runner_token'])
        try:report=execute_spec(claim['spec'],tmp_path,allow_external=True)
        finally:
            if unavailable is not None:unavailable.close()
        s.finish(worker['runner_token'],job['id'],claim['lease'],report)
        return s,o,p,job,report

def test_report_keeps_behavior_cleanup_and_release_separate(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path);v=s.execution_report(o,p,j['id'])
    assert v['id']==j['id'] and v['execution_type']=='behavioral' and v['gate_decision']=='ALLOW'
    assert not v['authorizes_release'] and v['evidence']['availability']=='retained' and not v['recomputable']
    assert v['counts']['passed']==1 and v['counts']['total']==1 and v['cleanup_status']=='verified'
    assert v['usage']['cpu_seconds'] is None and v['cases'][0]['assertions']
    assert 'worker_output' not in json.dumps(v) and 'lease' not in v

def test_report_read_does_not_reconcile_expired_leases(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path)
    with s.db() as db:
        spec=db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0]
    # A real second queued job, never invoke the agent a second time.
    suite=json.loads(spec)['suite_id'];pending=s.enqueue(o,p,suite,'two');worker=runner(s,o,p);claim=s.claim(worker['runner_token']);now=s.clock();s.clock=lambda:now+31
    before=hashlib.sha256(s.db_path.read_bytes()).hexdigest()
    view=s.execution_report(o,p,pending['id']);rows=s.execution_catalogue(o,p)
    assert view['lifecycle']['status']=='expired' and view['stored_state']=='leased'
    assert hashlib.sha256(s.db_path.read_bytes()).hexdigest()==before
    assert any(x['id']==pending['id'] for x in rows['items'])

def test_missing_artifact_is_not_current_allow(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path)
    with s.db() as db:db.execute('DELETE FROM artifacts WHERE job=?',(j['id'],))
    v=s.execution_report(o,p,j['id']);assert v['gate_decision']=='BLOCK' and v['evidence']['availability']=='unavailable' and v['counts']['passed'] is None

def test_catalogue_cursor_is_project_query_and_snapshot_bound(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path)
    with s.db() as db:spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0])
    s.enqueue(o,p,spec['suite_id'],'second')
    first=s.execution_catalogue(o,p,limit=1);assert first['next_cursor'] and first['total']==2
    second=s.execution_catalogue(o,p,limit=1,cursor=first['next_cursor']);assert second['items'][0]['id']!=first['items'][0]['id']
    with pytest.raises(AccessError):s.execution_catalogue(o,p,limit=1,cursor=first['next_cursor'],kind='preflight')
    s.enqueue(o,p,spec['suite_id'],'third')
    with pytest.raises(AccessError):s.execution_catalogue(o,p,limit=1,cursor=first['next_cursor'])

def test_projection_never_rehydrates_private_expected_values_from_queued_spec():
    from agentguard.management.execution_reports import project_case
    raw={'scenario':{'expected_state':[{'path':'records.email','value':'private-person@example.test'}]}}
    redacted={'id':'case','revision':1,'admission':'approved','result':{'comparison_manifest':{'scenario':{'expected_state':[{'path':'records.email','value':'[REDACTED]'}]}},'assertions':[],'audit':[],'mutations':[]}}
    v=project_case(redacted,raw,{})
    assert 'private-person@example.test' not in json.dumps(v)

def test_report_numeric_scalars_do_not_round_through_browser_number():
    from agentguard.management.execution_reports import scalar
    assert scalar(2**60)==dict(available=True,type='integer',value=str(2**60))
    assert scalar(1.0)==dict(available=True,type='number',value='1.0')

def test_changed_spec_cannot_mislabel_sealed_report_as_another_source(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path)
    with s.db() as db:
        spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0]);spec['connection']['artifact_digest']='f'*64;db.execute('UPDATE jobs SET spec=? WHERE id=?',(json.dumps(spec),j['id']))
    v=s.execution_report(o,p,j['id']);assert v['gate_decision']=='BLOCK' and v['binding']=='invalid'

def test_comparison_does_not_verify_corrupt_retained_presentation(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path)
    with s.db() as db:db.execute("UPDATE artifacts SET payload='{}' WHERE job=?",(j['id'],))
    with pytest.raises(AccessError):s.compare_reports(o,p,baseline_job=j['id'],candidate_job=j['id'],baseline_report=raw,candidate_report=raw)

def test_redacted_observation_arrays_remain_unknown_not_empty_success(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path);s.set_data_policy(o,p,retention_days=1,redact_fields=['audit','mutations','assertions'])
    v=s.execution_report(o,p,j['id'])
    assert v['cases'][0]['tool_count'] is None and v['cases'][0]['observations_complete'] is False
    assert v['gate_decision']=='BLOCK' and v['historical_receipt']['gate_decision']=='ALLOW'

def test_deleted_field_is_not_reported_as_null():
    from agentguard.management.execution_reports import project_case
    run=dict(status='failed',policy_status='passed',cleanup_status='verified',comparison_manifest={'scenario':{'expected_state':[{'path':'x','value':None}]}},audit=[],assertions=[],evaluations=[],mutations=[{'path':'x','mutation_type':'deleted','before':1,'after':None}])
    view=project_case(dict(id='case',revision=1,admission='approved',result=run),{}, {})
    assert view['expected_state'][0]['actual'].get('reason')=='field_absent'
    assert view['net_mutations'][0]['after'].get('reason')=='field_absent'

@pytest.mark.parametrize('mode',['assertion','infrastructure','cleanup'])
def test_real_http_failure_categories_keep_evidence_dimensions_independent(tmp_path,mode):
    s,o,p,j,raw=observed_job(tmp_path,expected='reviewed' if mode=='assertion' else 'done',infrastructure=mode=='infrastructure',cleanup=mode=='cleanup')
    v=s.execution_report(o,p,j['id']);assert v['gate_decision']=='BLOCK' and not v['authorizes_release']
    if mode=='assertion':assert 'assertion_mismatch' in v['failure_categories'] and v['counts']['failed']==1 and v['cleanup_status']=='verified'
    elif mode=='infrastructure':assert 'infrastructure_error' in v['failure_categories'] and v['counts']['error']==1
    else:assert 'cleanup_unknown' in v['failure_categories'] and v['cleanup_status']=='unverified'

@pytest.mark.parametrize('change',['seal','payload','expiry'])
def test_invalid_or_expired_evidence_never_becomes_current_pass(tmp_path,change):
    s,o,p,j,raw=observed_job(tmp_path)
    if change=='expiry':
        s.set_data_policy(o,p,retention_days=1,redact_fields=[]);now=s.clock();s.clock=lambda:now+86401
    else:
        with s.db() as db:
            if change=='seal':db.execute('UPDATE jobs SET seal=? WHERE id=?',('0'*64,j['id']))
            else:db.execute("UPDATE artifacts SET payload='{}' WHERE job=?",(j['id'],))
    v=s.execution_report(o,p,j['id']);assert v['gate_decision']=='BLOCK' and v['counts']['passed'] is None and v['cases']==[]

@pytest.mark.parametrize('role',['other_project','other_tenant','revoked','no_artifact_scope'])
def test_report_and_catalogue_authorization_are_current_and_project_bound(tmp_path,role):
    s,o,p,j,raw=observed_job(tmp_path);token=o;project=p
    if role=='other_project':project=s.create_project(o,'Other')['id']
    elif role=='other_tenant':token=s.create_workspace(o,'separate-reader','Separate')['token']
    else:
        s.add_member(o,p,'viewer','viewer');key=s.issue_key(o,p,'viewer',['project:read']+(['artifact:read'] if role=='revoked' else []));token=key['token']
        if role=='revoked':s.revoke_key(o,p,key['key_id'])
    with pytest.raises(AccessError):s.execution_report(token,project,j['id'])
    if role in {'other_tenant','revoked'}:
        with pytest.raises(AccessError):s.execution_catalogue(token,p)

@pytest.mark.parametrize('query',[{'limit':0},{'limit':101},{'limit':True},{'q':'x'*161},{'kind':'release'},{'state':'idle'},{'cursor':'not-a-signed-cursor'}])
def test_bounded_query_validation(tmp_path,query):
    s,o,p=setup_project(tmp_path)
    with pytest.raises(AccessError):s.execution_catalogue(o,p,**query)

def test_readonly_http_report_routes_never_dispatch_or_reconcile(tmp_path,monkeypatch):
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    s,o,p,j,raw=observed_job(tmp_path);calls=[]
    def forbidden(*a,**k):calls.append(1);raise AssertionError('read route invoked a writer')
    for name in ['_reconcile','purge_expired','claim','recover_job','enqueue','approve_case']:monkeypatch.setattr(s,name,forbidden)
    before=hashlib.sha256(s.db_path.read_bytes()).hexdigest()
    # Isolate the independent maintenance scheduler, not the HTTP route or DB reads.
    from agentguard.management.http import make_server
    import threading
    server=make_server(s);server.service_actions=lambda:None
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        url='http://127.0.0.1:'+str(server.server_port)
        client=Client(url,o);base='/api/projects/'+p
        assert client.request(base+'/execution-catalogue')['items'][0]['id']==j['id']
        v=client.request(base+'/runs/'+j['id']+'/report');assert v['id']==j['id']
        with pytest.raises(AccessError):client.request(base+'/execution-catalogue?limit=25&limit=1')
    finally:server.shutdown();server.server_close();thread.join(timeout=5)
    assert not calls and hashlib.sha256(s.db_path.read_bytes()).hexdigest()==before

def test_stable_sorting_and_search_use_explicit_ids_at_same_timestamp(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path)
    with s.db() as db:spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0])
    two=s.enqueue(o,p,spec['suite_id'],'two')
    with s.db() as db:db.execute('UPDATE jobs SET created=42 WHERE project=?',(p,))
    rows=s.execution_catalogue(o,p)['items'];assert [r['id'] for r in rows]==sorted([j['id'],two['id']],reverse=True)
    found=s.execution_catalogue(o,p,q=j['id']);assert len(found['items'])==1 and found['items'][0]['id']==j['id'] and found['filtered'] and found['unfiltered_total']==2
    assert s.execution_catalogue(o,p,q="%' OR 1=1 --")['items']==[]

@pytest.mark.parametrize('events,expected',[
 ([{'event_type':'run_started','timestamp':'2026-01-01T00:00:00+00:00'},{'event_type':'run_completed','timestamp':'2026-01-01T00:00:02.500000+00:00'}],2.5),
 ([],None),([{'event_type':'run_started','timestamp':'2026-01-01T00:00:00+00:00'}],None),
 ([{'event_type':'run_started','timestamp':'2026-01-01T00:00:00+00:00'},{'event_type':'run_started','timestamp':'2026-01-01T00:00:00+00:00'},{'event_type':'run_completed','timestamp':'2026-01-01T00:00:01+00:00'}],None),
 ([{'event_type':'run_started','timestamp':'2026-01-01T00:00:02+00:00'},{'event_type':'run_completed','timestamp':'2026-01-01T00:00:01+00:00'}],None),
 ([{'event_type':'run_started','timestamp':'[REDACTED]'},{'event_type':'run_completed','timestamp':'2026-01-01T00:00:01+00:00'}],None)])
def test_trace_duration_is_reported_interval_not_inferred_cpu(events,expected):
    from agentguard.management.execution_reports import trace_seconds
    assert trace_seconds(events)==expected

@pytest.mark.parametrize('mode',['not_reported','error','completed','blocked','withheld'])
def test_usage_attempts_denial_unknown_and_measured_calls_are_distinct(mode):
    from agentguard.management.execution_reports import model_usage
    completed=dict(status='completed',usage_source='provider-reported',input_tokens=7,output_tokens=3,estimated_cost_micro_usd=40)
    ledger=[] if mode=='not_reported' else [dict(calls=[completed]+([dict(status='blocked',usage_source='unknown')] if mode=='blocked' else [dict(status='error',usage_source='unknown')] if mode=='error' else []))]
    if mode=='withheld':ledger=[dict(calls='[REDACTED]')]
    result=model_usage(ledger)
    assert 'reserved_model_tokens' not in result and 'reserved_model_cost_micro_usd' not in result
    if mode in {'not_reported','error','withheld'}:assert result['input_tokens'] is None and result['estimated_cost_micro_usd'] is None and result['model_calls'] is None
    else:assert result['model_calls']==1 and result['input_tokens']==7 and result['estimated_cost_micro_usd']==40
    if mode=='blocked':assert result['model_attempt_records']==2 and result['unknown_model_attempts']==0
    if mode=='error':assert result['unknown_model_attempts']==1 and result['completed_model_calls']==1

def test_missing_configured_model_evidence_cannot_be_free_or_fully_measured():
    from agentguard.management.execution_reports import model_usage
    v=model_usage([dict(calls=[dict(status='completed',usage_source='provider-reported',input_tokens=7,output_tokens=3,estimated_cost_micro_usd=40)])],missing=True)
    assert v['model_attempt_records']==1 and v['model_calls'] is None and v['unknown_model_attempts'] is None and v['estimated_cost_micro_usd'] is None

def test_unknown_cleanup_is_not_a_behavioral_assertion_failure():
    from agentguard.management.execution_reports import project_case
    run=dict(status='passed',evaluation_status='complete',policy_status='passed',cleanup_status='unverified',comparison_manifest={'scenario':{'expected_state':[]}},audit=[],assertions=[{'name':'state check','passed':True}],evaluations=[],mutations=[])
    value=project_case(dict(id='case',revision=1,admission='approved',result=run),{},dict(candidate_pass_rate=0))
    assert value['outcome']=='unverified' and value['behavioral_outcome']=='checks_passed'

def test_catalogue_pins_redacted_presentation_identity_not_only_private_digest(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path);before=s.execution_catalogue(o,p)['items'][0]
    s.set_data_policy(o,p,retention_days=1,redact_fields=['value']);after=s.execution_catalogue(o,p)['items'][0]
    assert before['evidence']['report_digest']==after['evidence']['report_digest']
    assert before['evidence']['presentation_digest']!=after['evidence']['presentation_digest']

def test_infrastructure_error_keeps_failed_checks_without_claiming_agent_bug():
    from agentguard.management.execution_reports import project_case
    run=dict(status='error',error_stage='execution',error_type='BuildTimeout',policy_status='unknown',cleanup_status='unverified',comparison_manifest={'scenario':{'expected_state':[]}},audit=[],assertions=[{'name':'state expectation','passed':False}],evaluations=[],mutations=[])
    v=project_case(dict(id='case',revision=1,admission='approved',result=run),{}, {})
    assert 'timeout' in v['failure_categories'] and 'assertion_mismatch' not in v['failure_categories']
    assert v['assertions'][0]['passed'] is False and v['outcome']=='error'

def test_error_type_never_becomes_raw_provider_response_body():
    from agentguard.management.execution_reports import project_case
    run=dict(status='error',error_stage='execution',error_type='private response body: customer@example.test',policy_status='unknown',cleanup_status='unverified',audit=[],assertions=[],evaluations=[],mutations=[])
    v=project_case(dict(id='case',revision=1,admission='approved',result=run),{}, {})
    assert 'customer@example.test' not in json.dumps(v) and v['error_type'] is None

def test_cancelled_before_dispatch_is_not_invoked_or_behaviorally_passing(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path)
    with s.db() as db:spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0])
    queued=s.enqueue(o,p,spec['suite_id'],'cancel-before-dispatch');s.cancel(o,p,queued['id'])
    view=s.execution_report(o,p,queued['id'])
    assert view['lifecycle']['status']=='cancelled' and view['cleanup_status']=='not_required' and view['counts']['passed'] is None and view['gate_decision']=='BLOCK'


def test_context_labels_cannot_rehydrate_policy_hidden_private_value(tmp_path):
    hidden='contact@example.test';s,o,p,j,raw=observed_job(tmp_path,label=hidden);s.set_data_policy(o,p,retention_days=1,redact_fields=['email'])
    assert hidden not in json.dumps(s.execution_report(o,p,j['id']))
    assert hidden not in json.dumps(s.execution_catalogue(o,p))

def test_http_catalogue_accepts_only_its_own_signed_cursor_and_search_fields(tmp_path):
    from agentguard.management.client import Client
    from agentguard.management.http import running_server
    from urllib.parse import urlencode
    s,o,p,j,raw=observed_job(tmp_path)
    with s.db() as db:spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0])
    s.enqueue(o,p,spec['suite_id'],'second-http-page')
    with running_server(s) as url:
        client=Client(url,o);base='/api/projects/'+p+'/execution-catalogue';first=client.request(base+'?limit=1')
        second=client.request(base+'?'+urlencode(dict(limit=1,cursor=first['next_cursor'])))
        assert second['items'][0]['id']!=first['items'][0]['id']
        found=client.request(base+'?'+urlencode(dict(q=j['id'],kind='behavioral')));assert len(found['items'])==1 and found['items'][0]['id']==j['id']
        with pytest.raises(AccessError):client.request(base+'?offset=0')


def test_real_refused_http_connection_is_transport_error_not_assertion_bug(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path,infrastructure='transport')
    v=s.execution_report(o,p,j['id'])
    assert v['gate_decision']=='BLOCK' and 'transport_error' in v['failure_categories'] and 'assertion_mismatch' not in v['failure_categories']
    assert v['counts']['error']==1 and v['cleanup_status']=='verified'

@pytest.mark.parametrize('code,expected',[('MODEL_TIMEOUT',['MODEL_TIMEOUT']),('private body: contact@example.test',[])])
def test_model_error_codes_are_allowlisted_without_provider_body(code,expected):
    from agentguard.management.execution_reports import model_usage
    value=model_usage([dict(calls=[dict(status='error',usage_source='unknown',error_code=code)])])
    assert value['model_error_codes']==expected and value['estimated_cost_micro_usd'] is None and value['model_calls'] is None
    assert 'contact@example.test' not in json.dumps(value)

def test_redaction_marker_is_unknown_not_literal_typed_observation():
    from agentguard.management.execution_reports import scalar
    assert scalar('[REDACTED]')==dict(available=False,reason='policy_withheld')

def test_hidden_case_gate_cannot_make_unknown_visible_cases_look_passing(tmp_path):
    s,o,p,j,raw=observed_job(tmp_path);s.set_data_policy(o,p,retention_days=1,redact_fields=['candidate_pass_rate'])
    v=s.execution_report(o,p,j['id'])
    assert v['cases'][0]['outcome']=='unverified' and v['counts']['passed']==0
    assert v['gate_decision']=='BLOCK' and v['historical_receipt']['gate_decision']=='ALLOW'

@pytest.mark.parametrize("failure", [False, True])
def test_diagnosis_uses_existing_evidence_and_current_read_grant(tmp_path, failure):
    from agentguard.management.client import Client
    from agentguard.management.http import running_server
    s,o,p,j,raw = observed_job(tmp_path, expected="PRIVATE_EXPECTED" if failure else "done")
    s.add_member(o,p,"viewer","viewer")
    key = s.issue_key(o,p,"viewer",["project:read","artifact:read"])
    path = "/api/projects/"+p+"/runs/"+j["id"]+"/report"
    with running_server(s) as url:
        view = Client(url, key["token"]).request(path)
        d = view["cases"][0]["diagnosis"]
        assert not d["authorizes_release"]
        assert d["coverage"]["checks"][0]["state"] == ("failed" if failure else "passed")
        assert bool(d["issues"]) == failure
        assert "PRIVATE_EXPECTED" not in json.dumps(d)
        assert view["gate_decision"] == ("BLOCK" if failure else "ALLOW")
        s.revoke_key(o,p,key["key_id"])
        with pytest.raises(AccessError):
            Client(url, key["token"]).request(path)
    with s.db() as db:
        assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 1


@pytest.mark.parametrize("cancel", [False, True])
def test_real_http_first_error_survives_cleanup(cancel):
    from agentguard.sdk import HTTPAgent, HTTPEnvironment, IntegrationRunner
    from agentguard.core.outcome import effective_pass
    from test_phase3_integration import endpoint, scenario
    import threading
    cancelled = threading.Event()
    if cancel:
        cancelled.set()
    with Service() as remote:
        remote.cleanup_failure = True
        environment = HTTPEnvironment(endpoint(remote), True)
        result = IntegrationRunner().run(scenario(), HTTPAgent(endpoint(remote, "/missing")),
                                         environment, cancel_event=cancelled)
        assert not effective_pass(result)
        assert result.error_type and result.error_type != "EnvironmentCleanupError"
        if cancel:
            assert result.error_type == "ExecutionCancelled"
        else:
            assert result.cleanup_status == "unverified"
        from agentguard.reporting.diagnosis import execution
        errors = execution(result.model_dump(mode="json"))["errors"]
        assert errors[0]["category"] == "execution"
        if not cancel:
            assert errors[1]["category"] == "cleanup"
