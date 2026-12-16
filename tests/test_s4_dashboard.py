"""Real SQLite/HTTP discovery views; no customer code or private evidence access.
PYTEST_DONT_REWRITE: synthetic credentials stay out of failure locals.
"""
import json
import pytest

pytestmark = pytest.mark.integration


@pytest.fixture
def discovery(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from test_s4_static_python import production_claim
    from agentguard.discovery.producer import inspect_claim
    secure_fixture_directory(tmp_path)
    s, owner, project, runner, root, operation, claim = production_claim(tmp_path)
    receipt = s.finish_discovery(runner['runner_token'], operation=operation['id'],
                                 lease=claim['lease'], result=inspect_claim(root, claim))
    return s, owner, project, runner, claim['binding']['connection'], receipt, root


def test_dashboard_is_connection_bound_verified_and_read_only(discovery):
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    s, owner, project, runner, connection, receipt, _ = discovery
    with s.status_db() as db:
        before = {t: [tuple(r) for r in db.execute('SELECT * FROM '+t)]
                  for t in ('objects', 'jobs', 'usage', 'audit')}
    with running_server(s) as url:
        view = Client(url, owner).request('/api/projects/'+project+'/connections/'+connection+'/discovery-dashboard')
    assert view['connection'] == connection and view['project'] == project
    assert view['automatic_revision'] == receipt['revision']
    assert {r['id'] for r in view['revisions']} == {receipt['revision']}
    assert view['authorizes_release'] is False and view['agent_invoked'] is False
    with s.status_db() as db:
        assert before == {t: [tuple(r) for r in db.execute('SELECT * FROM '+t)] for t in before}


def test_multiple_current_revisions_require_explicit_selection(discovery):
    from agentguard.discovery.producer import inspect_claim
    s, owner, project, runner, connection, receipt, root = discovery
    cap = s._discovery_cap
    with s.status_db() as db:
        actor = db.execute('SELECT * FROM runners WHERE id=?', (runner['id'],)).fetchone()
        advertised = cap(db, actor)
    operation = s.request_discovery(owner, project, connection=connection, runner_id=runner['id'], request_key='f'*32)
    claim = s.claim_discovery(runner['runner_token'], workspace_id=advertised['workspace_id'], session=advertised['session'])
    second = s.finish_discovery(runner['runner_token'], operation=operation['id'], lease=claim['lease'], result=inspect_claim(root, claim))
    view = s.discovery_dashboard(owner, project, connection)
    assert view['automatic_revision'] is None
    assert {r['id'] for r in view['revisions']} == {receipt['revision'], second['revision']}


@pytest.mark.parametrize('limit', [0, 51, True, 1.0])
def test_dashboard_query_limits_are_strict(discovery, limit):
    from agentguard.management.store import AccessError
    s, owner, project, _, connection, _, _ = discovery
    with pytest.raises(AccessError):
        s.discovery_dashboard(owner, project, connection, limit=limit)


def test_dashboard_rejects_cross_project_and_corrupt_revision(discovery):
    from agentguard.management.store import AccessError
    s, owner, project, _, connection, receipt, _ = discovery
    other = s.create_project(owner, 'Other project')['id']
    with pytest.raises(AccessError):
        s.discovery_dashboard(owner, other, connection)
    with s.db() as db:
        db.execute('UPDATE objects SET payload=? WHERE id=?', ('{}', receipt['revision']))
    with pytest.raises((AccessError, ValueError)):
        s.discovery_dashboard(owner, project, connection)


def test_observation_options_never_execute_or_disclose_report(tmp_path):
    from test_s3_reports import observed_job
    from scripts.sprint1_verification_support import secure_fixture_directory
    secure_fixture_directory(tmp_path)
    s, owner, project, job, report = observed_job(tmp_path)
    with s.status_db() as db:
        before = {t: [tuple(r) for r in db.execute('SELECT * FROM '+t)] for t in ('jobs', 'usage', 'artifacts', 'objects')}
    view = s.runtime_observation_options(owner, project, job['id'])
    assert view['job'] == job['id'] and view['automatic_revision'] is None
    assert view['candidates'] == [] and view['authorizes_release'] is False
    assert 'worker_output' not in json.dumps(view) and 'report' not in view
    with s.status_db() as db:
        assert before == {t: [tuple(r) for r in db.execute('SELECT * FROM '+t)] for t in before}


@pytest.mark.parametrize('change',['source','runner'])
def test_stale_or_revoked_discovery_never_auto_selects(discovery,change):
    s,owner,project,runner,connection,receipt,_=discovery
    with s.db() as db:
        if change=='runner':db.execute('UPDATE runners SET revoked=1 WHERE id=?',(runner['id'],))
        else:
            row=db.execute('SELECT payload FROM objects WHERE id=?',(connection,)).fetchone()
            value=json.loads(row[0]);value['artifact_digest']='f'*64
            db.execute('UPDATE objects SET payload=? WHERE id=?',(json.dumps(value),connection))
    view=s.discovery_dashboard(owner,project,connection)
    assert view['automatic_revision'] is None
    assert {r['validity'] for r in view['revisions']}=={'invalidated' if change=='runner' else 'stale'}


@pytest.mark.parametrize('change',['expired','revoked','cross_tenant'])
def test_dashboard_authority_is_checked_before_metadata(discovery,change):
    from agentguard.management.store import AccessError,token_hash
    s,owner,project,_,connection,_,_=discovery
    if change=='cross_tenant':
        account=s.create_workspace(owner,'isolated-user','isolated-account')
        other=account['token']
    else:
        with s.db() as db:db.execute('UPDATE keys SET '+('expires=0' if change=='expired' else 'revoked=1')+' WHERE hash=?',(token_hash(owner),))
        other=owner
    with pytest.raises(AccessError):s.discovery_dashboard(other,project,connection)


@pytest.mark.parametrize('offset',[-1,101,True,1.0])
def test_history_offset_is_bounded_and_strict(discovery,offset):
    from agentguard.management.store import AccessError
    s,o,p,_,c,_,_=discovery
    with pytest.raises(AccessError):s.discovery_dashboard(o,p,c,offset=offset)


def test_runtime_listing_filters_connection_and_retains_unverified_label(tmp_path):
    from test_s3_reports import observed_job
    from scripts.sprint1_verification_support import secure_fixture_directory
    secure_fixture_directory(tmp_path);s,o,p,j,report=observed_job(tmp_path)
    record=s.create_runtime_observation(o,p,job_id=j['id'],report=report,static_revision=None,request_key='a'*32)
    with s.status_db() as db:spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0])
    connection=spec['connection_id']
    other=s.connect(o,p,'Other connection',spec['connection']['runtime'],artifact_digest='a'*64)
    assert s.runtime_observations(o,p,connection=other['id'])['items']==[]
    selected=s.runtime_observations(o,p,connection=connection)
    assert {r['id'] for r in selected['items']}=={record['id']}
    assert all(r['validity']=='not_rechecked' for r in selected['items'])
    assert s.runtime_observations(o,p,connection=connection,offset=1)['items']==[]


