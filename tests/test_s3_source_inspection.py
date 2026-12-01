"""Synthetic filesystem and transactional source inspection; no customer sources.
PYTEST_DONT_REWRITE
"""
import json
import threading
from concurrent.futures import ThreadPoolExecutor
import pytest
from test_phase7_workflow import setup_project,runtime
from test_phase7_queue import runner
from agentguard.execution.agent_spec import AgentLaunchSpec
from agentguard.management.store import AccessError

pytestmark=pytest.mark.integration

def prepared(tmp_path):
    s,o,p=setup_project(tmp_path);w=runner(s,o,p)
    s.runner_ping(w['runner_token'])
    s.source_capabilities(w['runner_token'],workspace_id='a'*64,session='b'*32)
    request=dict(runner_id=w['id'],runtime=runtime(),source_draft='c'*32,request_key='d'*32)
    return s,o,p,w,request

def test_runner_owned_request_is_separate_and_cannot_authorize_release(tmp_path):
    s,o,p,w,request=prepared(tmp_path)
    row=s.request_source_inspection(o,p,**request)
    assert row['state']=='queued' and not row['behavioral_evidence'] and not row['authorizes_release']
    assert s.request_source_inspection(o,p,**request)['id']==row['id']
    claim=s.claim_source_inspection(w['runner_token'],session='b'*32,workspace_id='a'*64)
    assert claim['id']==row['id']
    with s.db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

def test_python_inspection_never_imports_and_uses_canonical_digest(tmp_path):
    from agentguard.execution.source_inspection import inspect_source
    root=tmp_path/'source';root.mkdir()
    (root/'agent.py').write_text("raise RuntimeError('must never import')\n",encoding='utf-8')
    value=inspect_source(root,runtime(),budget_seconds=5)
    assert value['artifact_digest']==AgentLaunchSpec(reference='agent:Agent',source_dir=root).sources()[1]
    assert value['manifest']['file_count']==1
    assert 'must never import' not in json.dumps(value) and 'agent.py' not in json.dumps(value)

def test_concurrent_claim_is_single_dispatch(tmp_path):
    s,o,p,w,request=prepared(tmp_path);s.request_source_inspection(o,p,**request)
    def claim(_):return s.claim_source_inspection(w['runner_token'],session='b'*32,workspace_id='a'*64)
    with ThreadPoolExecutor(2) as pool:rows=list(pool.map(claim,range(2)))
    assert sum(row is not None for row in rows)==1

def complete(s,o,p,w,request,tmp_path):
    from agentguard.execution.source_inspection import inspect_source
    root=tmp_path/'source';root.mkdir(exist_ok=True)
    (root/'agent.py').write_text('class Agent: pass\n',encoding='utf-8')
    row=s.request_source_inspection(o,p,**request)
    claim=s.claim_source_inspection(w['runner_token'],session='b'*32,workspace_id='a'*64)
    result=inspect_source(root,request['runtime']);result.update(inspection_id=claim['id'],source_draft=claim['source_draft'],scope_fingerprint=claim['scope_fingerprint'],workspace_id=claim['workspace_id'],session=claim['session'])
    view=s.finish_source_inspection(w['runner_token'],inspection_id=claim['id'],lease=claim['lease'],result=result)
    return row,claim,result,view

def test_registration_is_atomic_single_use_and_runtime_bound(tmp_path):
    s,o,p,w,request=prepared(tmp_path);row,claim,result,view=complete(s,o,p,w,request,tmp_path)
    kwargs=dict(source_inspection=row['id'],source_draft=request['source_draft'])
    wrong=runtime();wrong['policy']['allowed_tools']=[]
    with pytest.raises(AccessError):s.connect(o,p,'Wrong',wrong,**kwargs)
    saved=s.connect(o,p,'Correct',runtime(),**kwargs)
    assert saved['artifact_digest']==result['artifact_digest'] and saved['verified'] is False
    assert s.connect(o,p,'Correct',runtime(),**kwargs)['id']==saved['id']
    with pytest.raises(AccessError):s.connect(o,p,'Another connection',runtime(),**kwargs)
    assert len(s.objects(o,p,'connection'))==1
    with s.db() as db:
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM usage').fetchone()[0]==0

