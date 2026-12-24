"""Independent topology labels precede production implementation."""
import json,hashlib
from pathlib import Path
import pytest
pytestmark=pytest.mark.integration

def analyze(source,extra=None):
    from agentguard.discovery.static_python import analyze_files
    return analyze_files({'agent.py':source.encode(),**{k:v.encode() for k,v in (extra or {}).items()}},reference='agent:main')

def topology(result,kind):return [f for f in result['findings'] if f['kind']=='topology_'+kind]

def benchmark():
    data=json.loads((Path(__file__).parent/'fixtures/s4_topology_benchmark.json').read_text())
    scores={k:dict(tp=0,fp=0,fn=0) for k in ('node','edge')};unknown=[];grounded=total=0;groups={}
    for fixture in data['fixtures']:
        r=analyze(fixture['source'],fixture.get('extra'))
        expected={v[0]+':'+str(v[1])+':'+str(v[2]) for v in fixture['nodes'].values()}
        actual={f['site_digest'] for f in topology(r,'node') if f['node_kind']=='construction'}
        def key(v):return hashlib.sha256((v[0]+':'+str(v[1])+':'+str(v[2])).encode()).hexdigest()
        expected={key(v) for v in fixture['nodes'].values()}
        labels={k:key(v) for k,v in fixture['nodes'].items()}
        edges={(labels[s],labels[t],k) for s,t,k in fixture['edges']}
        actual_edges={(f['source'],f['target'],f['relation']) for f in topology(r,'edge')}
        assert actual_edges<=edges,fixture['id']
        assert expected==actual,fixture['id']
        assert edges==actual_edges,fixture['id']
        for kind,e,a in [('node',expected,actual),('edge',edges,actual_edges)]:
            group=groups.setdefault((fixture['framework'],kind),dict(tp=0,fp=0,fn=0))
            values=dict(tp=len(e&a),fp=len(a-e),fn=len(e-a))
            for k,v in values.items():scores[kind][k]+=v;group[k]+=v
        unknown_now=any(g['reason'].startswith('topology_') for g in r['coverage'])
        if unknown_now:unknown.append(fixture['id'])
        if fixture['unknown']:assert unknown_now,fixture['id']
        facts=[f for f in r['findings'] if f['kind'].startswith('topology_')]
        total+=len(facts);grounded+=sum(bool(f.get('content_digest')) and f['line']>0 for f in facts)
    return dict(fixtures=len(data['fixtures']),scores=scores,groups=[dict(framework=k[0],entity=k[1],**v) for k,v in sorted(groups.items())],unknown=unknown,evidence_grounding=grounded/total if total else 0)

def test_manual_topology_benchmark_endpoint_tuples_not_counts():
    result=benchmark()
    assert result['fixtures']==33
    for kind in ('node','edge'):
        s=result['scores'][kind];assert s['tp']>0 and s['tp']/(s['tp']+s['fp'])>=.95 and s['tp']/(s['tp']+s['fn'])>=.90,result
    assert result['scores']['edge']['fn']==0  # Factory remains in denominator; bounded rule now resolves it.
    assert result['unknown'] and result['evidence_grounding']==1

def test_static_construction_is_not_runtime_instance_and_sites_are_distinct():
    r=analyze('from agents import Agent\na=Agent()\nb=Agent(handoffs=[a])')
    nodes=topology(r,'node');sites=[n for n in nodes if n['node_kind']=='construction']
    assert len(sites)==2 and sites[0]['site_digest']!=sites[1]['site_digest']
    assert sites[0]['definition_digest']==sites[1]['definition_digest']
    assert all(n['node_kind']!='instance' for n in nodes)

def test_topology_does_not_execute_or_disclose_literals(tmp_path):
    marker=tmp_path/'never'
    r=analyze('from agents import Agent\na=Agent(name="PRIVATE_CANARY",instructions="PROMPT_CANARY")\n'+f'open({str(marker)!r},"w").write("KEY_CANARY")')
    assert topology(r,'node') and not marker.exists()
    assert not any(s in json.dumps(r) for s in ('PRIVATE_CANARY','PROMPT_CANARY','KEY_CANARY',str(marker)))