def test_job_options_are_connection_bound_retention_checked_and_read_only(tmp_path):
    from test_s3_reports import observed_job
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    secure_fixture_directory(tmp_path);s,o,p,j,_=observed_job(tmp_path)
    with s.status_db() as db:spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(j['id'],)).fetchone()[0])
    c=spec['connection_id']
    with running_server(s) as url:
        row=Client(url,o).request('/api/projects/'+p+'/connections/'+c+'/observation-jobs?limit=20')
    assert {r['id'] for r in row['items']}=={j['id']} and all(r['eligible'] for r in row['items'])
    with s.db() as db:db.execute('UPDATE artifacts SET expires=0 WHERE job=?',(j['id'],))
    row=s.runtime_observation_jobs(o,p,c)
    assert all(r['eligible'] is False for r in row['items'])
    assert row['authorizes_release'] is False and row['agent_invoked'] is False


@pytest.mark.parametrize('read',['index','jobs','observations'])
def test_policy_withheld_identity_is_not_returned_as_verified(discovery,read):
    from agentguard.management.store import AccessError
    s,o,p,_,c,_,_=discovery
    field='source_fingerprint' if read=='index' else 'connection'
    with s.db() as db:db.execute('UPDATE projects SET redact=? WHERE id=?',(json.dumps([field]),p))
    with pytest.raises(AccessError):
        if read=='index':s.discovery_dashboard(o,p,c)
        elif read=='jobs':s.runtime_observation_jobs(o,p,c)
        else:
            # Empty listings have no connection field to redact. This read is
            # still authenticated; a supplied ID is not authority by itself.
            s.runtime_observations(o,p,connection='f'*32)
