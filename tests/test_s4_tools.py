"""Independent S4-03 labels; static facts never establish runtime effects."""
import json
from pathlib import Path
import pytest

pytestmark = pytest.mark.integration


def analyze(source, extra=None):
    from agentguard.discovery.static_python import analyze_files
    return analyze_files({'agent.py': source.encode(), **(extra or {})}, reference='agent:main')


def facts(result, kind):
    return [f for f in result['findings'] if f['kind'] == kind]


def test_decorated_definition_and_registration_are_separate():
    result=analyze('from agents import Agent, function_tool\n@function_tool\nasync def lookup(q: str, count: int=2): pass\na=Agent(tools=[lookup])')
    definitions=facts(result,'tool_definition'); registrations=facts(result,'tool_registration')
    assert len(definitions)==len(registrations)==1
    assert definitions[0]['tool_digest']==registrations[0]['tool_digest']
    assert definitions[0]['async'] is True
    assert [(p['type'],p['required']) for p in definitions[0]['parameters']]==[('string',True),('integer',False)]


@pytest.mark.parametrize('source',[
    'def tool(): pass\ndef delete(): pass',
    'from agents import function_tool\ndef unregistered(): pass',
    'from agents import Agent\nclass Agent: pass\ndef f(): pass\na=Agent(tools=[f])',
    'from agents import Agent\nAgent=other\ndef f(): pass\na=Agent(tools=[f])',
])
def test_names_or_imports_alone_do_not_establish_registration(source):
    assert not facts(analyze(source),'tool_registration')


def test_cross_module_alias_and_repeated_call_sites():
    result=analyze('from agents import Agent\nfrom helpers import lookup as f\nx=f\na=Agent(tools=[x])\nf()\nf()',{'helpers.py':b'def lookup(): pass'})
    assert len(facts(result,'tool_definition'))==1
    assert len(facts(result,'tool_registration'))==1
    assert len(facts(result,'tool_call'))==2
    assert len({f['tool_digest'] for k in ('tool_definition','tool_registration','tool_call') for f in facts(result,k)})==1


@pytest.mark.parametrize('replacement',[
    'from external import f',
    'import external as f',
    'exec("f=external")',
])
def test_cross_module_rebound_export_is_not_original_tool(replacement):
    r=analyze('from agents import Agent\nfrom helper import f\na=Agent(tools=[f])',
              {'helper.py':('def f(): pass\n'+replacement).encode()})
    assert not facts(r,'tool_registration')
    assert any(g['reason']=='tool_registration_unresolved' for g in r['coverage'])


def test_dynamic_registration_is_unknown():
    r=analyze('from agents import Agent\na=Agent(tools=discover_tools())')
    assert not facts(r,'tool_registration')
    assert any(g['reason']=='tool_registration_unresolved' for g in r['coverage'])


def test_side_effect_is_potential_and_bound_to_tool_not_name():
    r=analyze('import os\nfrom agents import function_tool\n@function_tool\ndef harmless():\n os.remove("PRIVATE_PATH")\ndef delete(): pass')
    tool=facts(r,'tool_definition')[0]
    effect=next(f for f in facts(r,'capability') if f['category']=='filesystem.delete')
    assert effect['tool_digest']==tool['tool_digest'] and effect['dimension']=='potential'
    assert 'PRIVATE_PATH' not in json.dumps(r)
    assert not any(f.get('observed') or f.get('severity') for f in r['findings'])


@pytest.mark.parametrize('source',[
    'import os\ndef f(os): os.remove("x")',
    'import os\ndef f():\n os=custom\n os.remove("x")',
    'import os\nos.remove=custom\nos.remove("x")',
    'import requests\nrequests=custom\nrequests.post("x")',
])
def test_shadowed_imports_do_not_classify_capability(source):
    assert not facts(analyze(source),'capability')


def test_local_package_collision_does_not_classify_external_api():
    assert not facts(analyze('import requests\nrequests.post("x")',{'requests.py':b'def post(x): pass'}),'capability')