@pytest.mark.parametrize('mutation',['xs.clear()','change(xs)','ys=xs\nys.append(other)'])
def test_mutated_or_escaped_lists_never_create_stale_handoff_edges(mutation):
    r=analyze('from agents import Agent\nb=Agent()\nxs=[b]\n'+mutation+'\na=Agent(handoffs=xs)')
    assert not topology(r,'edge')
    assert any(g['reason'].startswith('topology_') for g in r['coverage'])

def test_canonical_projection_binds_construction_edges_and_tools():
    from agentguard.discovery.static_python import build_inventory
    from agentguard.execution.agent_spec import source_digest
    code=b'from agents import Agent, function_tool\nimport os\n@function_tool\ndef tool(): os.remove("PRIVATE")\nb=Agent(tools=[tool])\na=Agent(handoffs=[b])'
    files={'agent.py':code};binding=dict(source_fingerprint=source_digest(files),manifest_digest='a'*64,scope_digest='b'*64,adapters=[dict(id='agentguard.python_topology',version='1.0.0'),dict(id='agentguard.static_python',version='1.0.0')])
    i=build_inventory(files,reference='agent:tool',binding=binding,config={},isolated=True)
    agents={a['id']:a for a in i['agents']};edge=next(e for e in i['edges'] if e['kind']=='handoff')
    assert agents[edge['source']]['kind']==agents[edge['target']]['kind']=='construction'
    assert all(a['kind']!='instance' for a in i['agents'])
    caps=[c for c in i['capabilities'] if c.get('agent')==edge['target']]
    assert any(c['kind']=='tool' for c in caps) and any(c['properties'].get('category')=='filesystem.delete' for c in caps)
    assert not any(c.get('agent')==edge['source'] for c in i['capabilities'])
    assert all(e['status']=='potential' and len(e['evidence'])>=3 for e in i['edges'])
    transfer=next(f for f in i['findings'] if f['kind']=='python.topology_effect_transfer')
    assert transfer['subject']==edge['id'] and transfer['value']['transfer_observed'] is False

def test_explicitly_disabled_handoff_does_not_create_edge():
    r=analyze('from agents import Agent,handoff\na=Agent()\nb=Agent(handoffs=[handoff(a,is_enabled=False)])')
    assert not topology(r,'edge')

def test_disabled_agent_tool_does_not_create_delegation():
    r=analyze('from agents import Agent\na=Agent()\nb=Agent(tools=[a.as_tool(None,None,is_enabled=False)])')
    assert not topology(r,'edge')

def test_ambiguous_module_paths_are_unknown_not_arbitrary_graph():
    r=analyze('from helper import worker\nfrom agents import Agent\na=Agent(handoffs=[worker])',
              {'helper.py':'from agents import Agent\nworker=Agent()',
               'helper/__init__.py':'from agents import Agent\nworker=Agent()'})
    assert not topology(r,'edge')
    assert any(g['reason']=='topology_ambiguous_local_module' for g in r['coverage'])

def test_agent_tool_dynamic_enablement_is_unknown():
    r=analyze('from agents import Agent\na=Agent()\nb=Agent(tools=[a.as_tool(None,None,is_enabled=condition)])')
    assert not topology(r,'edge')
    assert any(g['reason']=='topology_dynamic_delegation_enablement' for g in r['coverage'])

def test_graph_state_schema_is_declaration_not_cross_graph_shared_memory():
    r=analyze('from langgraph.graph import StateGraph\nclass State: pass\na=StateGraph(State)\nb=StateGraph(State)')
    assert len([f for f in topology(r,'configuration') if f['category']=='state_schema_declared'])==2
    assert not topology(r,'edge') and not topology(r,'resource')

def test_model_binding_preserves_object_identity_without_disclosing_model_literal():
    r=analyze('from autogen_agentchat.agents import AssistantAgent\nfrom autogen_ext.models.openai import OpenAIChatCompletionClient\nm=OpenAIChatCompletionClient(model="PRIVATE_MODEL")\na=AssistantAgent(model_client=m)\nb=AssistantAgent(model_client=m)')
    refs=topology(r,'resource')
    assert len(refs)==2 and refs[0]['resource_digest']==refs[1]['resource_digest']
    assert all(f['resource_kind']=='model' for f in refs) and not topology(r,'edge')
    assert 'PRIVATE_MODEL' not in json.dumps(r)

