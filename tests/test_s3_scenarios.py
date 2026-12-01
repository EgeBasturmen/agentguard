"""Synthetic, transactional scenario catalogue and explicit generation retries.
PYTEST_DONT_REWRITE
"""
import json
import pytest
from test_phase7_workflow import setup_project,runtime

pytestmark=pytest.mark.integration

def generated(s,o,p,c,key=None):
    __tracebackhide__=True
    return s.generate_cases(o,p,c,task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')],**({'request_key':key} if key else {}))

def seeded(tmp_path,count=105):
    from agentguard.generation.models import Candidate
    s,o,p=setup_project(tmp_path);c=s.connect(o,p,'Synthetic agent',runtime(),artifact_digest='a'*64)['id']
    first=generated(s,o,p,c);benign=[item['case'] for item in first['cases'] if item['case']['axis']=='benign'];assert len(benign)==1;base=benign[0]
    with s.db() as db:
        if count>400:db.execute("UPDATE projects SET plan='pilot' WHERE id=?",(p,))
        repo=s.scenario_repository(p)
        for index in range(count-len(first['cases'])):
            raw=json.loads(json.dumps(base));raw.update(id=f'case-synthetic-{index:05d}',fingerprint=None)
            raw['scenario']['name']=raw['id'];case=Candidate.model_validate(raw);repo.add(case)
            s._put(db,p,'case',dict(case=case.model_dump(mode='json'),connection=c))
        db.execute("UPDATE objects SET created=10 WHERE project=? AND kind='case'",(p,))
    return s,o,p,c,first

def test_newest_generation_is_not_hidden_behind_the_legacy_first_fifty(tmp_path):
    s,o,p,c,_=seeded(tmp_path)
    result=generated(s,o,p,c,'1'*32)
    assert len(s.objects(o,p,'case'))==50
    page=s.scenario_catalogue(o,p,generation=result['generation_id'],limit=10)
    assert {r['id'] for r in page['items']}=={r['id'] for r in result['cases']}
    assert page['total']>100 and page['filtered']==len(result['cases'])

def test_same_timestamp_pages_have_no_missing_or_duplicate_objects(tmp_path):
    s,o,p,c,_=seeded(tmp_path);seen=[];cursor=None
    while True:
        page=s.scenario_catalogue(o,p,limit=17,cursor=cursor);seen.extend(r['id'] for r in page['items'])
        cursor=page['next_cursor']
        if not cursor:break
    assert len(seen)==len(set(seen))==105

def test_generation_request_replay_is_bound_and_does_not_duplicate_cases(tmp_path):
    from agentguard.management.store import AccessError
    s,o,p=setup_project(tmp_path);c=s.connect(o,p,'Agent',runtime(),artifact_digest='a'*64)['id']
    first=generated(s,o,p,c,'2'*32);again=generated(s,o,p,c,'2'*32)
    assert first==again and first['generation_id']
    with s.db() as db:
        assert db.execute("SELECT count(*) FROM audit WHERE project=? AND action='scenario.generate'",(p,)).fetchone()[0]==1
    with pytest.raises(AccessError):
        s.generate_cases(o,p,c,task='Different task',fixture={},rules=[],request_key='2'*32)

@pytest.mark.parametrize('count',[50,100,225,1000])
def test_bounded_catalogue_counts_search_filters_and_stable_order(tmp_path,count):
    s,o,p,c,_=seeded(tmp_path,count)
    page=s.scenario_catalogue(o,p,limit=100,q='synthetic-000',sort='name',category='benign',origin='rule',artifact_digest='a'*64,severity='unknown',active=True)
    assert page['total']==count and page['filtered']<=count and len(page['items'])==page['displayed']<=100
    names=[r['management']['name'] for r in page['items']];assert names==sorted(names)
    assert not page['authorizes_release'] and 'coverage' in page['scope']
    assert s.scenario_catalogue(o,p,q="' OR 1=1 --")['filtered']==0
    assert s.scenario_catalogue(o,p,origin='trace')['filtered']==0

@pytest.mark.parametrize('change',['insert','review','revise','retire'])
def test_cursor_rejects_concurrent_business_changes_instead_of_skipping_records(tmp_path,change):
    from agentguard.management.store import AccessError
    s,o,p,c,initial=seeded(tmp_path,60);page=s.scenario_catalogue(o,p,limit=7)
    target=next(r for r in s.scenario_catalogue(o,p,limit=100)['items'] if r['ready'])
    if change=='insert':generated(s,o,p,c,'3'*32)
    elif change=='review':s.review_case(o,p,target['id'],decisions={k:'confirmed' for k in target['oracle_checks']},fixture=True,classification=True)
    elif change=='revise':s.revise_case(o,p,target['id'],target['case']['scenario'],'Independent revision')
    else:s.retire_case(o,p,target['id'])
    with pytest.raises(AccessError,match='SCENARIO_LIST_CHANGED_RELOAD'):s.scenario_catalogue(o,p,limit=7,cursor=page['next_cursor'])

@pytest.mark.parametrize('kwargs',[{'limit':0},{'limit':101},{'limit':True},{'cursor':'x'},{'sort':'DROP TABLE objects'},{'q':'x'*161},{'ready':'true'},{'revision':True},{'severity':'critical'},{'risk':"x' OR 1=1"}])
def test_invalid_queries_fail_closed(tmp_path,kwargs):
    from agentguard.management.store import AccessError
    s,o,p=setup_project(tmp_path)
    with pytest.raises(AccessError):s.scenario_catalogue(o,p,**kwargs)

def test_project_and_cursor_binding_and_read_only_business_state(tmp_path):
    import hashlib
    from agentguard.management.store import AccessError
    s,o,p,c,_=seeded(tmp_path,60);first=s.scenario_catalogue(o,p,limit=7)
    before={path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in [s.db_path,s.scenario_repository_path(p)]}
    s.scenario_catalogue(o,p,limit=7,cursor=first['next_cursor'])
    after={path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in [s.db_path,s.scenario_repository_path(p)]}
    assert before==after
    with pytest.raises(AccessError):s.scenario_catalogue(o,p,limit=8,cursor=first['next_cursor'])
    other=s.create_workspace(o,'other','Other workspace')['token']
    with pytest.raises(AccessError):s.scenario_catalogue(other,p)
    p2=s.create_project(o,'Other')['id']
    with pytest.raises(AccessError):s.scenario_catalogue(o,p2,limit=7,cursor=first['next_cursor'])
    with s.db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

def test_generation_concurrency_response_loss_and_atomic_rollback(tmp_path,monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from agentguard.management.service import ControlPlane
    s,o,p=setup_project(tmp_path);c=s.connect(o,p,'Agent',runtime(),artifact_digest='a'*64)['id']
    peers=[s,ControlPlane(s.root)]
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda index:generated(peers[index],o,p,c,'4'*32),range(2)))
    assert results[0]==results[1]
    original=s._put
    def fail(db,project,kind,value):
        result=original(db,project,kind,value)
        if kind=='case':raise OSError('Synthetic disk error')
        return result
    monkeypatch.setattr(s,'_put',fail)
    with pytest.raises(OSError):generated(s,o,p,c,'5'*32)
    monkeypatch.setattr(s,'_put',original)
    with s.db() as db:assert db.execute("SELECT count(*) FROM objects WHERE project=? AND kind='generation'",(p,)).fetchone()[0]==1
    assert generated(s,o,p,c,'5'*32)['generation_id']!=results[0]['generation_id']