@pytest.mark.parametrize('field',['inspection_id','source_draft','scope_fingerprint','workspace_id','session'])
def test_replayed_or_cross_bound_results_fail_closed(tmp_path,field):
    s,o,p,w,request=prepared(tmp_path);row=s.request_source_inspection(o,p,**request)
    claim=s.claim_source_inspection(w['runner_token'],session='b'*32,workspace_id='a'*64)
    report=dict(inspection_id=claim['id'],source_draft=claim['source_draft'],scope_fingerprint=claim['scope_fingerprint'],workspace_id=claim['workspace_id'],session=claim['session'],artifact_digest='a'*64,
        manifest=dict(schema_version=1,file_count=1,total_bytes=1,files=[dict(path_digest='c'*64,content_digest='d'*64,bytes=1)]))
    report[field]='f'*len(report[field])
    with pytest.raises(AccessError):s.finish_source_inspection(w['runner_token'],inspection_id=row['id'],lease=claim['lease'],result=report)
    assert s.source_inspection(o,p,row['id'])['state']=='inspecting'

@pytest.mark.parametrize('transition',['cancel','revoke','issuer','deadline','restart'])
def test_pending_inspection_invalidations_cannot_register(tmp_path,transition):
    s,o,p,w,request=prepared(tmp_path);row=s.request_source_inspection(o,p,**request)
    if transition=='cancel':s.cancel_source_inspection(o,p,row['id'])
    elif transition=='revoke':s.revoke_runner(o,p,w['id'])
    elif transition=='issuer':
        with s.db() as db:db.execute('UPDATE keys SET revoked=1')
    elif transition=='deadline':
        now=s.clock();s.clock=lambda:now+121
    else:s.source_capabilities(w['runner_token'],workspace_id='a'*64,session='e'*32)
    with pytest.raises(AccessError):s.connect(o,p,'Denied',runtime(),source_inspection=row['id'],source_draft=request['source_draft'])
    with s.db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind='connection'").fetchone()[0]==0

def test_wrong_project_runner_lease_and_record_tampering(tmp_path):
    s,o,p,w,request=prepared(tmp_path);row=s.request_source_inspection(o,p,**request)
    other=s.create_project(o,'Other')['id']
    with pytest.raises(AccessError):s.source_inspection(o,other,row['id'])
    w2=runner(s,o,p);s.runner_ping(w2['runner_token'])
    s.source_capabilities(w2['runner_token'],workspace_id='a'*64,session='e'*32)
    assert s.claim_source_inspection(w2['runner_token'],session='e'*32,workspace_id='a'*64) is None
    claim=s.claim_source_inspection(w['runner_token'],session='b'*32,workspace_id='a'*64)
    with pytest.raises(AccessError):s.finish_source_inspection(w['runner_token'],inspection_id=row['id'],lease='wrong',error_code='INSPECTION_FAILED')
    with s.db() as db:
        raw=json.loads(db.execute('SELECT payload FROM objects WHERE id=?',(row['id'],)).fetchone()[0]);raw['state']='completed'
        db.execute('UPDATE objects SET payload=? WHERE id=?',(json.dumps(raw),row['id']))
    with pytest.raises(AccessError):s.source_inspection(o,p,row['id'])

def test_native_symlink_or_junction_does_not_escape_workspace(tmp_path):
    import os,subprocess
    from agentguard.execution.source_inspection import inspect_source
    root=tmp_path/'source';root.mkdir();outside=tmp_path/'outside';outside.mkdir()
    (outside/'agent.py').write_text('PRIVATE_FIXTURE_DO_NOT_SHARE',encoding='utf-8')
    link=root/'linked'
    if os.name=='nt':
        result=subprocess.run(['cmd','/c','mklink','/J',str(link),str(outside)],capture_output=True)
        assert result.returncode==0
    else:link.symlink_to(outside,target_is_directory=True)
    value=runtime();value['agent']['source_dir']='linked'
    with pytest.raises((ValueError,OSError)):inspect_source(root,value)

@pytest.mark.parametrize('scope',['../outside','/tmp','C:/outside','a/../../outside','\\\\server\\share'])
def test_unsafe_source_scope_is_rejected(tmp_path,scope):
    from agentguard.execution.source_inspection import inspect_source
    value=runtime();value['agent']['source_dir']=scope
    with pytest.raises((ValueError,OSError,AccessError)):inspect_source(tmp_path,value)

