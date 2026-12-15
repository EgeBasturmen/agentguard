"""Job-bound projection is metadata only; no new agent invocation."""
import json
from pathlib import Path
import pytest
pytestmark=pytest.mark.integration

def test_new_job_intent_must_bind_connection_identity(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from test_phase7_workflow import setup_project,approved_suite
    secure_fixture_directory(tmp_path)
    s,o,p=setup_project(tmp_path);connection,suite=approved_suite(s,o,p)
    job=s.enqueue(o,p,suite['id'],'identity')
    with s.status_db() as db:spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(job['id'],)).fetchone()[0])
    assert spec.get('connection_id')==connection['id']


def test_runtime_benchmark_keeps_net_and_journal_separate():
    from agentguard.discovery.runtime import project_run
    fixtures=json.loads((Path(__file__).parent/'fixtures/s4_runtime_benchmark.json').read_text())['fixtures']
    for f in fixtures:
        mutation=dict(path='PRIVATE_PATH',mutation_type='updated',before='PRIVATE_BEFORE',after='PRIVATE_AFTER')
        run=dict(audit=[] if f['status'] is None else [dict(sequence=1,tool_name='file.write',arguments={'token':'PRIVATE_TOKEN'},status=f['status'],effect_status='unknown',mutations=[mutation]*f['journal'])],
                 mutations=[dict(mutation,path='PRIVATE_PATH'+str(i)) for i in range(f['net'])],run_manifest=None,traces=[],model_evidence=None,cleanup_status='unverified',status='error',error_type='ExecutionTimeout')
        result=project_run(run,case_id='a'*32,profile='python',instance=None)
        assert result['counts']==f['expected']
        assert 'PRIVATE_' not in json.dumps(result)
        assert result['coverage_complete'] is False and result['authorizes_release'] is False


def test_runtime_projection_is_not_available_without_canonical_job_evidence(tmp_path):
    from test_s3_reports import observed_job
    from agentguard.management.store import AccessError
    from scripts.sprint1_verification_support import secure_fixture_directory
    secure_fixture_directory(tmp_path)
    s,o,p,j,report=observed_job(tmp_path)
    with pytest.raises(AccessError):s.create_runtime_observation(o,p,job_id=j['id'],report={'execution':{}},static_revision=None,request_key='f'*32)


@pytest.fixture
def observed(tmp_path):
    from test_s3_reports import observed_job
    from scripts.sprint1_verification_support import secure_fixture_directory
    secure_fixture_directory(tmp_path)
    return observed_job(tmp_path)


def test_real_http_canonical_observation_uses_existing_run_without_invocation(observed):
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    s,o,p,j,report=observed
    with s.status_db() as db:before={table:[tuple(row) for row in db.execute('SELECT * FROM '+table)] for table in ('jobs','usage','artifacts','recovery_receipts')}
    with running_server(s) as url:
        client=Client(url,o)
        result=client.request('/api/projects/'+p+'/runtime-observations',dict(job_id=j['id'],report=report,static_revision=None,request_key='a'*32))
        view=client.request('/api/projects/'+p+'/runtime-observations/'+result['id'])
        assert view['binding']['job']==j['id'] and view['validity']=='current'
        assert not view['authorizes_release'] and not view['behavioral_evidence']
        assert not view['inventory']['agents'] and view['inventory']['manifest_digest'] is None
        assert view['cases'][0]['counts']['net_events']>=1
        assert 'worker_output' not in json.dumps(view) and 'arguments' not in json.dumps(view)
        listing=client.request('/api/projects/'+p+'/runtime-observations')
        assert listing['items'][0]['id']==result['id'] and listing['items'][0]['validity']=='not_rechecked'
    with s.status_db() as db:assert before=={table:[tuple(row) for row in db.execute('SELECT * FROM '+table)] for table in before}


