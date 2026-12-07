"""Real SQLite lifecycle with a test-only deterministic inventory producer."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import pytest
from test_s3_source_inspection import prepared,complete
from test_s4_discovery_models import inventory
from agentguard.management.store import AccessError

pytestmark=pytest.mark.integration


def setup_discovery(tmp_path):
    s,o,p,w,source=prepared(tmp_path)
    row,claim,result,view=complete(s,o,p,w,source,tmp_path)
    connection=s.connect(o,p,'Synthetic inventory target',source['runtime'],source_inspection=row['id'],source_draft=source['source_draft'])
    s.discovery_capabilities(w['runner_token'],workspace_id='a'*64,session='b'*32,
        adapters=[dict(id='agentguard.inventory',version='1.0.0')])
    request=dict(connection=connection['id'],runner_id=w['id'],request_key='e'*32,config={})
    return s,o,p,w,request


def produce(claim):
    # This producer lives only in tests. It reads/imports/executes no agent code.
    raw=inventory();binding=claim['binding']
    raw.update(source_fingerprint=binding['source_fingerprint'],manifest_digest=binding['manifest_digest'])
    raw['evidence'][0].update(source_fingerprint=binding['source_fingerprint'],scope_digest=binding['scope_digest'])
    return dict(binding=binding,inventory=raw)


def test_request_claim_finish_is_separate_immutable_and_idempotent(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path)
    row=s.request_discovery(o,p,**args)
    assert s.request_discovery(o,p,**args)['id']==row['id']
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32)
    result=produce(claim)
    receipt=s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)
    assert receipt==s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)
    view=s.discovery_revision(o,p,receipt['revision'])
    assert view['validity']=='current' and view['authorizes_release'] is False
    assert view['behavioral_evidence'] is False and view['coverage_complete'] is False
    with s.status_db() as db:
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM usage').fetchone()[0]==0
        assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==1
    result['inventory']['config']={'changed':True}
    with pytest.raises((AccessError,ValueError)):s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)


def test_concurrent_claim_and_finish_are_single_publication(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    with ThreadPoolExecutor(2) as pool:
        claims=list(pool.map(lambda _:s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32),range(2)))
    assert sum(c is not None for c in claims)==1
    claim=next(c for c in claims if c is not None);result=produce(claim)
    with ThreadPoolExecutor(2) as pool:
        receipts=list(pool.map(lambda _:s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result),range(2)))
    assert receipts[0]==receipts[1]
    with s.status_db() as db:
        assert db.execute("SELECT count(*) FROM audit WHERE action='discovery.completed'").fetchone()[0]==1


@pytest.mark.parametrize('transition',['cancel','expiry','restart','revoke','issuer','source'])
def test_finish_revalidates_current_authority_and_lifecycle(tmp_path,transition):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32)
    if transition=='cancel':s.cancel_discovery(o,p,row['id'])
    elif transition=='expiry':
        now=s.clock();s.clock=lambda:now+31
    elif transition=='restart':s.source_capabilities(w['runner_token'],workspace_id='a'*64,session='f'*32)
    elif transition=='revoke':s.revoke_runner(o,p,w['id'])
    elif transition=='issuer':
        with s.db() as db:db.execute('UPDATE keys SET revoked=1')
    else:
        with s.db() as db:
            item=json.loads(s._object(db,p,args['connection'],'connection')['payload']);item['artifact_digest']='f'*64
            db.execute('UPDATE objects SET payload=? WHERE id=?',(json.dumps(item),args['connection']))
    with pytest.raises(AccessError):s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=produce(claim))
    with s.status_db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==0


@pytest.mark.parametrize('field',['project','connection_fingerprint','source_fingerprint','manifest_digest','runner_id','workspace_id','session','request','scope_digest','adapters'])
def test_cross_binding_finish_rejected(tmp_path,field):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32);result=produce(claim)
    result['binding'][field]=[] if field=='adapters' else 'f'*len(result['binding'][field])
    with pytest.raises((AccessError,ValueError)):s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)


def test_request_key_conflict_and_unsupported_runner(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path);s.request_discovery(o,p,**args)
    with pytest.raises(AccessError):s.request_discovery(o,p,**dict(args,config={'changed':True}))
    from test_phase7_queue import runner
    other=runner(s,o,p);s.runner_ping(other['runner_token'])
    with pytest.raises(AccessError):s.request_discovery(o,p,**dict(args,runner_id=other['id'],request_key='f'*32))


@pytest.mark.parametrize('stage',['part','revision','audit'])
def test_finish_rollback_preserves_claim_without_orphan_publication(tmp_path,monkeypatch,stage):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32)
    put,event=s._discovery_put,s.event
    def fail_put(db,project,kind,value):
        result=put(db,project,kind,value)
        if kind==stage:raise OSError('synthetic disk failure')
        return result
    def fail_event(*a):
        event(*a)
        if a[-2]=='discovery.completed':raise OSError('synthetic audit failure')
    monkeypatch.setattr(s,'_discovery_put',fail_put)
    if stage=='audit':monkeypatch.setattr(s,'event',fail_event)
    with pytest.raises(OSError):s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=produce(claim))
    assert s.discovery_operation(o,p,row['id'])['state']=='inspecting'
    with s.status_db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind IN ('discovery_part','discovery_revision')").fetchone()[0]==0


@pytest.mark.parametrize('domain',['source','recovery','finish','part'])
def test_cross_domain_signature_cannot_authenticate_operation(tmp_path,domain):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    with s.db() as db:
        value=s._discovery_load(db,p,row['id'],'operation')
        if domain=='source':seal=s._source_seal(value)
        elif domain=='part':seal=s._discovery_seal('part',value)
        else:
            import hmac,hashlib
            seal=hmac.new(s.signing_key,('agentguard.'+domain+'.v1\0').encode()+json.dumps(value).encode(),hashlib.sha256).hexdigest()
        value['seal']=seal
        db.execute('UPDATE objects SET payload=? WHERE id=?',(json.dumps(value),row['id']))
    with pytest.raises(AccessError):s.discovery_operation(o,p,row['id'])


def test_wrong_lease_runner_project_and_tenant_cannot_read_or_finish(tmp_path):
    from test_phase7_queue import runner
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32)
    second=runner(s,o,p)
    for token,lease in [(w['runner_token'],'wrong'),(second['runner_token'],claim['lease'])]:
        with pytest.raises(AccessError):s.finish_discovery(token,operation=row['id'],lease=lease,result=produce(claim))
    other=s.create_project(o,'Different project')['id']
    with pytest.raises(AccessError):s.discovery_operation(o,other,row['id'])
    outsider=s.create_workspace(o,'Other operator','Other workspace')['token']
    with pytest.raises(AccessError):s.discovery_operation(outsider,p,row['id'])


@pytest.mark.parametrize('forgery',['human','controller','runtime','ai','enforced','observed'])
def test_customer_report_cannot_elevate_evidence_authority(tmp_path,forgery):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32);result=produce(claim)
    inv=result['inventory']
    if forgery=='human':inv['findings'][0]['verification']='human_confirmed'
    elif forgery in ('controller','runtime','ai'):
        for item in [inv['evidence'][0],inv['findings'][0]]:
            if forgery=='controller':item['authority']='controller_observed'
            else:item['origin']='runtime_observed' if forgery=='runtime' else 'ai_proposed'
    else:inv['capabilities']=[dict(id='cap-write',kind='resource',dimension='enforced_permission' if forgery=='enforced' else 'observed_behavior',evidence=['ev-main'])]
    with pytest.raises(AccessError):s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)


def test_secret_canary_rejected_without_persistence(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32);result=produce(claim)
    sentinel='ag7r_'+'Z'*43
    result['inventory']['findings'][0]['value']={'description':sentinel}
    with pytest.raises(AccessError) as exc:s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)
    assert sentinel not in str(exc.value)
    with s.status_db() as db:assert all(sentinel not in r[0] for r in db.execute('SELECT payload FROM objects'))


def test_large_result_is_atomic_and_existing_object_limit_is_preserved(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32);result=produce(claim)
    result['inventory']['findings'][0]['value']={'metadata':'x'*150000}
    receipt=s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)
    assert len(s.discovery_revision(o,p,receipt['revision'])['inventory']['findings'][0]['value']['metadata'])==150000
    with s.status_db() as db:assert db.execute('SELECT max(length(CAST(payload AS BLOB))) FROM objects').fetchone()[0]<=128*1024


def test_model_quota_and_storage_failure_leave_no_revision(tmp_path,monkeypatch):
    from agentguard.management import discovery
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32);result=produce(claim)
    result['inventory']['findings'][0]['value']={'metadata':'x'*262144}
    with pytest.raises(ValueError):s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)
    result=produce(claim)
    monkeypatch.setattr('agentguard.management.objects.logical_storage',lambda *_:10**10)
    with pytest.raises(AccessError):s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)
    with s.status_db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==0


def test_readonly_http_get_does_not_dispatch_or_write_business_data(tmp_path,monkeypatch):
    import hashlib
    from agentguard.management.http import make_server
    from agentguard.management.client import Client
    import threading
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    def forbidden(*a,**kw):raise AssertionError('GET must never dispatch maintenance or execution')
    for name in ('claim','claim_discovery','reconcile','purge_expired','recover_job','enqueue'):monkeypatch.setattr(s,name,forbidden)
    # handle_request avoids the separate production maintenance loop on purpose.
    server=make_server(s);url='http://127.0.0.1:'+str(server.server_port)
    before=hashlib.sha256(s.db_path.read_bytes()).hexdigest()
    try:
        thread=threading.Thread(target=lambda:[server.handle_request() for _ in range(3)]);thread.start()
        client=Client(url,o)
        view=client.request('/api/projects/'+p+'/discoveries/'+row['id'])
        assert view['state']=='queued' and 'lease' not in view
        assert len(client.request('/api/projects/'+p+'/discoveries?limit=1')['items'])==1
        with pytest.raises(Exception):client.request('/api/projects/'+p+'/discoveries?limit=101')
        thread.join(5);assert not thread.is_alive()
    finally:server.server_close()
    assert hashlib.sha256(s.db_path.read_bytes()).hexdigest()==before


def test_real_process_crash_rolls_back_and_restart_does_not_redispatch(tmp_path):
    import os,subprocess,sys
    from agentguard.management.service import ControlPlane
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    script='''import json,os,sys
from agentguard.management.service import ControlPlane
d=json.load(sys.stdin);s=ControlPlane(d['root'])
with s.db() as db:
 v=s._discovery_load(db,d['project'],d['operation'],'operation')
 v['state']='completed';s._discovery_update(db,d['operation'],v)
 s._discovery_put(db,d['project'],'revision',dict(operation=d['operation']))
 os._exit(73)
'''
    completed=subprocess.run([sys.executable,'-B','-c',script],input=json.dumps(dict(root=str(s.root),project=p,operation=row['id'])),text=True,capture_output=True,timeout=30)
    assert completed.returncode==73
    restarted=ControlPlane(s.root)
    assert restarted.discovery_operation(o,p,row['id'])['state']=='queued'
    claim=restarted.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32)
    assert claim['id']==row['id']
    restarted=ControlPlane(s.root)
    assert restarted.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32) is None
    with restarted.status_db() as db:
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==0


def test_installed_probe_contract_uses_real_http_and_never_executes(tmp_path):
    from scripts.s4_01_wheel_probe import verify
    result=verify()
    assert result['s4_01_real_http'] and result['agent_invocations']==0


@pytest.mark.parametrize('after_commit',[False,True])
def test_process_crash_during_or_after_finish_has_one_atomic_result(tmp_path,after_commit):
    import subprocess,sys
    from agentguard.management.service import ControlPlane
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32)
    script='''import json,os,sys
from agentguard.management.service import ControlPlane
d=json.load(sys.stdin);s=ControlPlane(d['root'])
if not d['after_commit']:
 original=s.event
 def crash(*args):
  original(*args)
  if args[-2]=='discovery.completed':os._exit(74)
 s.event=crash
s.finish_discovery(d['token'],operation=d['operation'],lease=d['lease'],result=d['result'])
os._exit(74)
'''
    child=subprocess.run([sys.executable,'-B','-c',script],input=json.dumps(dict(root=str(s.root),token=w['runner_token'],operation=row['id'],lease=claim['lease'],result=produce(claim),after_commit=after_commit)),text=True,capture_output=True,timeout=30)
    assert child.returncode==74
    s=ControlPlane(s.root);view=s.discovery_operation(o,p,row['id'])
    assert view['state']==('completed' if after_commit else 'inspecting')
    with s.status_db() as db:
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==int(after_commit)
    if after_commit:
        receipt=s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=produce(claim))
        assert receipt['revision']==view['revision']


def test_revision_remains_historical_and_corrupt_parts_fail_closed(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32)
    receipt=s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=produce(claim))
    with s.db() as db:
        connection=json.loads(s._object(db,p,args['connection'],'connection')['payload']);connection['artifact_digest']='f'*64
        db.execute('UPDATE objects SET payload=? WHERE id=?',(json.dumps(connection),args['connection']))
    view=s.discovery_revision(o,p,receipt['revision'])
    assert view['validity']=='stale' and not view['authorizes_release']
    with s.db() as db:
        revision=s._discovery_load(db,p,receipt['revision'],'revision')
        db.execute('UPDATE objects SET payload=? WHERE id=?',('{}',revision['parts'][0]))
    with pytest.raises(AccessError):s.discovery_revision(o,p,receipt['revision'])


def test_failed_expired_and_cancelled_operations_are_not_reclaimed(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path)
    for index,mode in enumerate(('failed','expired','cancelled')):
        row=s.request_discovery(o,p,**dict(args,request_key=f'{index+1:032x}'))
        if mode=='cancelled':s.cancel_discovery(o,p,row['id'])
        else:
            claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32)
            if mode=='failed':s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],error_code='DISCOVERY_FAILED')
            else:
                now=s.clock();s.clock=lambda:now+16
        assert s.discovery_operation(o,p,row['id'])['state']==mode
        assert s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32) is None


def test_capability_renegotiation_is_bounded_and_fences_old_session(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    s.source_capabilities(w['runner_token'],workspace_id='a'*64,session='f'*32)
    s.discovery_capabilities(w['runner_token'],workspace_id='a'*64,session='f'*32,adapters=[dict(id='agentguard.inventory',version='1.0.0')])
    assert s.discovery_operation(o,p,row['id'])['validity']=='invalidated'
    with s.status_db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_capabilities'").fetchone()[0]==1


def test_version_mismatch_and_numeric_configuration_cannot_be_replayed(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path)
    with pytest.raises(AccessError):s.discovery_capabilities(w['runner_token'],workspace_id='a'*64,session='b'*32,adapters=[dict(id='agentguard.inventory',version='2.0.0')])
    row=s.request_discovery(o,p,**dict(args,config={'number':1}))
    with pytest.raises(AccessError):s.request_discovery(o,p,**dict(args,config={'number':True}))
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32);result=produce(claim)
    result['inventory']['config']={'number':True}
    with pytest.raises(AccessError):s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)


@pytest.mark.parametrize('mode',['file','observation'])
def test_evidence_locations_cannot_reference_unbound_file_or_run(tmp_path,mode):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32);result=produce(claim)
    result['inventory']['evidence'][0].update({'file_digest':'f'*64} if mode=='file' else {'observation_id':'invented-run'})
    with pytest.raises(AccessError):s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)


def test_rate_concurrency_and_retention_quotas_do_not_erase_operations(tmp_path,monkeypatch):
    s,o,p,w,args=setup_discovery(tmp_path);first=s.request_discovery(o,p,**args)
    with pytest.raises(AccessError,match='DISCOVERY_BUSY'):s.request_discovery(o,p,**dict(args,request_key='f'*32))
    s.cancel_discovery(o,p,first['id'])
    for index in range(3):
        row=s.request_discovery(o,p,**dict(args,request_key=f'{index+1:032x}'));s.cancel_discovery(o,p,row['id'])
    with pytest.raises(AccessError,match='DISCOVERY_RATE_LIMIT'):s.request_discovery(o,p,**dict(args,request_key='f'*32))
    monkeypatch.setattr('agentguard.management.discovery.MAX_OPERATIONS',4)
    with pytest.raises(AccessError,match='DISCOVERY_RETENTION_QUOTA'):s.request_discovery(o,p,**dict(args,request_key='f'*32))
    assert len(s.discovery_operations(o,p)['items'])==4


def test_request_transaction_rollback_does_not_leave_an_untracked_operation(tmp_path,monkeypatch):
    s,o,p,w,args=setup_discovery(tmp_path);original=s.event
    def fail(*a):
        original(*a)
        if a[-2]=='discovery.request':raise OSError('synthetic request failure')
    monkeypatch.setattr(s,'event',fail)
    with pytest.raises(OSError):s.request_discovery(o,p,**args)
    with s.status_db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_operation'").fetchone()[0]==0


@pytest.mark.parametrize('kind',['requestor_expired','runner_issuer_lost'])
def test_expiry_and_issuer_role_change_invalidate_admission(tmp_path,kind):
    from test_phase7_workflow import setup_project
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32)
    if kind=='requestor_expired':
        with s.db() as db:db.execute('UPDATE keys SET expires=0')
    else:
        # Workspace demotion alone leaves the explicit project-owner grant.
        # Remove both grants to exercise an actual issuer-authority loss.
        with s.db() as db:
            db.execute("UPDATE workspace_members SET role='viewer'")
            db.execute("UPDATE members SET role='viewer'")
    with pytest.raises(AccessError):s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=produce(claim))


def test_signed_synthetic_restore_preserves_inventory_and_revokes_authority(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.operations import backup,restore
    from agentguard.management.service import ControlPlane
    secure_fixture_directory(tmp_path)
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32)
    receipt=s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=produce(claim))
    expected=s.discovery_revision(o,p,receipt['revision'])
    archive=tmp_path/'synthetic-discovery.agbackup'
    assert backup(s,archive)['backup_verified']
    target=tmp_path/'restored'
    assert restore(archive,target,signing_key=s.key_path,deletions=s.root/'deletions.json')['credentials_revoked']
    recovered=ControlPlane(target)
    with recovered.status_db() as db:
        saved,inventory=recovered._discovery_read_inventory(db,p,receipt['revision'])
        assert inventory.canonical()==expected['inventory']
        assert saved['content_digest']==expected['content_digest']
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert db.execute('SELECT count(*) FROM keys WHERE revoked=0').fetchone()[0]==0
    with pytest.raises(AccessError):recovered.discovery_revision(o,p,receipt['revision'])
    assert s.discovery_revision(o,p,receipt['revision'])==expected


def test_signed_record_cannot_be_replayed_under_another_object_identity(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    duplicate='9'*32
    with s.db() as db:
        db.execute("INSERT INTO objects SELECT ?,project,kind,payload,created FROM objects WHERE id=?",(duplicate,row['id']))
    with pytest.raises(AccessError,match='DISCOVERY_RECORD_UNVERIFIED'):s.discovery_operation(o,p,duplicate)


def test_opaque_lease_echo_in_free_metadata_is_rejected(tmp_path):
    s,o,p,w,args=setup_discovery(tmp_path);row=s.request_discovery(o,p,**args)
    claim=s.claim_discovery(w['runner_token'],workspace_id='a'*64,session='b'*32);result=produce(claim)
    result['inventory']['findings'][0]['value']={'notes':claim['lease']}
    with pytest.raises(AccessError,match='DISCOVERY_SENSITIVE_CONTENT_REJECTED'):
        s.finish_discovery(w['runner_token'],operation=row['id'],lease=claim['lease'],result=result)
    with s.status_db() as db:
        assert all(claim['lease'] not in r[0] for r in db.execute('SELECT payload FROM objects'))