def test_sensitive_files_are_not_enumerated_or_transmitted(tmp_path):
    from agentguard.execution.source_inspection import bounded_inspect_source
    (tmp_path/'agent.py').write_text('class Agent: pass\n',encoding='utf-8')
    (tmp_path/'.env').write_text('PRIVATE_ENV_SENTINEL',encoding='utf-8')
    (tmp_path/'private.key').write_text('PRIVATE_KEY_SENTINEL',encoding='utf-8')
    (tmp_path/'credential.py').write_text('PRIVATE_OTHER_SOURCE_SENTINEL',encoding='utf-8')
    result=bounded_inspect_source(tmp_path,runtime())
    assert result['manifest']['file_count']==1
    assert all(marker not in json.dumps(result) for marker in ['PRIVATE','credential.py','.env','private.key','agent.py'])

def test_native_source_mutation_is_denied_or_invalidates_snapshot(tmp_path,monkeypatch):
    import os
    from agentguard.execution.source_inspection import read_python_snapshot,SourceInspectionError
    target=tmp_path/'agent.py';target.write_bytes(b'original')
    original=os.read;changed=[]
    def read(fd,count):
        if not changed:
            try:target.write_bytes(b'replaced');changed.append('written')
            except PermissionError:changed.append('denied')
        return original(fd,count)
    monkeypatch.setattr(os,'read',read)
    if os.name=='nt':
        files,_=read_python_snapshot(tmp_path,'agent:Agent');assert changed==['denied'] and files['agent.py']==b'original'
    else:
        with pytest.raises(SourceInspectionError):read_python_snapshot(tmp_path,'agent:Agent')
        assert changed==['written']

def test_large_source_and_file_count_are_bounded(tmp_path):
    from agentguard.execution.source_inspection import inspect_source,SourceInspectionError
    target=tmp_path/'agent.py';target.write_bytes(b'x'*(1024*1024+1))
    with pytest.raises(SourceInspectionError):inspect_source(tmp_path,runtime())
    value=runtime();value['agent']['include_files']=[f'f{i}.py' for i in range(128)]
    with pytest.raises(SourceInspectionError):inspect_source(tmp_path,value)

def test_duplicate_finish_and_transaction_rollback_do_not_publish_twice(tmp_path,monkeypatch):
    s,o,p,w,request=prepared(tmp_path);row,claim,result,view=complete(s,o,p,w,request,tmp_path)
    with pytest.raises(AccessError):s.finish_source_inspection(w['runner_token'],inspection_id=row['id'],lease=claim['lease'],result=result)
    original=s._source_store
    def crash(*args):original(*args);raise RuntimeError('SYNTHETIC_COMMIT_FAILURE')
    monkeypatch.setattr(s,'_source_store',crash)
    with pytest.raises(RuntimeError):s.connect(o,p,'Rolled back',runtime(),source_inspection=row['id'],source_draft=request['source_draft'])
    assert s.objects(o,p,'connection')==[] and s.source_inspection(o,p,row['id'])['state']=='completed'

