"""Read-only runner observations. PYTEST_DONT_REWRITE: synthetic private input."""
import sqlite3
import pytest
from test_phase7_workflow import setup_project, approved_suite
from test_phase7_queue import runner

pytestmark = pytest.mark.integration

@pytest.fixture(autouse=True)
def private_root(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    secure_fixture_directory(tmp_path)


def snapshot(service):
    with sqlite3.connect(service.db_path.as_uri()+'?mode=ro', uri=True) as db:
        return list(db.iterdump())


def test_enrollment_is_not_contact_and_status_is_read_only(tmp_path):
    service, token, project = setup_project(tmp_path)
    worker = runner(service, token, project)
    before = snapshot(service)
    rows={r['id']:r for r in service.runners(token,project)}
    status = rows[worker['id']]['status']
    assert status['connection'] == 'unverified'
    assert status['execution'] == 'not_observed'
    assert status['delivery'] == 'not_reported'
    assert status['last_verified_contact'] is None
    assert snapshot(service) == before
    assert not status['authorizes_release']


@pytest.mark.parametrize('change',['issuer_expiry','issuer_revoke','legacy_contact','future_contact','stale_job','deadline','cancel'])
def test_status_never_invents_current_authority_or_execution(tmp_path,change):
    from agentguard.management.store import token_hash
    service,token,project=setup_project(tmp_path);now=service.clock();service.clock=lambda:now
    a=runner(service,token,project);_,suite=approved_suite(service,token,project)
    job=service.enqueue(token,project,suite['id'],'dimension');claim=service.claim(a['runner_token'])
    service.heartbeat(a['runner_token'],job['id'],claim['lease'])
    with service.db() as db:
        if change=='issuer_expiry':db.execute('UPDATE keys SET expires=? WHERE hash=?',(now-1,token_hash(token)))
        if change=='issuer_revoke':db.execute('UPDATE keys SET revoked=1 WHERE hash=?',(token_hash(token),))
        if change=='legacy_contact':db.execute("DELETE FROM audit WHERE action='runner.connection_verified'")
        if change=='future_contact':db.execute('UPDATE runners SET last_seen=?',(now+100,))
        if change=='stale_job':db.execute('UPDATE jobs SET updated=?',(now-31,))
        if change=='deadline':db.execute('UPDATE jobs SET started=?',(now-1000,))
        if change=='cancel':db.execute('UPDATE jobs SET cancel=1')
    before=snapshot(service)
    with service.status_db() as db:
        row=db.execute('SELECT * FROM runners WHERE id=?',(a['id'],)).fetchone()
        s=service._runner_view(db,row)['status']
    if change=='cancel':assert s['current_job']['cancellation_requested'] and not s['authorizes_release']
    else:assert s['execution']=='unknown_execution' and s['recovery_required']
    assert snapshot(service)==before


def test_pending_deletion_status_fails_without_applying_intent(tmp_path):
    from agentguard.management.operations import record_deletion
    from agentguard.management.locking import state_lock
    from agentguard.management.service import AccessError
    service,token,project=setup_project(tmp_path);runner(service,token,project)
    with state_lock(service.root):record_deletion(service,project=project)
    before=snapshot(service)
    with pytest.raises(AccessError,match='STATUS_MAINTENANCE_REQUIRED'):service.runners(token,project)
    assert snapshot(service)==before


def test_real_http_cli_consistency_and_no_claim(tmp_path):
    import json
    from typer.testing import CliRunner
    from agentguard.cli.main import app
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.credentials import private_file
    service,token,project=setup_project(tmp_path);a=runner(service,token,project)
    now=service.clock();service.clock=lambda:now
    key=tmp_path/'runner.key';private_file(key,lambda:dict(token=a['runner_token']))
    with running_server(service) as url:
        client=Client(url,a['runner_token']);before=snapshot(service)
        result=CliRunner().invoke(app,['management','runner-status','--server',url,'--credential-file',str(key),'--cache',str(tmp_path/'absent')])
        assert result.exit_code==0
        value=json.loads(result.stdout)
        assert value['server']==client.request('/api/runner/status')
        assert value['server']['status']['connection']=='unverified'
        assert snapshot(service)==before
        ping=client.request('/api/runner/ping',{})
        assert ping['status']['execution']=='idle'
        assert not ping['status']['authorizes_release']
    assert a['runner_token'] not in result.stdout


@pytest.mark.parametrize('state',['pending_upload','incomplete','acknowledged','corrupt','legacy_unverified'])
def test_cache_inspection_does_not_publish_purge_or_leak(tmp_path,state):
    from test_s2_cache import cache,claim,report,ack,SERVER,TOKEN
    from agentguard.management.cache import EvidenceCache
    c=cache(tmp_path);q=claim()
    if state=='legacy_unverified':
        (c.root/'.agentguard-runner-cache').write_bytes(b'private-runner-cache-v1')
    else:
        c.begin(q)
        if state!='incomplete':c.complete(q,report())
        if state=='acknowledged':c.acknowledge(q,report(),ack(q,report()))
        if state=='corrupt':c._path(q['project'],q['id']).write_text('{',encoding='utf-8')
    before={p.relative_to(c.root):p.read_bytes() for p in c.root.rglob('*') if p.is_file()}
    result=EvidenceCache.inspect(c.root,server=SERVER,credential=TOKEN)
    assert result['records'][0]['state']==state
    assert result['recovery_required']==(state!='acknowledged')
    assert TOKEN not in str(result) and q['lease'] not in str(result)
    assert before=={p.relative_to(c.root):p.read_bytes() for p in c.root.rglob('*') if p.is_file()}


def test_missing_cache_and_guard_are_never_created(tmp_path):
    from agentguard.management.cache import EvidenceCache
    from test_s2_cache import SERVER,TOKEN,cache
    missing=tmp_path/'missing'
    assert EvidenceCache.inspect(missing,server=SERVER,credential=TOKEN)['state']=='not_present'
    assert not missing.exists()
    c=cache(tmp_path);(c.root/c._guard_name()).unlink()
    assert EvidenceCache.inspect(c.root,server=SERVER,credential=TOKEN)['state']=='unverified'
    assert not (c.root/c._guard_name()).exists()


def test_cache_busy_and_wrong_owner_fail_closed(tmp_path):
    from agentguard.management.cache import EvidenceCache
    from test_s2_cache import SERVER,TOKEN,cache
    c=cache(tmp_path)
    with c.session():
        assert EvidenceCache.inspect(c.root,server=SERVER,credential=TOKEN)['state']=='unverified'
    result=EvidenceCache.inspect(c.root,server=SERVER,credential='ag7r_'+'x'*43)
    assert result['state']=='unverified' and result['recovery_required']


def test_revocation_multiple_runners_and_read_only_auth_boundary(tmp_path):
    from agentguard.management.service import AccessError
    service,token,project=setup_project(tmp_path)
    a=runner(service,token,project);b=runner(service,token,project)
    service.runner_ping(a['runner_token']);service.revoke_runner(token,project,b['id'])
    rows={r['id']:r['status'] for r in service.runners(token,project)}
    assert rows[a['id']]['execution']=='idle' and rows[b['id']]['authorization']=='revoked'
    with pytest.raises(AccessError):service.runner_status(b['runner_token'])
    with pytest.raises(AccessError):service.runner_ping(b['runner_token'])
    other=service.create_project(token,'Other')
    service.add_member(token,other['id'],'other','admin')
    outsider=service.issue_key(token,other['id'],'other',['project:admin'])
    with pytest.raises(AccessError):service.runners(outsider['token'],project)


def test_contact_is_historical_across_server_restart(tmp_path):
    from agentguard.management.service import ControlPlane
    service,token,project=setup_project(tmp_path);now=service.clock();service.clock=lambda:now
    a=runner(service,token,project);service.runner_ping(a['runner_token'])
    restarted=ControlPlane(service.root,clock=lambda:now+31)
    s=restarted.runner_status(a['runner_token'])['status']
    assert s['connection']=='disconnected' and s['execution']=='not_observed'
    assert s['local_process']=='not_reported'
    assert not s['authorizes_release']


def test_contact_and_expired_lease_observation_without_reconciliation(tmp_path):
    service, token, project = setup_project(tmp_path)
    now = service.clock(); service.clock = lambda: now
    worker = runner(service, token, project)
    service.runner_ping(worker['runner_token'])
    assert service.runner_status(worker['runner_token'])['status']['execution'] == 'idle'
    _, suite = approved_suite(service, token, project)
    job = service.enqueue(token, project, suite['id'], 'status')
    claim = service.claim(worker['runner_token'])
    assert service.runner_status(worker['runner_token'])['status']['execution'] == 'admitted'
    service.heartbeat(worker['runner_token'], job['id'], claim['lease'])
    assert service.runner_status(worker['runner_token'])['status']['execution'] == 'active'
    service.clock = lambda: now + 31
    before = snapshot(service)
    status = service.runner_status(worker['runner_token'])['status']
    assert status['connection'] == 'disconnected'
    assert status['execution'] == 'unknown_execution'
    assert status['recovery_required']
    assert snapshot(service) == before


@pytest.mark.parametrize('mode',['DELETE','TRUNCATE','PERSIST','WAL'])
def test_status_preserves_existing_sqlite_journal_mode(tmp_path,mode):
    service,owner,project=setup_project(tmp_path);worker=runner(service,owner,project)
    holder=sqlite3.connect(service.db_path)
    try:
        assert holder.execute('PRAGMA journal_mode='+mode).fetchone()[0].upper()==mode
        # TRUNCATE/PERSIST are connection-local, unlike persistent WAL mode.
        # Keep the configuring connection and compare a new reader to its own
        # initial mode, rather than assuming all connections inherit the setting.
        reader=sqlite3.connect(service.db_path.as_uri()+'?mode=ro',uri=True)
        try:
            initial=reader.execute('PRAGMA journal_mode').fetchone()[0]
            before=snapshot(service)
            assert service.runner_status(worker['runner_token'])['status']['connection']=='unverified'
            assert snapshot(service)==before
            assert holder.execute('PRAGMA journal_mode').fetchone()[0].upper()==mode
            assert reader.execute('PRAGMA journal_mode').fetchone()[0]==initial
        finally:reader.close()
    finally:holder.close()


def test_old_server_cli_is_unverified_without_claim_fallback(tmp_path):
    import json
    from typer.testing import CliRunner
    from agentguard.cli.main import app
    from agentguard.management.http import running_server
    from agentguard.management.credentials import private_file
    from agentguard.management.service import AccessError
    service,owner,project=setup_project(tmp_path);worker=runner(service,owner,project)
    key=tmp_path/'runner.key';private_file(key,lambda:dict(token=worker['runner_token']))
    calls=[]
    def unsupported(token):calls.append('status');raise AccessError('NOT_FOUND',404)
    def forbidden(token):calls.append('claim');raise AssertionError('Status must not claim')
    service.runner_status=unsupported;service.claim=forbidden
    with running_server(service) as url:
        result=CliRunner().invoke(app,['management','runner-status','--server',url,'--credential-file',str(key),'--cache',str(tmp_path/'missing')])
    assert result.exit_code==0 and calls==['status']
    assert json.loads(result.stdout)['server']==dict(state='unverified',code='STATUS_UNSUPPORTED')


def test_cross_workspace_status_is_denied(tmp_path):
    from agentguard.management.service import AccessError
    service,owner,project=setup_project(tmp_path);runner(service,owner,project)
    other=service.create_workspace(owner,'other-owner','Other tenant')
    with pytest.raises(AccessError):service.runners(other['token'],project)


def test_status_rejects_journal_change_during_snapshot(tmp_path):
    from agentguard.management.operations import record_deletion
    from agentguard.management.locking import state_lock
    from agentguard.management.service import AccessError
    service,owner,project=setup_project(tmp_path)
    with pytest.raises(AccessError,match='STATUS_SNAPSHOT_CHANGED'):
        with service.status_db():
            with state_lock(service.root):record_deletion(service,project=project)


def test_ping_does_not_apply_pending_deletion_or_unlink_scenario_storage(tmp_path):
    from agentguard.management.operations import record_deletion
    from agentguard.management.locking import state_lock
    from agentguard.management.service import AccessError
    service,owner,project=setup_project(tmp_path)
    approved_suite(service,owner,project);worker=runner(service,owner,project)
    path=service.scenario_repository_path(project);before=path.read_bytes()
    with state_lock(service.root):record_deletion(service,project=project)
    caught=None
    try:service.runner_ping(worker['runner_token'])
    except AccessError as error:caught=error.code
    assert path.exists() and path.read_bytes()==before
    assert caught=='STATUS_MAINTENANCE_REQUIRED'