def test_concurrent_projection_is_single_immutable_receipt(observed):
    from concurrent.futures import ThreadPoolExecutor
    s,o,p,j,report=observed
    def publish(_):return s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='b'*32)
    with ThreadPoolExecutor(2) as pool:results=list(pool.map(publish,range(2)))
    assert results[0]['id']==results[1]['id'] and sum(not r['duplicate'] for r in results)==1
    with s.status_db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_observation'").fetchone()[0]==1
        assert db.execute("SELECT count(*) FROM audit WHERE action='discovery.observation'").fetchone()[0]==1


@pytest.mark.parametrize('failure',['retention','runner','intent','seal','redacted','static','project','job','legacy'])
def test_binding_and_custody_fail_closed(observed,failure):
    from agentguard.management.store import AccessError
    from agentguard.core.manifest import digest
    s,o,p,j,report=observed;static=None
    if failure=='retention':
        with s.db() as db:db.execute('DELETE FROM artifacts WHERE job=?',(j['id'],))
    elif failure=='runner':
        with s.db() as db:db.execute('UPDATE runners SET revoked=1')
    elif failure=='intent':
        with s.db() as db:db.execute("UPDATE recovery_receipts SET reference='{}'")
    elif failure=='seal':
        with s.db() as db:db.execute("UPDATE jobs SET seal='bad'")
    elif failure=='redacted':report={'execution':'[REDACTED]'}
    elif failure=='static':static='f'*32
    elif failure=='project':p=s.create_project(o,'Other project')['id']
    elif failure=='job':j=dict(id='f'*32)
    else:
        with s.db() as db:
            row=dict(db.execute('SELECT * FROM jobs WHERE id=?',(j['id'],)).fetchone());spec=json.loads(row['spec']);spec.pop('connection_id');row['spec']=json.dumps(spec)
            db.execute('UPDATE jobs SET spec=? WHERE id=?',(row['spec'],j['id']))
    with pytest.raises((AccessError,ValueError,KeyError)):
        s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=static,request_key='c'*32)
    with s.status_db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_observation'").fetchone()[0]==0


@pytest.mark.parametrize('stage',['observation_part','observation','audit'])
def test_transaction_rollback_has_no_partial_projection(observed,monkeypatch,stage):
    s,o,p,j,report=observed;put=s._discovery_put;event=s.event
    def fail_put(db,project,kind,value):
        result=put(db,project,kind,value)
        if stage==kind:raise OSError('Synthetic disk fault')
        return result
    def fail_event(*args):
        event(*args)
        if args[-2]=='discovery.observation':raise OSError('Synthetic audit fault')
    monkeypatch.setattr(s,'_discovery_put',fail_put)
    if stage=='audit':monkeypatch.setattr(s,'event',fail_event)
    with pytest.raises(OSError):s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='d'*32)
    with s.status_db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind IN ('discovery_observation','discovery_observation_part')").fetchone()[0]==0


def test_retention_after_publication_never_reanimates_evidence(observed):
    from agentguard.management.store import AccessError
    s,o,p,j,report=observed
    result=s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='e'*32)
    with s.db() as db:db.execute('DELETE FROM artifacts WHERE job=?',(j['id'],))
    with pytest.raises(AccessError):s.runtime_observation(o,p,result['id'])


def test_invalid_sequence_and_output_limit_cannot_be_complete():
    from agentguard.discovery.runtime import project_run
    for audit in ([dict(sequence=2,tool_name='file.write',status='completed')],[{}]*1001):
        with pytest.raises(ValueError):project_run(dict(audit=audit,mutations=[]),case_id='a'*32,profile='python',instance=None)


@pytest.mark.parametrize('change',['source','runner','lease','execution'])
def test_dispatch_identity_cannot_be_rebound_after_finish(observed,change):
    from agentguard.management.store import AccessError
    s,o,p,j,report=observed
    with s.db() as db:
        if change=='source':
            spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0]);spec['connection']['artifact_digest']='b'*64
            db.execute('UPDATE jobs SET spec=? WHERE id=?',(json.dumps(spec),j['id']))
        elif change in {'runner','lease'}:db.execute('UPDATE jobs SET '+change+'=? WHERE id=?',('f'*32,j['id']))
        else:db.execute("DELETE FROM recovery_receipts WHERE kind='execution_intent_v1'")
    with pytest.raises(AccessError):s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='a'*32)