def test_real_http_private_runner_inspection_without_agent_or_source_upload(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    secure_fixture_directory(tmp_path)
    s,o,p=setup_project(tmp_path);w=runner(s,o,p)
    root=tmp_path/'source';root.mkdir();marker=tmp_path/'must-not-execute'
    (root/'agent.py').write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('RAW_CODE_SENTINEL')\nclass Agent: pass\n",encoding='utf-8')
    with running_server(s) as url:
        private=PrivateRunner(Client(url,w['runner_token']),source_root=root,cache_root=tmp_path/'cache',inspect_sources=True)
        assert private.run_once() is None
        client=Client(url,o);base='/api/projects/'+p
        request=client.request(base+'/source-inspections',dict(runner_id=w['id'],runtime=runtime(),source_draft='c'*32,request_key='d'*32))
        result=private.run_once()
        assert result['kind']=='source_inspection' and result['state']=='completed' and not result['agent_invoked']
        saved=client.request(base+'/connections',dict(name='Automatic source',runtime=runtime(),source_inspection=request['id'],source_draft='c'*32))
        assert saved['source_registration']['state']=='source_fingerprint_registered' and not saved['verified']
    assert not marker.exists()
    with s.db() as db:
        rows=''.join(row[0] for row in db.execute('SELECT payload FROM objects'))
        assert 'RAW_CODE_SENTINEL' not in rows and str(root) not in rows and s.signing_key.hex() not in rows
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

def test_old_server_opt_in_runner_falls_back_to_manual_protocol(tmp_path,monkeypatch):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management import http
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    secure_fixture_directory(tmp_path);s,o,p=setup_project(tmp_path);w=runner(s,o,p)
    original=http.dispatch;seen=[]
    def legacy(service,method,path,token,data,query):
        if 'source-capabilities' in path:raise AccessError('NOT_FOUND',404)
        if path=='/api/runner/claim':seen.append(data)
        return original(service,method,path,token,data,query)
    monkeypatch.setattr(http,'dispatch',legacy)
    with http.running_server(s) as url:
        private=PrivateRunner(Client(url,w['runner_token']),source_root=tmp_path,cache_root=tmp_path/'cache',inspect_sources=True)
        assert private.run_once() is None
    assert seen==[{}] and private.inspection_supported is False

def test_inspector_subprocess_crash_never_completes_or_redispatches(tmp_path):
    import subprocess,sys
    s,o,p,w,request=prepared(tmp_path);row=s.request_source_inspection(o,p,**request)
    s.claim_source_inspection(w['runner_token'],session='b'*32,workspace_id='a'*64)
    child=subprocess.run([sys.executable,'-I','-c','import os;os._exit(7)'],capture_output=True)
    assert child.returncode==7 and not child.stdout
    now=s.clock();s.clock=lambda:now+16
    assert s.source_inspection(o,p,row['id'])['state']=='expired'
    assert s.claim_source_inspection(w['runner_token'],session='b'*32,workspace_id='a'*64) is None
    with pytest.raises(AccessError):s.connect(o,p,'No evidence',runtime(),source_inspection=row['id'],source_draft=request['source_draft'])

def test_expected_digest_is_rechecked_when_build_consumes_sources(tmp_path):
    target=tmp_path/'agent.py';target.write_text('first',encoding='utf-8')
    expected=AgentLaunchSpec(reference='agent:Agent',source_dir=tmp_path).sources()[1]
    spec=AgentLaunchSpec(reference='agent:Agent',source_dir=tmp_path,expected_digest=expected)
    target.write_text('changed after admission',encoding='utf-8')
    with pytest.raises(ValueError,match='SOURCE_VERSION_MISMATCH'):spec.sources()

def test_inspection_request_rolls_back_on_crash_and_has_no_behavior_job(tmp_path,monkeypatch):
    s,o,p,w,request=prepared(tmp_path)
    original=s.event
    def crash(*args):original(*args);raise RuntimeError('SYNTHETIC_TRANSACTION_CRASH')
    monkeypatch.setattr(s,'event',crash)
    with pytest.raises(RuntimeError):s.request_source_inspection(o,p,**request)
    with s.db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE kind='source_inspection'").fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

def test_hardlinks_and_cancelled_reads_are_rejected(tmp_path):
    import os
    from agentguard.execution.source_inspection import inspect_source,SourceInspectionError,read_python_snapshot
    source=tmp_path/'agent.py';source.write_text('code',encoding='utf-8')
    os.link(source,tmp_path/'alias.py')
    with pytest.raises(SourceInspectionError):inspect_source(tmp_path,runtime())
    event=threading.Event();event.set()
    with pytest.raises(SourceInspectionError,match='INSPECTION_CANCELLED'):read_python_snapshot(tmp_path,'agent:Agent',cancel_event=event)

def test_container_digest_can_be_derived_but_http_identity_is_not_invented(tmp_path):
    s,o,p=setup_project(tmp_path)
    value=runtime();value['agent']=dict(transport='container',image='sha256:'+'f'*64)
    saved=s.connect(o,p,'Pinned container',value)
    assert saved['artifact_digest']=='f'*64 and not saved['verified']
    value['agent']=dict(transport='http',endpoint={'base_url':'https://agent.example.test'})
    with pytest.raises(AccessError,match='ARTIFACT_DIGEST_REQUIRED'):s.connect(o,p,'HTTP unknown artifact',value)

def test_total_bytes_and_inspection_deadline_are_bounded(tmp_path,monkeypatch):
    from agentguard.execution import source_inspection as reader
    for index in range(9):(tmp_path/('agent.py' if index==0 else f'f{index}.py')).write_bytes(b'x'*(1024*1024))
    value=runtime();value['agent']['include_files']=[f'f{i}.py' for i in range(1,9)]
    with pytest.raises(reader.SourceInspectionError,match='INSPECTION_BUDGET'):reader.inspect_source(tmp_path,value)
    ticks=iter([0,10]);monkeypatch.setattr(reader.time,'monotonic',lambda:next(ticks,10))
    with pytest.raises(reader.SourceInspectionError,match='INSPECTION_BUDGET'):reader.inspect_source(tmp_path,runtime())

def test_real_child_timeout_is_terminated_and_never_becomes_a_result(tmp_path,monkeypatch):
    import subprocess,sys
    from agentguard.execution.source_inspection import bounded_inspect_source,SourceInspectionError
    original=subprocess.Popen;children=[]
    def slow(*args,**kwargs):
        child=original([sys.executable,'-I','-c','import time;time.sleep(20)'],**kwargs);children.append(child);return child
    monkeypatch.setattr(subprocess,'Popen',slow)
    with pytest.raises(SourceInspectionError,match='INSPECTION_BUDGET'):bounded_inspect_source(tmp_path,runtime(),budget_seconds=.1)
    assert len(children)==1 and children[0].poll() is not None

def test_source_runner_options_use_least_privilege_without_admin_inventory(tmp_path):
    s,o,p,w,request=prepared(tmp_path)
    s.add_member(o,p,'developer','developer');key=s.issue_key(o,p,'developer',['agent:write'])['token']
    options=s.source_runner_options(key,p)
    assert len(options)==1 and options[0]['id']==w['id'] and 'issuer' not in options[0]
    with pytest.raises(AccessError):s.runners(key,p)
    other=s.create_workspace(o,'other','Other workspace')['token']
    with pytest.raises(AccessError):s.source_runner_options(other,p)

def test_native_read_permission_denial_is_not_bypassed(tmp_path):
    import os,subprocess,sys
    from agentguard.execution.source_inspection import inspect_source
    target=tmp_path/'agent.py';target.write_text('private',encoding='utf-8')
    if os.name=='nt':
        script=r"""$ErrorActionPreference='Stop';$p=$env:AG_SOURCE_PERMISSION_FIXTURE;$sid=[System.Security.Principal.WindowsIdentity]::GetCurrent().User;$acl=Get-Acl -LiteralPath $p;$acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($sid,'ReadData','Deny'));Set-Acl -LiteralPath $p -AclObject $acl"""
        environment={k:v for k,v in os.environ.items() if k.casefold()!='psmodulepath'};environment['AG_SOURCE_PERMISSION_FIXTURE']=str(target)
        outcome=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],env=environment,capture_output=True,timeout=30)
        assert outcome.returncode==0
        try:
            with pytest.raises(OSError):inspect_source(tmp_path,runtime())
        finally:
            restore=r"""$ErrorActionPreference='Stop';$p=$env:AG_SOURCE_PERMISSION_FIXTURE;$acl=Get-Acl -LiteralPath $p;foreach($r in @($acl.Access)){if($r.AccessControlType -eq 'Deny'){$acl.RemoveAccessRuleSpecific($r)}};Set-Acl -LiteralPath $p -AclObject $acl"""
            restored=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',restore],env=environment,capture_output=True,timeout=30)
            assert restored.returncode==0
    elif os.geteuid()==0:
        import agentguard
        from pathlib import Path
        package_root=str(Path(agentguard.__file__).resolve().parent.parent)
        code="import os,sys;sys.path.insert(0,"+repr(package_root)+");from agentguard.execution.source_inspection import inspect_source;os.setgid(65534);os.setuid(65534)\ntry:inspect_source(sys.argv[1],"+repr(runtime())+")\nexcept PermissionError:sys.exit(0)\nsys.exit(3)"
        tmp_path.chmod(0o700);target.chmod(0o600)
        child=subprocess.run([sys.executable,'-I','-c',code,str(tmp_path)],capture_output=True)
        assert child.returncode==0
    else:
        target.chmod(0)
        try:
            with pytest.raises(PermissionError):inspect_source(tmp_path,runtime())
        finally:target.chmod(0o600)