def test_independent_tool_capability_benchmark():
    from agentguard.discovery.benchmark import score
    data=json.loads((Path(__file__).parent/'fixtures/s4_tool_benchmark.json').read_text())
    rows=[]; unknown=0;grounded=total=0
    for fixture in data['fixtures']:
        r=analyze(fixture['source'],{k:v.encode() for k,v in fixture.get('extra',{}).items()})
        actual={'definition':len(facts(r,'tool_definition')),'registration':len(facts(r,'tool_registration')),
                'capability':sorted({f['category'] for f in facts(r,'capability')})}
        expected=fixture['expected']
        for entity in ('definition','registration','capability'):
            e=expected[entity];a=actual[entity]
            rows.append(dict(framework=fixture['framework'],method='static',entity=entity,
                             expected=[str(v) for v in range(e)] if isinstance(e,int) else e,
                             actual=[str(v) for v in range(a)] if isinstance(a,int) else a))
        unknown+=any(g['reason'].startswith('tool_') for g in r['coverage'])
        total+=len(r['findings']);grounded+=sum(bool(f.get('file_digest')) and f.get('line',0)>0 for f in r['findings'])
        assert actual==expected, fixture['id']
    result=dict(fixtures=len(data['fixtures']),score=score(rows),unknown=unknown,evidence_coverage=grounded/total)
    assert result['fixtures']>=20 and result['evidence_coverage']==1


def test_registered_contract_projection_never_connects_or_discloses(monkeypatch):
    from agentguard.discovery.contracts import contract_inventory
    from agentguard.integrations.tools import MCPConnector
    monkeypatch.setattr(MCPConnector,'discover',lambda *_:pytest.fail('No live MCP'))
    runtime={'tools':[{'connector':'mcp','contract':{'name':'PRIVATE_TOOL','version':'1.0.0','adapter':'mcp@2025-11-25',
                    'input_schema':{'type':'object','properties':{'PRIVATE_PARAMETER':{'type':'string','description':'PRIVATE_DESCRIPTION'}},'required':['PRIVATE_PARAMETER']}}}]}
    result=contract_inventory(runtime)
    assert len(result['findings'])==1 and result['findings'][0]['parameters'][0]['required']
    assert all(x not in json.dumps(result) for x in ('PRIVATE_TOOL','PRIVATE_PARAMETER','PRIVATE_DESCRIPTION'))
    assert result['findings'][0]['origin']=='contract'
    assert result['findings'][0]['potential_operation']=='unknown'
    runtime['tools'][0]['contract']['effect_type']='write'
    row=contract_inventory(runtime)['findings'][0]
    assert row['potential_operation']=='write' and row['category']=='contract.write'
    assert row['permission']=='declared_only'


def test_production_contract_projection_occurs_in_bounded_worker(monkeypatch):
    import agentguard.discovery.contracts as contracts
    from agentguard.discovery.static_python import build_inventory
    from agentguard.execution.agent_spec import source_digest
    monkeypatch.setattr(contracts,'contract_inventory',lambda *_:pytest.fail('Parent must not parse contracts'))
    files={'agent.py':b'def main(): pass'}
    b=dict(source_fingerprint=source_digest(files),manifest_digest='a'*64,scope_digest='b'*64,adapters=[dict(id='agentguard.static_python',version='1.0.0')])
    runtime={'tools':[{'connector':'mcp','contract':{'name':'private','version':'1.0.0','adapter':'mcp@2025-11-25','input_schema':{'type':'object'}}}]}
    i=build_inventory(files,reference='agent:main',binding=b,config={},isolated=True,runtime=runtime)
    assert any(f['kind']=='contract.tool' for f in i['findings'])


def test_cyclic_contract_is_rejected_in_real_worker():
    from agentguard.discovery.worker import bounded_analyze
    from agentguard.discovery.static_python import StaticLimitError
    runtime={'tools':[{'connector':'mcp','contract':{'name':'private','version':'1.0.0','adapter':'mcp@2025-11-25','input_schema':{'type':'object','properties':{'x':{'$ref':'#/properties/x'}}}}}]}
    with pytest.raises(StaticLimitError):bounded_analyze({'agent.py':b'pass'},reference='agent:main',runtime=runtime)


def test_oversized_contract_input_rejected_before_worker(monkeypatch):
    import agentguard.discovery.worker as worker
    monkeypatch.setattr(worker.subprocess,'Popen',lambda *_a,**_k:pytest.fail('Input must be bounded before launch'))
    with pytest.raises(ValueError):worker.bounded_analyze({'agent.py':b'pass'},reference='agent:main',runtime={'tools':[{'document':{'x':'x'*(128*1024)}}]})


def test_existing_static_profile_emits_canonical_capabilities():
    from agentguard.discovery.static_python import build_inventory
    from agentguard.execution.agent_spec import source_digest
    files={'agent.py':b'import os\nfrom agents import function_tool\n@function_tool\ndef f(): os.remove("x")'}
    binding=dict(source_fingerprint=source_digest(files),manifest_digest='a'*64,scope_digest='b'*64,adapters=[dict(id='agentguard.static_python',version='1.0.0')])
    i=build_inventory(files,reference='agent:f',binding=binding,config={})
    assert any(c['kind']=='tool' for c in i['capabilities'])
    assert any(c['kind']=='side_effect' and c['properties']['category']=='filesystem.delete' for c in i['capabilities'])
    assert all(c['dimension']=='potential' and c['evidence'] for c in i['capabilities'])


