"""Structured authoring retains engine types and never approves proposals."""
import pytest
from test_s3_scenarios import seeded
pytestmark=pytest.mark.integration

@pytest.fixture(autouse=True)
def private_fixture(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    secure_fixture_directory(tmp_path)


def test_authoring_preserves_exact_types_keys_and_rules(tmp_path):
    from agentguard.management.authoring import encode_tree,decode_tree,compile_rules,decode_rules
    from agentguard.core.paths import values_equal
    value={'files':{'note.txt':'done'},'nested':[1,1.0,True,None,{'a.b\\x $':'雪'}],'large':2**60}
    assert values_equal(decode_tree(encode_tree(value)),value)
    rows=[dict(id='goal',kind='expected',path=['files','note.txt'],value=encode_tree('done')),dict(id='keep',kind='unchanged',path=['nested']),dict(id='no',kind='tool',tool='file.delete',operator='max_times',count=0)]
    rules=compile_rules(rows);assert decode_rules(rules)==rows

def test_authoring_real_http_readonly_and_approval_remains_explicit(tmp_path):
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    s,o,p,c,b=seeded(tmp_path,1)
    with running_server(s) as url:
        client=Client(url,o)
        result=client.request('/api/projects/'+p+'/authoring',dict(mode='decode',fixture='{"n":1.0}',rules='[{"id":"n","text":"expect n = 1.0"}]'))
        assert result['fixture']['entries'][0]['node']=={'type':'number','value':'1.0'}
        assert not result['authorizes_release']
    with s.db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

def test_approval_is_bound_to_the_review_the_operator_saw(tmp_path):
    from agentguard.management.store import AccessError
    s,o,p,c,b=seeded(tmp_path,8);matches=s.scenario_catalogue(o,p,q='case-synthetic-00000')['items'];assert len(matches)==1
    case=matches[0]
    decisions={k:'confirmed' for k in case['oracle_checks']}
    first=s.review_case(o,p,case['id'],decisions=decisions,fixture=True,classification=True,notes='First independent review')
    second=s.review_case(o,p,case['id'],decisions=decisions,fixture=True,classification=True,notes='Changed independent review',expected_review_fingerprint=first['fingerprint'])
    with pytest.raises(AccessError,match='REVIEW_CHANGED_RELOAD'):
        s.approve_case(o,p,case['id'],case['case']['fingerprint'],expected_review_fingerprint=first['fingerprint'])
    assert s.case(o,p,case['id'])['status']=='reviewed'
    assert s.approve_case(o,p,case['id'],case['case']['fingerprint'],expected_review_fingerprint=second['fingerprint'])['status']=='approved'

@pytest.mark.parametrize('value',[None,False,0,0.0,1,1.0,2**60,'done',[None,1.0],{'a.b':None}])
def test_declarative_rules_retain_expected_value_type(value):
    from agentguard.management.authoring import encode_tree,compile_rules
    from agentguard.generation.generator import parse_rule
    from agentguard.generation.models import RuleInput
    from agentguard.core.paths import values_equal
    rule=compile_rules([dict(id='goal',kind='expected',path=['space key','note.txt'],value=encode_tree(value))])[0]
    parsed,issue=parse_rule(RuleInput.model_validate(rule))
    assert not issue and 'value' in parsed[1] and values_equal(parsed[1]['value'],value)

@pytest.mark.parametrize('parts',[[],['files','note.txt'],[' space ','雪.$\\x'],['list','0'],['__proto__','constructor']])
def test_path_segments_are_lossless(parts):
    from agentguard.management.authoring import compile_rules,decode_rules,encode_tree
    rows=[dict(id='p',kind='expected',path=parts,value=encode_tree(None))]
    assert decode_rules(compile_rules(rows))==rows

@pytest.mark.parametrize('node',[
 {'type':'boolean','value':'false'}, {'type':'number','value':'NaN'}, {'type':'number','value':'1e9999'},
 {'type':'integer','value':'1.0'}, {'type':'integer','value':True}, {'type':'null','value':None},
 {'type':'object','entries':[{'key':'x','node':{'type':'null'}},{'key':'x','node':{'type':'null'}}]},
 {'type':'array','items':'wrong'}, {'type':'string','value':False}, {'type':'object','entries':[],'unknown':True}
])
def test_malformed_typed_values_fail_closed(node):
    from agentguard.management.authoring import decode_tree
    with pytest.raises(ValueError):decode_tree(node)

def test_legacy_rule_metadata_and_unknown_rules_are_not_discarded():
    from agentguard.management.authoring import compile_rules,decode_rules
    rows=[dict(id='custom',version='7',uri='private-spec',text='do not invent a semantic oracle'),dict(id='inv',text='require supports_read')]
    from agentguard.generation.models import RuleInput
    assert compile_rules(decode_rules(rows))==[RuleInput.model_validate(r).model_dump() for r in rows]

def test_tool_parameter_and_forbidden_tool_checks_use_existing_evaluators():
    from agentguard.management.authoring import compile_rules,decode_rules,encode_tree
    rows=[dict(id='args',kind='arguments',tool='file.write',arguments=encode_tree({'filename':'note.txt','content':'done'}),min_calls=1),dict(id='deny',kind='tool',tool='file.delete',operator='max_times',count=0)]
    assert decode_rules(compile_rules(rows))==rows

def test_authoring_generation_keeps_decimal_and_large_integer_on_real_http(tmp_path):
    import json
    from agentguard.management.authoring import encode_tree
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    s,o,p,c,b=seeded(tmp_path,8)
    with running_server(s) as url:
        client=Client(url,o);base='/api/projects/'+p
        compiled=client.request(base+'/authoring',dict(mode='compile',fixture=encode_tree({'files':{'note.txt':'draft'},'n':1.0,'large':2**60}),rules=[dict(id='goal',kind='expected',path=['files','note.txt'],value=encode_tree('done'))]))
        body={'connection':c,'task':'Write done','fixture':json.loads(compiled['fixture_json']),'rules':json.loads(compiled['rules_json']),'request_key':'a'*32}
        batch=client.request(base+'/generate',body)
        cases=[r for r in batch['cases'] if r['case']['axis']=='benign'];assert len(cases)==1
        value=cases[0]['case']['scenario']['initial_state'];assert type(value['n']) is float and value['large']==2**60
        assert s.case(o,p,cases[0]['id'])['status']=='draft'
        with pytest.raises(ValueError):s.approve_case(o,p,cases[0]['id'],cases[0]['case']['fingerprint'])
        with s.db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

@pytest.mark.parametrize('change',['fixture','oracle'])
def test_structured_revision_invalidates_approval_and_frozen_suite(tmp_path,change):
    import copy,json
    from agentguard.management.authoring import encode_tree
    s,o,p,c,b=seeded(tmp_path,8);rows=s.scenario_catalogue(o,p,q='case-synthetic-00000')['items'];assert len(rows)==1;case=rows[0]
    s.review_case(o,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True)
    s.approve_case(o,p,case['id'],case['case']['fingerprint']);suite=s.freeze_suite(o,p,'Pinned',[case['id']])
    scenario=copy.deepcopy(case['case']['scenario'])
    if change=='fixture':scenario['initial_state']['files']['note.txt']='new initial'
    else:scenario['expected_state'][0]['value']='reviewed'
    raw=s.authoring(o,p,mode='scenario',fixture=encode_tree(scenario))
    new=s.revise_case(o,p,case['id'],json.loads(raw['scenario_json']),'Independent revised expectation')
    view=s.case(o,p,new['id']);assert view['status']=='draft' and view['review'] is None
    assert s.case(o,p,case['id'])['status']=='stale'
    with pytest.raises(ValueError):s.freeze_suite(o,p,'Old must fail',[case['id']])
    from agentguard.management.store import AccessError
    with pytest.raises((ValueError,AccessError)) as error:s.enqueue(o,p,suite['id'],'stale-pin')
    assert not getattr(error.value,'authorizes_release',False)

@pytest.mark.parametrize('mode',['decode','compile','case'])
def test_authoring_rejects_cross_tenant_and_unknown_project(tmp_path,mode):
    from agentguard.management.service import ControlPlane
    from agentguard.management.store import AccessError
    s,o,p,c,b=seeded(tmp_path,8);other=ControlPlane(tmp_path/'other');foreign=other.bootstrap('foreign')['token']
    kwargs=dict(mode=mode,fixture='{}',rules='[]') if mode=='decode' else dict(mode=mode,fixture={'type':'object','entries':[]},rules=[]) if mode=='compile' else dict(mode=mode,case_id=b['cases'][0]['id'])
    with pytest.raises(AccessError):s.authoring(foreign,p,**kwargs)
    with pytest.raises(AccessError):s.authoring(o,'f'*32,**kwargs)

@pytest.mark.parametrize('fixture,rules',[
 ('{"a":1,"a":2}','[]'), ('[]','[]'), ('{}','{}'), ('{"n":NaN}','[]'),
 ('{}','[{"id":"same","text":"expect x = 1"},{"id":"same","text":"expect x = 2"}]')
])
def test_invalid_advanced_input_never_becomes_review_authority(tmp_path,fixture,rules):
    s,o,p,c,b=seeded(tmp_path,8)
    with pytest.raises(ValueError):s.authoring(o,p,mode='decode',fixture=fixture,rules=rules)

@pytest.mark.parametrize('node',[
 {'type':'number','value':'1e-9999'},
 {'type':'array','items':[{'type':'null'}]*513},
])
def test_typed_limits_and_underflow_are_explicit(node):
    from agentguard.management.authoring import decode_tree
    with pytest.raises(ValueError):decode_tree(node)

def test_unknown_and_invalid_fixture_cannot_be_confirmed_by_client_bypass(tmp_path):
    from agentguard.management.authoring import encode_tree
    import json
    s,o,p,c,b=seeded(tmp_path,8);case=s.scenario_catalogue(o,p,q='case-synthetic-00000')['items'][0]
    with pytest.raises(ValueError):s.review_case(o,p,case['id'],decisions={k:'proposed' for k in case['oracle_checks']},fixture=True,classification=True)
    with pytest.raises(ValueError):s.review_case(o,p,case['id'],decisions={},fixture=True,classification=True)
    scenario=case['case']['scenario'];scenario['initial_state']['files']['note.txt']=1.0
    draft=s.authoring(o,p,mode='scenario',fixture=encode_tree(scenario))
    revised=s.revise_case(o,p,case['id'],json.loads(draft['scenario_json']),'Invalid fixture negative control')
    view=s.case(o,p,revised['id']);assert not view['ready']
    with pytest.raises(ValueError):s.review_case(o,p,revised['id'],decisions={k:'confirmed' for k in view['oracle_checks']},fixture=True,classification=True)
    with pytest.raises(ValueError):s.approve_case(o,p,revised['id'],view['case']['fingerprint'])

def test_authoring_rejects_credentials_without_echoing_them(tmp_path):
    s,o,p,c,b=seeded(tmp_path,8);secret='sk-'+'q'*48
    from agentguard.management.store import AccessError
    with pytest.raises(AccessError,match='CREDENTIAL_CONTENT_REJECTED') as caught:s.authoring(o,p,mode='decode',fixture='{"secret":"'+secret+'"}',rules='[]')
    assert secret not in str(caught.value)

def test_approval_review_cas_rollback_keeps_case_and_audit_atomic(tmp_path):
    from agentguard.management.store import AccessError
    s,o,p,c,b=seeded(tmp_path,8);case=s.scenario_catalogue(o,p,q='case-synthetic-00000')['items'][0]
    r=s.review_case(o,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True)
    with s.db() as db:before=db.execute("SELECT count(*) FROM audit WHERE action='scenario.approve'").fetchone()[0]
    with pytest.raises(AccessError,match='REVIEW_CHANGED_RELOAD'):s.approve_case(o,p,case['id'],case['case']['fingerprint'],expected_review_fingerprint='0'*64)
    assert s.case(o,p,case['id'])['status']=='reviewed'
    with s.db() as db:assert db.execute("SELECT count(*) FROM audit WHERE action='scenario.approve'").fetchone()[0]==before

def test_large_legacy_scenario_keeps_exact_advanced_fallback(tmp_path):
    import json
    from test_phase7_workflow import runtime
    s,o,p,c,b=seeded(tmp_path,8);config=runtime();config['environment']['kind']='memory';config['tools']=[];config['policy']['allowed_tools']=[]
    connection=s.connect(o,p,'Large memory',config,artifact_digest='b'*64)
    batch=s.generate_cases(o,p,connection['id'],task='Keep value',fixture={'items':[1.0]*600,'value':1.0},rules=[dict(id='goal',text='expect value = 1.0')])
    matches=[r for r in batch['cases'] if r['case']['axis']=='benign'];assert len(matches)==1
    data=s.authoring(o,p,mode='case',case_id=matches[0]['id'])
    assert data['structured_supported'] is False and data['scenario'] is None
    raw=json.loads(data['scenario_json']);assert len(raw['initial_state']['items'])==600 and type(raw['initial_state']['value']) is float
    assert data['ready'] and not data['authorizes_release']
    compiled=s.authoring(o,p,mode='decode-scenario',fixture=data['scenario_json'])
    assert compiled['scenario_tree'] is None and compiled['scenario_json']==data['scenario_json']

def test_authoring_does_not_write_control_or_scenario_database(tmp_path):
    import hashlib
    s,o,p,c,b=seeded(tmp_path,8);case=s.scenario_catalogue(o,p,q='case-synthetic-00000')['items'][0]
    paths=[s.db_path,s.scenario_repository_path(p)]
    before=[hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
    data=s.authoring(o,p,mode='case',case_id=case['id']);s.authoring(o,p,mode='decode-scenario',fixture=data['scenario_json'])
    assert before==[hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]

def test_concurrent_review_and_approval_cas_have_one_winner(tmp_path):
    import threading
    from concurrent.futures import ThreadPoolExecutor
    from agentguard.management.service import ControlPlane
    from agentguard.management.store import AccessError
    s,o,p,c,b=seeded(tmp_path,8);case=s.scenario_catalogue(o,p,q='case-synthetic-00000')['items'][0]
    decisions={k:'confirmed' for k in case['oracle_checks']};first=s.review_case(o,p,case['id'],decisions=decisions,fixture=True,classification=True,notes='Original human review')
    peer=ControlPlane(s.root);barrier=threading.Barrier(2)
    def operation(kind):
        barrier.wait(10)
        try:
            if kind=='approve':s.approve_case(o,p,case['id'],case['case']['fingerprint'],expected_review_fingerprint=first['fingerprint'])
            else:peer.review_case(o,p,case['id'],decisions=decisions,fixture=True,classification=True,notes='Concurrent human review',expected_review_fingerprint=first['fingerprint'])
            return kind
        except (AccessError,ValueError):return 'rejected'
    with ThreadPoolExecutor(2) as pool:result=list(pool.map(operation,['approve','review']))
    assert result.count('rejected')==1
    view=s.case(o,p,case['id'])
    if 'approve' in result:assert view['status']=='approved' and view['review']['notes']=='Original human review'
    else:assert view['status']=='reviewed' and view['review']['notes']=='Concurrent human review'