def test_corrupt_observation_and_cross_domain_seal_are_rejected(observed):
    from agentguard.management.store import AccessError
    s,o,p,j,report=observed
    saved=s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='a'*32)
    with s.db() as db:
        row=db.execute('SELECT payload FROM objects WHERE id=?',(saved['id'],)).fetchone();payload=json.loads(row[0]);payload['seal']=s._discovery_seal('revision',{k:v for k,v in payload.items() if k!='seal'})
        db.execute('UPDATE objects SET payload=? WHERE id=?',(json.dumps(payload),saved['id']))
    with pytest.raises(AccessError):s.runtime_observation(o,p,saved['id'])
    # A correctly sealed future root must reach the version check, not merely
    # fail HMAC validation. It cannot be interpreted under the v1 contract.
    with s.db() as db:
        payload['schema_version']=2;payload.pop('seal',None)
        payload['seal']=s._discovery_seal('observation',payload)
        db.execute('UPDATE objects SET payload=? WHERE id=?',(json.dumps(payload),saved['id']))
    with pytest.raises(AccessError,match='OBSERVATION_VERSION_UNSUPPORTED'):s.runtime_observation(o,p,saved['id'])


def test_request_replay_new_nonce_and_query_limits_are_explicit(observed):
    from agentguard.management.store import AccessError
    s,o,p,j,report=observed
    saved=s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='a'*32)
    again=s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='a'*32)
    assert again['duplicate'] and again['id']==saved['id']
    with pytest.raises(AccessError,match='OBSERVATION_ALREADY_RECORDED'):s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='b'*32)
    for limit in (0,51,True,1.5):
        with pytest.raises(AccessError):s.runtime_observations(o,p,limit=limit)


@pytest.mark.parametrize('failure',['expired','revoked','cross_tenant'])
def test_authority_is_rechecked_for_reads_and_writes(observed,tmp_path,failure):
    from agentguard.management.store import AccessError
    from test_phase7_workflow import setup_project
    s,o,p,j,report=observed
    saved=s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='a'*32)
    if failure=='cross_tenant':
        other=tmp_path/'other';other.mkdir();_,o,_=setup_project(other)
    else:
        with s.db() as db:db.execute('UPDATE keys SET '+('expires=0' if failure=='expired' else 'revoked=1'))
    with pytest.raises(AccessError):s.runtime_observation(o,p,saved['id'])
    with pytest.raises(AccessError):s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='b'*32)


def test_source_change_is_historical_not_current_and_get_is_read_only(observed):
    import hashlib
    from agentguard.management.store import AccessError
    s,o,p,j,report=observed
    saved=s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='a'*32)
    # Canonical identity preserves bool/int distinctions even when Python dict
    # equality would consider them equal. A malformed current registration is
    # not evidence that the frozen connection is still current.
    with s.db() as db:
        spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0]);connection=spec['connection_id']
        original=json.loads(db.execute('SELECT payload FROM objects WHERE id=?',(connection,)).fetchone()[0])
        changed=json.loads(json.dumps(original));assert changed['runtime']['environment']['allow_staging_writes'] is True
        changed['runtime']['environment']['allow_staging_writes']=1
        db.execute('UPDATE objects SET payload=? WHERE id=?',(json.dumps(changed),connection))
    assert s.runtime_observation(o,p,saved['id'])['validity']=='stale'
    with s.db() as db:db.execute('UPDATE objects SET payload=? WHERE id=?',(json.dumps(original),connection))
    with s.db() as db:
        spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0]);connection=spec['connection_id'];value=json.loads(db.execute('SELECT payload FROM objects WHERE id=?',(connection,)).fetchone()[0]);value['artifact_digest']='b'*64
        db.execute('UPDATE objects SET payload=? WHERE id=?',(json.dumps(value),connection))
    before=hashlib.sha256(s.db_path.read_bytes()).hexdigest()
    assert s.runtime_observation(o,p,saved['id'])['validity']=='stale'
    assert hashlib.sha256(s.db_path.read_bytes()).hexdigest()==before
    with pytest.raises(AccessError,match='OBSERVATION_SOURCE_STALE'):s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='b'*32)