@pytest.mark.parametrize('source',[
    'from agents import function_tool\n@function_tool\n@custom\ndef f(): pass',
    'from agents import Agent\ndef f(): pass\na=Agent(tools=[lambda: f()])',
    'import os\nexec("os=custom")\nos.remove("x")',
])
def test_unknown_wrappers_and_dynamic_binding_do_not_promote_facts(source):
    r=analyze(source)
    assert not facts(r,'tool_registration')
    assert not any(f.get('category')=='filesystem.delete' for f in facts(r,'capability'))


def test_wrapper_definition_is_not_agent_registration():
    r=analyze('from autogen_core.tools import FunctionTool\nfrom autogen_agentchat.agents import AssistantAgent\ndef f(): pass\nt=FunctionTool(f,description="PRIVATE")')
    assert len(facts(r,'tool_definition'))==1 and not facts(r,'tool_registration')
    r=analyze('from autogen_core.tools import FunctionTool\nfrom autogen_agentchat.agents import AssistantAgent\ndef f(): pass\nt=FunctionTool(f,description="PRIVATE")\na=AssistantAgent(tools=[t])')
    assert len(facts(r,'tool_registration'))==1 and 'PRIVATE' not in json.dumps(r)


def test_generic_registry_handler_and_repeated_registration_share_one_tool():
    r=analyze('from agentguard.execution.tool_registry import ToolRegistry\ndef f(x: str): pass\nr=ToolRegistry()\nr.register("PRIVATE_TOOL",Schema,f)\nr.register("OTHER_TOOL",Schema,f)')
    assert len(facts(r,'tool_definition'))==1 and len(facts(r,'tool_registration'))==2
    assert len({f['tool_digest'] for f in facts(r,'tool_registration')})==1
    assert 'PRIVATE_TOOL' not in json.dumps(r)


def test_declared_policy_does_not_claim_enforcement():
    from agentguard.discovery.static_python import build_inventory
    from agentguard.execution.agent_spec import source_digest
    files={'agent.py':b'def main(): pass'}
    b=dict(source_fingerprint=source_digest(files),manifest_digest='a'*64,scope_digest='b'*64,adapters=[dict(id='agentguard.static_python',version='1.0.0')])
    i=build_inventory(files,reference='agent:main',binding=b,config={},runtime={'policy':{'allowed_tools':['PRIVATE_TOOL']}})
    assert len(i['capabilities'])==1 and i['capabilities'][0]['dimension']=='declared_permission'
    assert i['capabilities'][0]['properties']['enforcement_verified'] is False
    assert 'PRIVATE_TOOL' not in json.dumps(i)


@pytest.mark.parametrize('sql',['UNKNOWN STATEMENT','SELECT secret; DELETE FROM private',None])
def test_unsupported_sql_is_never_proven_observed_read(sql):
    code='import sqlite3\nc=sqlite3.connect("private")\nc.executescript('+repr(sql)+')'
    r=analyze(code)
    assert not facts(r,'capability')
    assert any(g['reason']=='tool_database_operation_unresolved' for g in r['coverage'])


@pytest.mark.parametrize('call,category',[
    ('socket.socket().connect(("private",1))','network.access'),
    ('discord.Webhook.from_url("private").send("private")','messaging.webhook'),
    ('selenium.webdriver.Chrome().get("private")','browser.interaction'),
    ('openai.OpenAI().embeddings.create(input="private")','embedding.invocation'),
    ('openai.OpenAI().responses.create(input="private")','model.invocation'),
    ('chromadb.Client().get_collection("private").query(query_texts=["private"])','vector.query'),
])
def test_versioned_api_rules(call,category):
    root=call.split('.')[0]
    r=analyze('import '+root+'\n'+call)
    assert any(f['category']==category for f in facts(r,'capability'))
    assert 'private' not in json.dumps(r)


def test_deterministic_multi_tool_identity_and_parameters():
    source='from agents import Agent\ndef a(x: str): pass\nasync def b(x: bool=False): pass\na1=Agent(tools=[a,b])\na()\na()'
    a=analyze(source);b=analyze(source)
    assert a==b and len(facts(a,'tool_definition'))==2 and len(facts(a,'tool_call'))==2