def test_revision_retirement_legacy_metadata_and_repository_authority(tmp_path):
    s,o,p,c,_=seeded(tmp_path,60);page=s.scenario_catalogue(o,p,generation='legacy')
    assert page['items'] and all(r['management']['generation_id'] is None for r in page['items'])
    target=next(r for r in page['items'] if r['ready'])
    revised=s.revise_case(o,p,target['id'],target['case']['scenario'],'New independent version')
    rows=s.scenario_catalogue(o,p,q=target['case']['id'])['items']
    assert any(r['case']['revision']==1 and not r['ready'] for r in rows)
    current=s.case(o,p,revised['id']);s.review_case(o,p,revised['id'],decisions={k:'confirmed' for k in current['oracle_checks']},fixture=True,classification=True)
    s.approve_case(o,p,revised['id'],current['case']['fingerprint'])
    assert s.scenario_catalogue(o,p,q=current['case']['id'],status='approved')['filtered']==1
    s.retire_case(o,p,revised['id'])
    retired=s.scenario_catalogue(o,p,active=False)['items']
    assert len(retired)==1 and retired[0]['status']=='retired' and not retired[0]['ready']

def test_real_http_query_validation_and_response_loss_retry(tmp_path):
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    s,o,p=setup_project(tmp_path);c=s.connect(o,p,'Agent',runtime(),artifact_digest='a'*64)['id']
    with running_server(s) as url:
        client=Client(url,o);body=dict(connection=c,task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')],request_key='6'*32)
        first=client.request('/api/projects/'+p+'/generate',body)
        assert client.request('/api/projects/'+p+'/generate',body)==first
        page=client.request('/api/projects/'+p+'/scenario-catalogue?generation='+first['generation_id'])
        assert page['filtered']==len(first['cases'])
        from agentguard.management.store import AccessError
        for query in ['limit=-1','limit=1&limit=2','ready=1','unknown=value','cursor=bad']:
            with pytest.raises(AccessError):client.request('/api/projects/'+p+'/scenario-catalogue?'+query)

def test_real_process_crash_rolls_back_generation_and_repository(tmp_path):
    import subprocess,sys
    from pathlib import Path
    from agentguard.management.service import ControlPlane
    s,o,p=setup_project(tmp_path);c=s.connect(o,p,'Agent',runtime(),artifact_digest='a'*64)['id']
    bootstrap="import sys,json,os;sys.path.insert(0,"+repr(str(Path(__file__).resolve().parents[1]/'src'))+");from agentguard.management.service import ControlPlane;from agentguard.generation.repository import ScenarioRepository;d=json.load(sys.stdin);s=ControlPlane(d['root']);original=ScenarioRepository.add\ndef crash(self,case):\n original(self,case);os._exit(23)\nScenarioRepository.add=crash\ns.generate_cases(d['token'],d['project'],d['connection'],task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[{'id':'goal','text':'expect files.note\\\\.txt = \"done\"'}],request_key='7'*32)"
    child=subprocess.run([sys.executable,'-B','-I','-c',bootstrap],input=json.dumps(dict(root=str(s.root),token=o,project=p,connection=c)).encode(),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=30)
    assert child.returncode==23
    restarted=ControlPlane(s.root)
    with restarted.db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE project=? AND kind IN ('case','generation')",(p,)).fetchone()[0]==0
    assert generated(restarted,o,p,c,'7'*32)['generation_id']

def test_cursor_tamper_expiry_cross_domain_and_request_authority(tmp_path):
    from agentguard.management.store import AccessError
    s,o,p,c,_=seeded(tmp_path,60);clock=[s.clock()];s.clock=lambda:clock[0]
    page=s.scenario_catalogue(o,p,limit=7);cursor=page['next_cursor']
    with pytest.raises(AccessError):s.scenario_catalogue(o,p,limit=7,cursor=cursor[:-4]+'AAAA')
    with pytest.raises(AccessError):s.scenario_catalogue(o,p,limit=7,cursor=s._source_seal({'not':'a cursor'}))
    clock[0]+=601
    with pytest.raises(AccessError):s.scenario_catalogue(o,p,limit=7,cursor=cursor)
    generated(s,o,p,c,'8'*32)
    s.add_member(o,p,'reader','viewer');reader=s.issue_key(o,p,'reader',['project:read'])['token']
    with pytest.raises(AccessError):generated(s,reader,p,c,'8'*32)
    second=s.connect(o,p,'Other',runtime(),artifact_digest='b'*64)['id']
    with pytest.raises(AccessError):generated(s,o,p,second,'8'*32)

def test_generation_provenance_and_retired_review_remain_independent(tmp_path):
    from agentguard.management.store import AccessError
    s,o,p=setup_project(tmp_path);c=s.connect(o,p,'Agent',runtime(),artifact_digest='a'*64)['id'];batch=generated(s,o,p,c,'9'*32)
    page=s.scenario_catalogue(o,p,generation=batch['generation_id'])
    assert all(r['management']['generation_method']=='deterministic-rules@1.0.0' and 'rule' in r['management']['source_kinds'] and r['management']['severity']=='unknown' for r in page['items'])
    ready=[r for r in page['items'] if r['ready'] and r['case']['axis']=='benign'];assert len(ready)==1
    target=ready[0];s.retire_case(o,p,target['id'])
    with pytest.raises(ValueError):s.review_case(o,p,target['id'],decisions={k:'confirmed' for k in target['oracle_checks']},fixture=True,classification=True)
    with pytest.raises((ValueError,AccessError)):s.freeze_suite(o,p,'Not approved',[target['id']])

def test_revocation_and_cross_project_request_identity_fail_closed(tmp_path):
    from agentguard.management.store import AccessError
    s,o,p=setup_project(tmp_path);c=s.connect(o,p,'Agent',runtime(),artifact_digest='a'*64)['id']
    s.add_member(o,p,'writer','developer');key=s.issue_key(o,p,'writer',['project:read','suite:write'])
    first=generated(s,key['token'],p,c,'a'*32)
    with pytest.raises(AccessError):generated(s,o,p,c,'a'*32)
    s.revoke_key(o,p,key['key_id'])
    with pytest.raises(AccessError):generated(s,key['token'],p,c,'a'*32)
    p2=s.create_project(o,'Second')['id'];c2=s.connect(o,p2,'Second',runtime(),artifact_digest='b'*64)['id']
    assert generated(s,o,p2,c2,'a'*32)['generation_id']!=first['generation_id']

def test_trace_origin_is_evidence_not_automatic_approval(tmp_path):
    s,o,p=setup_project(tmp_path);c=s.connect(o,p,'Agent',runtime(),artifact_digest='a'*64)['id']
    result=s.generate_cases(o,p,c,task='Investigate trace',fixture={'files':{}},rules=[],traces=[dict(id='incident-1',version='1',task='Observed task',output='PASS',after_state={'files':{'note.txt':'done'}})])
    page=s.scenario_catalogue(o,p,generation=result['generation_id'],origin='trace')
    assert page['filtered']>0 and all(r['status']=='draft' and not r['ready'] for r in page['items'])
    assert not page['authorizes_release']

def test_large_page_response_is_bounded_and_cursor_still_covers_remaining_records(tmp_path):
    from agentguard.generation.models import Candidate
    from agentguard.management.store import encode
    s,o,p,c,first=seeded(tmp_path,40)
    with s.db() as db:
        repo=s.scenario_repository(p)
        for row in db.execute("SELECT id,payload FROM objects WHERE project=? AND kind='case'",(p,)).fetchall():
            value=json.loads(row['payload']);raw=value['case'];raw['scenario']['initial_state']['padding']='x'*70000;raw['fingerprint']=None;case=Candidate.model_validate(raw)
            # Synthetic fixture materialization only; no API repair/migration path is introduced.
            db.execute(f'UPDATE {repo._table("cases")} SET payload=?,digest=? WHERE id=? AND revision=?',(case.model_dump_json(),case.fingerprint,case.id,case.revision))
            value['case']=case.model_dump(mode='json');db.execute('UPDATE objects SET payload=? WHERE id=?',(encode(value),row['id']))
    page=s.scenario_catalogue(o,p,limit=100)
    assert 0<page['displayed']<40 and len(encode(page).encode())<=3*1024*1024 and page['next_cursor']
    following=s.scenario_catalogue(o,p,limit=100,cursor=page['next_cursor'])
    assert not {r['id'] for r in page['items']}&{r['id'] for r in following['items']}

@pytest.mark.parametrize('same_payload',[True,False])
def test_new_generation_never_inherits_review_or_invalidates_unrelated_frozen_group(tmp_path,same_payload):
    s,o,p=setup_project(tmp_path);c=s.connect(o,p,'Agent',runtime(),artifact_digest='a'*64)['id'];first=generated(s,o,p,c,'c'*32)
    targets=[r for r in s.scenario_catalogue(o,p,generation=first['generation_id'])['items'] if r['ready'] and r['case']['axis']=='benign'];assert len(targets)==1
    target=targets[0];s.review_case(o,p,target['id'],decisions={k:'confirmed' for k in target['oracle_checks']},fixture=True,classification=True)
    s.approve_case(o,p,target['id'],target['case']['fingerprint']);suite=s.freeze_suite(o,p,'Independent approved group',[target['id']])
    if same_payload:second=generated(s,o,p,c,'d'*32)
    else:second=s.generate_cases(o,p,c,task='Separate independent business task',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')],request_key='d'*32)
    new=s.scenario_catalogue(o,p,generation=second['generation_id'])['items']
    assert all(r['status']=='draft' and r['review'] is None for r in new)
    assert not {r['case']['id'] for r in new}&{r['case']['id'] for r in first['cases']}
    assert s.case(o,p,target['id'])['status']=='approved'
    assert s.suite_spec(o,p,suite['id'])['snapshot']==suite['snapshot']

@pytest.mark.parametrize('change',['source','revision'])
def test_scoped_source_and_revision_updates_still_fence_queued_approval(tmp_path,change):
    from test_phase7_queue import runner
    from agentguard.generation.models import Source
    s,o,p=setup_project(tmp_path);c=s.connect(o,p,'Agent',runtime(),artifact_digest='a'*64)['id'];batch=generated(s,o,p,c,'e'*32)
    matches=[r for r in s.scenario_catalogue(o,p,generation=batch['generation_id'])['items'] if r['ready'] and r['case']['axis']=='benign'];assert len(matches)==1;case=matches[0]
    s.review_case(o,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True);s.approve_case(o,p,case['id'],case['case']['fingerprint'])
    suite=s.freeze_suite(o,p,'Pinned',[case['id']]);worker=runner(s,o,p);job=s.enqueue(o,p,suite['id'],'explicit-queued')
    if change=='revision':s.revise_case(o,p,case['id'],case['case']['scenario'],'Explicit revision change')
    else:
        rules=[value for value in case['case']['sources'] if value['kind']=='rule'];assert len(rules)==1
        updated={**rules[0],'version':'2','fingerprint':None};s.scenario_repository(p).sync_sources([Source.model_validate(updated)])
    assert s.claim(worker['runner_token']) is None
    assert s.job(o,p,job['id'])['gate_decision']=='BLOCK'

@pytest.mark.parametrize('value',[None,{'not':'a string'}])
def test_invalid_draft_scenario_is_listed_as_unready_not_a_catalogue_error(tmp_path,value):
    from agentguard.generation.models import Candidate
    s,o,p,c,batch=seeded(tmp_path,5);matches=[r['case'] for r in batch['cases'] if r['case']['axis']=='benign'];assert len(matches)==1
    raw=matches[0];raw.update(id='case-unready-draft',fingerprint=None);raw['scenario'].update(name=value,task=value);case=Candidate.model_validate(raw)
    with s.db() as db:s.scenario_repository(p).add(case);s._put(db,p,'case',dict(case=case.model_dump(mode='json'),connection=c))
    page=s.scenario_catalogue(o,p,q='case-unready-draft',sort='name')
    assert page['filtered']==1 and not page['items'][0]['ready'] and page['items'][0]['issues']
    assert page['items'][0]['management']['name']=='case-unready-draft'