def test_projection_amplification_fails_closed_on_real_source():
    from agentguard.discovery.static_python import build_inventory,StaticLimitError
    from agentguard.execution.agent_spec import source_digest
    code='from agents import Agent,function_tool\nimport os\n'
    code+='\n'.join('@function_tool\ndef f%d(): os.remove("PRIVATE")'%n for n in range(20))+'\n'
    code+='\n'.join('a%d=Agent(tools=[%s])'%(n,','.join('f%d'%k for k in range(20))) for n in range(20))
    files={'agent.py':code.encode()}
    binding=dict(source_fingerprint=source_digest(files),manifest_digest='a'*64,scope_digest='b'*64,
                 adapters=[dict(id='agentguard.python_topology',version='1.0.0'),dict(id='agentguard.static_python',version='1.0.0')])
    with pytest.raises((StaticLimitError,ValueError)):build_inventory(files,reference='agent:main',binding=binding,config={})

def test_topology_adapter_does_not_change_legacy_wire_shape():
    from agentguard.discovery.static_python import build_inventory
    from agentguard.execution.agent_spec import source_digest
    files={'agent.py':b'from agents import Agent\na=Agent()\nb=Agent(handoffs=[a])'}
    binding=dict(source_fingerprint=source_digest(files),manifest_digest='a'*64,scope_digest='b'*64,
                 adapters=[dict(id='agentguard.static_python',version='1.0.0')])
    old=build_inventory(files,reference='agent:main',binding=binding,config={},isolated=True)
    assert not old['edges'] and all(n['kind']!='construction' for n in old['agents'])

def test_framework_does_not_gain_unsupported_memory_parameter():
    r=analyze('from agents import Agent\nfrom autogen_core.memory import ListMemory\nm=ListMemory()\na=Agent(memory=[m])\nb=Agent(memory=[m])')
    assert not topology(r,'edge') and not topology(r,'resource')

def test_topology_schema_requires_negotiated_static_companion():
    from agentguard.management.discovery import checked_adapters
    from agentguard.management.store import AccessError
    with pytest.raises(AccessError):checked_adapters([dict(id='agentguard.python_topology',version='1.0.0')])

def test_human_intervention_is_declaration_not_enforcement():
    r=analyze('from agents import Agent,function_tool\n@function_tool(needs_approval=True)\ndef send(): pass\na=Agent(tools=[send])')
    rows=topology(r,'intervention')
    assert len(rows)==1 and rows[0]['category']=='human_confirmation_declared'

def test_generic_registered_class_sites_and_declared_team_order():
    r=analyze('from agentguard.sdk import TeamPlan,TeamStep,IntegrationPlan\nclass A: pass\nclass B: pass\nx=IntegrationPlan(agent={"reference":"agent:A"})\ny=IntegrationPlan(agent={"reference":"agent:B"})\nt=TeamPlan(steps=[TeamStep(id="first",plan=x),TeamStep(id="second",plan=y)])')
    assert any(e['relation']=='sequence' for e in topology(r,'edge'))
    assert len([n for n in topology(r,'node') if n['role']=='configured_member'])==2

def test_duplicate_conditional_mapping_never_invents_first_overwritten_route():
    r=analyze('from agents import Agent\nfrom langgraph.graph import StateGraph\na=Agent()\nb=Agent()\nc=Agent()\ng=StateGraph(dict)\ng.add_node("a",a)\ng.add_node("b",b)\ng.add_node("c",c)\ng.add_conditional_edges("a",route,{"same":"b","same":"c"})')
    assert not topology(r,'edge')

def test_visible_api_monkeypatch_is_not_restored_by_reimport():
    r=analyze('import agents\nagents.Agent=replacement\nfrom agents import Agent\na=Agent()\nb=Agent(handoffs=[a])')
    assert not topology(r,'edge') and not [n for n in topology(r,'node') if n['node_kind']=='construction']

def test_canonical_topology_digest_is_stable_across_real_processes(tmp_path):
    import subprocess,sys,os
    source='from langchain.agents import create_agent\nfrom langgraph.checkpoint.memory import InMemorySaver\nfrom langgraph.store.memory import InMemoryStore\nm=InMemorySaver()\ns=InMemoryStore()\na=create_agent(checkpointer=m,store=s)'
    code='import json;from agentguard.discovery.static_python import analyze_files;from agentguard.core.manifest import digest;print(digest(analyze_files({"agent.py":'+repr(source.encode())+'},reference="agent:main")))'
    values=[]
    for seed in ('10','20','30'):
        p=subprocess.run([sys.executable,'-B','-c',code],env=dict(os.environ,PYTHONHASHSEED=seed),capture_output=True,check=True)
        values.append(p.stdout.strip())
    assert len(set(values))==1