def test_same_runner_restart_does_not_reuse_an_inflight_session(tmp_path):
    s,o,p,w,request=prepared(tmp_path);row=s.request_source_inspection(o,p,**request)
    old=s.claim_source_inspection(w['runner_token'],session='b'*32,workspace_id='a'*64)
    s.source_capabilities(w['runner_token'],workspace_id='a'*64,session='e'*32)
    with pytest.raises(AccessError):s.finish_source_inspection(w['runner_token'],inspection_id=row['id'],lease=old['lease'],error_code='INSPECTION_FAILED')
    assert s.source_inspection(o,p,row['id'])['state']=='invalidated'
    next_request={**request,'request_key':'f'*32}
    assert s.request_source_inspection(o,p,**next_request)['state']=='queued'

def test_malformed_manifest_cannot_be_registered(tmp_path):
    from agentguard.management.source_inspection import SourceManifest
    with pytest.raises(ValueError):SourceManifest.model_validate(dict(schema_version=True,file_count=1,total_bytes=1,files=[]))
    with pytest.raises(ValueError):SourceManifest.model_validate(dict(schema_version=1,file_count=1,total_bytes=2,files=[dict(path_digest='a'*64,content_digest='b'*64,bytes=1)]))

def test_versioned_profile_is_optional_for_legacy_but_requires_pinned_execution_context():
    from pydantic import BaseModel,ConfigDict
    from agentguard.generation.models import RuntimeTemplate
    from agentguard.integrations.plan import IntegrationPlan,run_integration_plan
    value=RuntimeTemplate.model_validate(runtime()).model_dump(mode='json')
    assert 'source_inspection_version' not in value
    class LegacyRuntime(BaseModel):
        model_config=ConfigDict(extra='forbid')
        agent:dict;environment:dict;tools:list;policy:dict;required_capabilities:list
    LegacyRuntime.model_validate(value)
    value['source_inspection_version']=1
    with pytest.raises(ValueError):LegacyRuntime.model_validate(value)
    plan=IntegrationPlan.model_validate(dict(schema_version=1,scenario=dict(name='Pinned',task='No invocation',initial_state={'value':1},expected_state=[dict(path='value',value=1)]),**value))
    with pytest.raises(ValueError,match='SOURCE_REGISTRATION_CONTEXT_REQUIRED'):run_integration_plan(plan,base_dir='.')