def test_denied_proposal_is_not_committed_or_external_rollback():
    from agentguard.discovery.runtime import project_run
    value=project_run(dict(audit=[dict(sequence=1,tool_name='file.delete',status='denied',reason='FORBIDDEN_EFFECT',effect_status='none',mutations=[dict(path='private',mutation_type='deleted')])],mutations=[]),case_id='a'*32,profile='python',instance=None)
    assert value['events'][1]['commit_scope']=='proposed_uncommitted' and value['counts']['net_events']==0
    assert value['events'][0]['external_rollback_verified'] is None
    for error,expected in [('ToolDeadlineError','timeout'),('ExecutionCancelled','cancellation'),('UntrustedPrivateError','other_reported_error')]:
        result=project_run(dict(audit=[],mutations=[],error_type=error),case_id='a'*32,profile='python',instance=None)
        assert result['error_category']==expected and result['lifecycle']['agent_invocation_verified'] is None


def test_process_crash_rolls_back_parts_before_receipt(observed):
    import os,subprocess,sys
    s,o,p,j,report=observed
    code='''import json,os,sys
from agentguard.management.service import ControlPlane
data=json.load(sys.stdin);s=ControlPlane(data['root']);original=s._discovery_put
def crash(db,project,kind,value):
 result=original(db,project,kind,value)
 if kind=='observation_part':os._exit(67)
 return result
s._discovery_put=crash
s.create_runtime_observation(data['token'],data['project'],job_id=data['job'],report=data['report'],static_revision=None,request_key='c'*32)
'''
    env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parents[1]/'src'))
    result=subprocess.run([sys.executable,'-c',code],input=json.dumps(dict(root=str(s.root),token=o,project=p,job=j['id'],report=report)),text=True,capture_output=True,env=env,timeout=30)
    assert result.returncode==67,dict(stage='transaction_crash',exit_code=result.returncode)
    with s.status_db() as db:
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert db.execute("SELECT count(*) FROM objects WHERE kind IN ('discovery_observation','discovery_observation_part')").fetchone()[0]==0
    saved=s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='c'*32)
    assert saved['accepted'] and not saved['duplicate']


def test_static_matching_uses_file_and_line_and_strips_free_text():
    from agentguard.discovery.static_python import build_inventory
    from agentguard.discovery.runtime import project_inventory
    from agentguard.execution.agent_spec import source_digest
    files={'agent.py':b'class Agent:\n    def run(self,task,sandbox): pass\n'};source=source_digest(files)
    b=dict(source_fingerprint=source,manifest_digest='a'*64,scope_digest='b'*64,adapters=[dict(id='agentguard.static_python',version='1.0.0')])
    static=build_inventory(files,reference='agent:Agent',binding=b,config={},isolated=True)
    static['config']['private']='PRIVATE_CONFIG'
    static['findings'][0]['value']['private']='PRIVATE_FINDING'
    for cap in static['capabilities']:cap['properties']['private']='PRIVATE_CAPABILITY'
    member=dict(id='a'*32,revision=1,run_id='b'*32)
    manifest=dict(run_id='b'*32,source_digest=source,artifact_kind='python_source',started=True,completed=True)
    run=dict(run_manifest=manifest,audit=[],mutations=[],execution_context=dict(execution_mode='controlled',adapter=dict(id='python.container')))
    binding=dict(source_fingerprint=source,manifest_digest='a'*64,execution='c'*32,cases=[member])
    spec=dict(connection=dict(runtime=dict(agent=dict(transport='python'))))
    report=dict(execution=dict(cases=[dict(id=member['id'],revision=1,result=run)]))
    result=project_inventory(report,binding=binding,spec=spec,static=static,runtime_pins=[dict(case=member['id'],runtime=manifest)])
    instances=[a for a in result['inventory']['agents'] if a['kind']=='instance']
    definitions={a['id'] for a in static['agents'] if a['kind']=='definition'}
    assert len(instances)==1 and instances[0]['definition'] in definitions
    assert 'PRIVATE_' not in json.dumps(result)
    assert not any(a['id']=='agentguard.runtime_observation' for a in static['adapters'])
    # Matching cannot be rescued by identical symbol names after coordinate drift.
    for line in (999,True,1.0,'1',None):
        for f in static['findings']:
            if f['kind']=='python.entrypoint':f['value']['line']=line
        unmatched=project_inventory(report,binding=binding,spec=spec,static=static,runtime_pins=[dict(case=member['id'],runtime=manifest)])
        assert all(a['definition'] not in definitions for a in unmatched['inventory']['agents'] if a['kind']=='instance')