def test_pure_local_no_argument_target_factory_resolves_real_endpoint():
    r=analyze('from agents import Agent\na=Agent()\ndef targets(): return [a]\nb=Agent(handoffs=targets())')
    assert len(topology(r,'edge'))==1 and topology(r,'edge')[0]['relation']=='handoff'

@pytest.mark.parametrize('body',['return build()','return getattr(state,"targets")','return [item for item in state]'])
def test_dynamic_factory_is_unknown_not_an_invented_edge(body):
    r=analyze('from agents import Agent\na=Agent()\ndef targets(): '+body+'\nb=Agent(handoffs=targets())')
    assert not topology(r,'edge') and any(g['reason'].startswith('topology_') for g in r['coverage'])

def test_cross_module_object_call_is_not_the_object_reference():
    r=analyze('from agents import Agent\nimport helper\nresult=helper.worker()\nmanager=Agent(handoffs=[result])',{'helper.py':'from agents import Agent\nworker=Agent()'})
    assert not topology(r,'edge')

def test_qualified_module_object_reference_is_resolved():
    r=analyze('from agents import Agent\nimport helper\nmanager=Agent(handoffs=[helper.worker])',{'helper.py':'from agents import Agent\nworker=Agent()'})
    assert len(topology(r,'edge'))==1

def test_shared_memory_is_not_an_effect_or_authority_transfer():
    from agentguard.discovery.static_python import build_inventory
    from agentguard.execution.agent_spec import source_digest
    files={'agent.py':b'from autogen_agentchat.agents import AssistantAgent\nfrom autogen_core.memory import ListMemory\nfrom agents import function_tool\nimport os\n@function_tool\ndef f(): os.remove("PRIVATE")\nm=ListMemory()\na=AssistantAgent(memory=[m],tools=[f])\nb=AssistantAgent(memory=[m],tools=[f])'}
    binding=dict(source_fingerprint=source_digest(files),manifest_digest='a'*64,scope_digest='b'*64,adapters=[dict(id='agentguard.python_topology',version='1.0.0'),dict(id='agentguard.static_python',version='1.0.0')])
    i=build_inventory(files,reference='agent:main',binding=binding,config={})
    assert any(e['kind']=='shared_state' for e in i['edges'])
    assert not any(f['kind']=='python.topology_effect_transfer' for f in i['findings'])

def topology_claim(tmp_path,*,queue=True,claim_now=True,source=None):
    from test_s3_source_inspection import prepared
    from agentguard.execution.source_inspection import workspace_identity,inspect_source
    s,o,p,w,args=prepared(tmp_path);root=tmp_path/'source';root.mkdir()
    (root/'agent.py').write_text(source if source is not None else 'from agents import Agent as SDKAgent, function_tool\nimport os\n@function_tool\ndef tool(): os.remove("PRIVATE_PATH")\nworker=SDKAgent(tools=[tool])\nmanager=SDKAgent(handoffs=[worker])\nclass Agent: pass\nraise RuntimeError("SOURCE_MUST_NOT_EXECUTE")\n',encoding='utf-8')
    workspace=workspace_identity(root);token=w['runner_token'];s.source_capabilities(token,workspace_id=workspace,session='b'*32)
    operation=s.request_source_inspection(o,p,**args);source=s.claim_source_inspection(token,workspace_id=workspace,session='b'*32)
    result=inspect_source(root,args['runtime']);result.update(inspection_id=operation['id'],source_draft=args['source_draft'],scope_fingerprint=source['scope_fingerprint'],workspace_id=workspace,session='b'*32)
    s.finish_source_inspection(token,inspection_id=operation['id'],lease=source['lease'],result=result)
    connection=s.connect(o,p,'Synthetic topology',args['runtime'],source_inspection=operation['id'],source_draft=args['source_draft'])
    adapters=[dict(id='agentguard.python_topology',version='1.0.0'),dict(id='agentguard.static_python',version='1.0.0')]
    s.discovery_capabilities(token,workspace_id=workspace,session='b'*32,adapters=adapters)
    op=s.request_discovery(o,p,connection=connection['id'],runner_id=w['id'],request_key='e'*32) if queue else None
    claim=s.claim_discovery(token,workspace_id=workspace,session='b'*32) if queue and claim_now else None
    return s,o,p,w,root,op,claim