def test_cancel_after_completion_before_publication_prevents_registration(tmp_path):
    s,o,p,w,request=prepared(tmp_path);row,claim,result,view=complete(s,o,p,w,request,tmp_path)
    assert view['state']=='completed'
    assert s.cancel_source_inspection(o,p,row['id'])['state']=='cancelled'
    with pytest.raises(AccessError):s.connect(o,p,'Cancelled',runtime(),source_inspection=row['id'],source_draft=request['source_draft'])

def test_workspace_identity_uses_native_canonical_path_and_inode(tmp_path):
    import os
    from agentguard.execution.source_inspection import workspace_identity
    original=workspace_identity(tmp_path)
    alias=str(tmp_path).swapcase() if os.name=='nt' else tmp_path/'.'
    assert workspace_identity(alias)==original
    other=tmp_path/'other';other.mkdir()
    assert workspace_identity(other)!=original

def test_build_rejects_replaced_workspace_even_with_identical_source_bytes(tmp_path):
    from agentguard.execution.source_inspection import workspace_identity
    root=tmp_path/'selected';root.mkdir();(root/'agent.py').write_text('approved',encoding='utf-8')
    expected=AgentLaunchSpec(reference='agent:Agent',source_dir=root).sources()[1]
    spec=AgentLaunchSpec(reference='agent:Agent',source_dir=root,source_workspace=root,expected_workspace_id=workspace_identity(root),expected_digest=expected)
    root.rename(tmp_path/'old-root');root.mkdir();(root/'agent.py').write_text('approved',encoding='utf-8')
    with pytest.raises(ValueError,match='SOURCE_WORKSPACE_CHANGED'):spec.sources()

def test_build_rejects_post_inspection_junction_or_symlink_scope_switch(tmp_path):
    import os,subprocess
    from agentguard.execution.source_inspection import workspace_identity
    root=tmp_path/'selected';root.mkdir();scope=root/'package';scope.mkdir();(scope/'agent.py').write_text('approved',encoding='utf-8')
    expected=AgentLaunchSpec(reference='agent:Agent',source_dir=scope).sources()[1]
    spec=AgentLaunchSpec(reference='agent:Agent',source_dir=scope,source_workspace=root,source_relative='package',expected_workspace_id=workspace_identity(root),expected_digest=expected)
    outside=tmp_path/'outside';outside.mkdir();(outside/'agent.py').write_text('approved',encoding='utf-8')
    scope.rename(root/'old-package')
    if os.name=='nt':assert subprocess.run(['cmd','/c','mklink','/J',str(scope),str(outside)],capture_output=True).returncode==0
    else:scope.symlink_to(outside,target_is_directory=True)
    with pytest.raises((ValueError,OSError)):spec.sources()