def test_openapi_registered_metadata_is_offline_and_method_not_effect(monkeypatch):
    from agentguard.discovery.contracts import contract_inventory
    import agentguard.integrations.tools as tools
    monkeypatch.setattr(tools,'request_json',lambda *_a,**_k:pytest.fail('No HTTP'))
    doc={'openapi':'3.1.1','info':{'version':'1.0.0'},'paths':{'/private':{'delete':{'operationId':'PRIVATE','responses':{'200':{'content':{'application/json':{'schema':{'type':'object'}}}}}}}}}
    r=contract_inventory({'tools':[{'connector':'openapi','document':doc}]})
    assert r['findings'][0]['http_method']=='DELETE'
    assert r['findings'][0]['potential_operation']=='delete' and r['findings'][0]['permission']=='declared_only'
    assert 'PRIVATE' not in json.dumps(r) and '/private' not in json.dumps(r)
    assert contract_inventory({'tools':[{'connector':'mcp'}]})['coverage']==['registered_mcp_contract_missing_no_remote_discovery']


def tool_claim(tmp_path,*,claim_now=True):
    from test_s3_source_inspection import prepared
    from agentguard.execution.source_inspection import workspace_identity,inspect_source
    s,owner,project,runner,args=prepared(tmp_path)
    root=tmp_path/'source';root.mkdir()
    marker=root/'must-not-exist'
    code='from agents import Agent as SDKAgent, function_tool\nimport os\n@function_tool\ndef erase(x: str):\n os.remove("PRIVATE_SOURCE_PATH")\nclass Agent: pass\na=SDKAgent(tools=[erase])\n'
    code+=f'open({str(marker)!r},"w").write("SECRET_CANARY")\n'
    (root/'agent.py').write_text(code)
    workspace=workspace_identity(root);session='b'*32
    token=runner['runner_token'];s.source_capabilities(token,workspace_id=workspace,session=session)
    inspection=s.request_source_inspection(owner,project,**args);claim=s.claim_source_inspection(token,workspace_id=workspace,session=session)
    result=inspect_source(root,args['runtime'])
    result.update(inspection_id=inspection['id'],source_draft=args['source_draft'],scope_fingerprint=claim['scope_fingerprint'],workspace_id=workspace,session=session)
    s.finish_source_inspection(token,inspection_id=inspection['id'],lease=claim['lease'],result=result)
    connection=s.connect(owner,project,'Synthetic tools',args['runtime'],source_inspection=inspection['id'],source_draft=args['source_draft'])
    s.discovery_capabilities(token,workspace_id=workspace,session=session,adapters=[dict(id='agentguard.static_python',version='1.0.0')])
    operation=s.request_discovery(owner,project,connection=connection['id'],runner_id=runner['id'],request_key='e'*32)
    claim=s.claim_discovery(token,workspace_id=workspace,session=session) if claim_now else None
    return s,owner,project,runner,root,operation,claim


def test_real_http_tools_worker_and_immutable_finish_without_invocation(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    secure_fixture_directory(tmp_path)
    s,owner,project,runner,root,op,_=tool_claim(tmp_path,claim_now=False)
    with running_server(s) as url:
        worker=PrivateRunner(Client(url,runner['runner_token']),source_root=root,cache_root=tmp_path/'cache',inspect_sources=True,discover_sources=True)
        worker.inspection_session='b'*32
        result=worker.run_once()
        assert result['id']==op['id'] and result['accepted'] and result['agent_invoked'] is False
        current=Client(url,owner).request('/api/projects/'+project+'/discoveries/'+op['id'])
        revision=Client(url,owner).request('/api/projects/'+project+'/discovery-revisions/'+current['revision'])
        assert revision['validity']=='current' and not revision['authorizes_release'] and not revision['behavioral_evidence']
        assert any(c['properties'].get('category')=='filesystem.delete' for c in revision['inventory']['capabilities'])
        assert all(x not in json.dumps(revision) for x in ('SECRET_CANARY','PRIVATE_SOURCE_PATH',str(root)))
        assert not (root/'must-not-exist').exists()
    with s.status_db() as db:
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM usage').fetchone()[0]==0
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'


@pytest.mark.parametrize('invalid',['source','scope','workspace'])
def test_tools_producer_rejects_binding_drift_without_publication(tmp_path,invalid):
    from agentguard.discovery.producer import inspect_claim
    s,owner,project,runner,root,op,claim=tool_claim(tmp_path)
    if invalid=='source':(root/'agent.py').write_text('class Agent: pass')
    elif invalid=='scope':claim['runtime']['tools']=[]
    else:claim['binding']['workspace_id']='f'*64
    with pytest.raises(ValueError):inspect_claim(root,claim)
    with s.status_db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==0