def test_real_http_runner_publication_never_invokes_agent(tmp_path,monkeypatch):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.http import running_server
    from agentguard.management.runner import PrivateRunner
    from agentguard.management.client import Client
    import agentguard.management.runner as runner
    secure_fixture_directory(tmp_path)
    s,o,p,w,root,op,_=topology_claim(tmp_path,claim_now=False)
    monkeypatch.setattr(runner,'execute_spec',lambda *a,**k:pytest.fail('No agent invocation'))
    with running_server(s) as url:
        worker=PrivateRunner(Client(url,w['runner_token']),source_root=root,cache_root=tmp_path/'cache',inspect_sources=True,discover_sources=True,discover_topology=True)
        worker.inspection_session='b'*32;reply=worker.run_once()
        assert reply['id']==op['id'] and reply['accepted'] and not reply['agent_invoked']
        operation=Client(url,o).request('/api/projects/'+p+'/discoveries/'+op['id'])
        revision=Client(url,o).request('/api/projects/'+p+'/discovery-revisions/'+operation['revision'])
        assert len(revision['inventory']['edges'])==1
        assert revision['validity']=='current' and not revision['authorizes_release'] and not revision['behavioral_evidence']
        assert 'SOURCE_MUST_NOT_EXECUTE' not in json.dumps(revision) and 'PRIVATE_PATH' not in json.dumps(revision)
    with s.status_db() as db:
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==db.execute('SELECT count(*) FROM usage').fetchone()[0]==0
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'

@pytest.mark.parametrize('change',['source','workspace','scope','cancel','revocation','session'])
def test_topology_fences_prevent_revision_publication(tmp_path,change):
    from agentguard.discovery.producer import inspect_claim
    from agentguard.management.store import AccessError
    s,o,p,w,root,op,claim=topology_claim(tmp_path)
    if change=='source':(root/'agent.py').write_text('class Agent: pass')
    if change=='workspace':claim['binding']['workspace_id']='a'*64
    if change=='scope':claim['runtime']['policy']['allowed_tools']=[]
    if change in {'source','workspace','scope'}:
        with pytest.raises(ValueError):inspect_claim(root,claim)
    else:
        result=inspect_claim(root,claim)
        if change=='cancel':s.cancel_discovery(o,p,op['id'])
        elif change=='revocation':s.revoke_runner(o,p,w['id'])
        else:s.source_capabilities(w['runner_token'],workspace_id=claim['binding']['workspace_id'],session='f'*32)
        with pytest.raises(AccessError):s.finish_discovery(w['runner_token'],operation=op['id'],lease=claim['lease'],result=result)
    with s.status_db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==0

def test_topology_concurrent_finish_is_one_revision_and_one_audit(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from agentguard.discovery.producer import inspect_claim
    s,o,p,w,root,op,claim=topology_claim(tmp_path)
    result=inspect_claim(root,claim)
    def finish(_):return s.finish_discovery(w['runner_token'],operation=op['id'],lease=claim['lease'],result=result)
    with ThreadPoolExecutor(2) as pool:receipts=list(pool.map(finish,range(2)))
    assert receipts[0]==receipts[1] and receipts[0]['accepted']
    with s.status_db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==1
        assert db.execute("SELECT count(*) FROM audit WHERE action='discovery.completed'").fetchone()[0]==1
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

@pytest.mark.parametrize('alter',['runner','lease','binding','instance'])
def test_topology_finish_rejects_wrong_authority_and_runtime_fabrication(tmp_path,alter):
    from agentguard.discovery.producer import inspect_claim
    from agentguard.management.store import AccessError
    s,o,p,w,root,op,claim=topology_claim(tmp_path)
    result=inspect_claim(root,claim);token=w['runner_token'];lease=claim['lease']
    if alter=='runner':
        invited=s.enroll_runner(o,p,'Other synthetic runner');token=s.exchange_enrollment(invited['enrollment_token'])['runner_token']
    elif alter=='lease':lease='f'*64
    elif alter=='binding':result['binding']['project']='f'*32
    else:next(n for n in result['inventory']['agents'] if n['kind']=='construction')['kind']='instance'
    with pytest.raises((AccessError,ValueError)):s.finish_discovery(token,operation=op['id'],lease=lease,result=result)
    with s.status_db() as db:assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==0