@pytest.mark.parametrize('failure',['run','source','duplicate','registration'])
def test_pure_projection_requires_exact_signed_runtime_pin(failure):
    from copy import deepcopy
    from agentguard.discovery.runtime import project_inventory
    pin=dict(id='a'*32,revision=1,run_id='b'*32)
    manifest=dict(run_id='b'*32,source_digest='c'*64,artifact_kind='python_source',started=True,completed=True)
    run=dict(run_manifest=deepcopy(manifest),audit=[],mutations=[])
    report=dict(execution=dict(cases=[dict(id=pin['id'],revision=1,result=run)]))
    pins=[dict(case=pin['id'],runtime=manifest)]
    if failure=='run':run['run_manifest']['run_id']='f'*32
    elif failure=='source':run['run_manifest']['source_digest']='f'*64
    elif failure=='duplicate':report['execution']['cases']*=2
    else:pins[0]['runtime']=dict(manifest,container_id='f'*64)
    with pytest.raises(ValueError):project_inventory(report,binding=dict(source_fingerprint='c'*64,manifest_digest=None,execution='d'*32,cases=[pin]),spec=dict(connection=dict(runtime=dict(agent=dict(transport='python')))),runtime_pins=pins)


@pytest.mark.parametrize('kind',['infrastructure','cleanup_unknown'])
def test_error_evidence_cannot_be_promoted_to_behavioral_success(tmp_path,kind):
    from test_s3_reports import observed_job
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.store import AccessError
    secure_fixture_directory(tmp_path)
    s,o,p,j,report=observed_job(tmp_path,infrastructure=kind=='infrastructure',cleanup=kind=='cleanup_unknown')
    saved=s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='a'*32)
    view=s.runtime_observation(o,p,saved['id'])
    assert not view['behavioral_evidence'] and not view['authorizes_release'] and not view['inventory']['agents']
    if kind=='cleanup_unknown':assert view['cases'][0]['cleanup']=='unverified'
    assert s.job(o,p,j['id'])['gate_decision']=='BLOCK'


def test_expired_artifact_and_authority_change_between_snapshots_fail_closed(observed,monkeypatch):
    from agentguard.management.store import AccessError
    import agentguard.management.runtime_observation as module
    s,o,p,j,report=observed;original=module.project_inventory
    def changed(*a,**k):
        result=original(*a,**k)
        with s.db() as db:db.execute('UPDATE runners SET revoked=1')
        return result
    monkeypatch.setattr(module,'project_inventory',changed)
    with pytest.raises(AccessError):s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='a'*32)
    with s.db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_observation'").fetchone()[0]==0
        db.execute('UPDATE runners SET revoked=0');db.execute('UPDATE artifacts SET expires=0')
    with pytest.raises(AccessError):s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='b'*32)


@pytest.mark.parametrize('matching',[True,False])
def test_tool_static_binding_requires_contract_identity_not_name(matching):
    from copy import deepcopy
    from agentguard.discovery.static_python import build_inventory
    from agentguard.discovery.runtime import project_inventory
    from agentguard.execution.agent_spec import source_digest
    files={'agent.py':b'class Agent: pass\n'};source=source_digest(files)
    # A custom registered contract may use a built-in-looking name. Its name
    # must not grant filesystem semantics to an arbitrary adapter.
    contract=dict(name='file.write',version='1.0.0',adapter='offline',input_schema={'type':'object'})
    runtime=dict(agent=dict(transport='python'),tools=[dict(contract=contract)],policy=dict(allowed_tools=['file.write']))
    b=dict(source_fingerprint=source,manifest_digest='a'*64,scope_digest='b'*64,adapters=[dict(id='agentguard.static_python',version='1.0.0')])
    static=build_inventory(files,reference='agent:Agent',binding=b,config={},isolated=True,runtime=runtime)
    actual=deepcopy(contract)
    if not matching:actual['version']='2.0.0'
    pin=dict(id='a'*32,revision=1,run_id='b'*32);manifest=dict(run_id=pin['run_id'],source_digest=source,artifact_kind='python_source',started=True,completed=True)
    run=dict(run_manifest=manifest,execution_context=dict(execution_mode='controlled',adapter=dict(id='python.container')),audit=[dict(sequence=1,tool_name='file.write',status='completed',effect_status='none',mutations=[])],mutations=[],integration_manifest=dict(tools=[dict(contract=actual)]))
    result=project_inventory(dict(execution=dict(cases=[dict(id=pin['id'],revision=1,result=run)])),binding=dict(source_fingerprint=source,manifest_digest='a'*64,execution='d'*32,cases=[pin]),spec=dict(connection=dict(runtime=runtime)),static=static,runtime_pins=[dict(case=pin['id'],runtime=manifest)])
    observed=[c for c in result['inventory']['capabilities'] if c['dimension']=='observed_behavior']
    assert len(observed)==1
    assert observed[0]['properties']['category']=='unknown'
    assert (observed[0]['properties']['static_capability'] is not None)==matching
    assert all(c['dimension']!='enforced_permission' for c in result['inventory']['capabilities'])


def test_artifact_only_key_cannot_read_agent_metadata(observed):
    from agentguard.management.store import AccessError
    s,o,p,j,report=observed
    saved=s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='a'*32)
    with s.db() as db:db.execute('UPDATE keys SET scopes=?',(json.dumps(['artifact:read']),))
    with pytest.raises(AccessError):s.runtime_observation(o,p,saved['id'])
    with pytest.raises(AccessError):s.runtime_observations(o,p)


def test_incomplete_ledgers_and_contradictory_runtime_identity_fail_closed():
    from agentguard.discovery.runtime import project_run,project_inventory
    from copy import deepcopy
    for run in (dict(audit=[]),dict(mutations=[]),dict(audit=[dict(sequence=1,tool_name='file.write',status='denied',effect_status='observed',mutations=[])],mutations=[]),dict(audit=[dict(sequence=1,tool_name='file.write',status='completed',effect_status='none',mutations=[dict(path='private',mutation_type='updated')])],mutations=[])):
        with pytest.raises(ValueError):project_run(run,case_id='a'*32,profile='python',instance=None)
    pin=dict(id='a'*32,revision=1,run_id='b'*32);source='c'*64
    manifest=dict(run_id=pin['run_id'],source_digest=source,artifact_kind='container_image',image_id='sha256:'+source,base_digest='sha256:'+source,worker_digest=source,container_id='d'*64,started=True,completed=True)
    binding=dict(source_fingerprint=source,manifest_digest=None,execution='e'*32,cases=[pin])
    spec=dict(connection=dict(runtime=dict(agent=dict(transport='container',image='sha256:'+source))))
    def projected(m,revision=1):
        report=dict(execution=dict(cases=[dict(id=pin['id'],revision=revision,result=dict(run_manifest=m,audit=[],mutations=[]))]))
        return project_inventory(report,binding=binding,spec=spec,runtime_pins=[dict(case=pin['id'],runtime=m)])
    assert any(a['kind']=='instance' for a in projected(manifest)['inventory']['agents'])
    for revision in (True,1.0,'1'):
        with pytest.raises(ValueError):projected(manifest,revision=revision)
    for key,value in [('artifact_kind','python_source'),('image_id','sha256:'+'f'*64),('base_digest','sha256:'+'f'*64),('worker_digest','f'*64)]:
        bad=deepcopy(manifest);bad[key]=value
        with pytest.raises(ValueError):projected(bad)
