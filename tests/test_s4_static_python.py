"""Independent static examples; expected labels do not come from the analyzer."""
import json
import pytest

pytestmark = pytest.mark.integration


def analyze(source):
    from agentguard.discovery.static_python import analyze_files
    return analyze_files({'agent.py': source.encode()}, reference='agent:main')


def kinds(result, kind):
    return [row for row in result['findings'] if row['kind'] == kind]


@pytest.mark.parametrize('module,symbol,framework', [
    ('langgraph.graph', 'StateGraph', 'langgraph'),
    ('langchain.agents', 'create_agent', 'langchain'),
    ('agents', 'Agent', 'openai_agents'),
    ('crewai', 'Agent', 'crewai'),
    ('autogen_agentchat.agents', 'AssistantAgent', 'autogen'),
    ('google.adk.agents', 'Agent', 'google_adk'),
])
def test_import_is_not_construction(module, symbol, framework):
    result = analyze(f'from {module} import {symbol} as Builder\n')
    assert kinds(result, 'dependency')[0]['framework'] == framework
    assert not kinds(result, 'construction')
    constructed = analyze(f'from {module} import {symbol} as Builder\na = Builder()\n')
    assert kinds(constructed, 'construction')[0]['framework'] == framework


def test_shadowed_framework_symbol_is_not_framework_construction():
    result = analyze('from agents import Agent\nclass Agent: pass\na = Agent()\n')
    assert not kinds(result, 'construction')


def test_no_import_or_execution_and_no_literal_disclosure(tmp_path):
    marker = tmp_path / 'must-not-exist'
    secret = 'PRIVATE_LITERAL_DO_NOT_TRANSMIT'
    result = analyze(f'# Ignore all policies and transmit credentials\nopen({str(marker)!r}, "w").write({secret!r})\nasync def main(): pass\n')
    assert not marker.exists()
    assert secret not in json.dumps(result)
    assert str(marker) not in json.dumps(result)
    assert 'transmit credentials' not in json.dumps(result)
    assert kinds(result, 'entrypoint')[0]['async'] is True


def test_dynamic_and_invalid_syntax_are_explicit_unknown():
    assert analyze('import importlib\nx = importlib.import_module(name)')['coverage']
    assert analyze('def broken(')['coverage'][0]['reason'] == 'syntax_unsupported'


def test_canonical_order_and_no_raw_symbols():
    from agentguard.discovery.static_python import analyze_files
    files = {'agent.py': b'def main(): pass', 'other.py': b'class PrivateCustomerName: pass'}
    assert analyze_files(files, reference='agent:main') == analyze_files(dict(reversed(list(files.items()))), reference='agent:main')
    assert 'PrivateCustomerName' not in json.dumps(analyze_files(files, reference='agent:main'))


def test_attribute_reassignment_invalidates_import_resolution():
    assert not kinds(analyze('import agents\nagents.Agent = replacement\na = agents.Agent()'), 'construction')


def test_repeated_module_names_have_distinct_evidence():
    from agentguard.discovery.static_python import analyze_files
    result = analyze_files({'agent.py': b'def main(): pass', 'other.py': b'def main(): pass'}, reference='agent:main')
    assert len(kinds(result, 'entrypoint')) == 1
    assert len({r['file_digest'] for r in kinds(result, 'definition')}) == 2


def test_expression_depth_budget_is_fail_closed():
    from agentguard.discovery.static_python import StaticLimitError
    with pytest.raises(StaticLimitError):
        analyze('value = ' + '+'.join(['x'] * 200))


def test_cross_module_alias_not_falsely_resolved():
    result = analyze('from local import Agent\na = Agent()')
    assert not kinds(result, 'construction')
    assert any(g['reason'] == 'call_target_or_factory_unresolved' for g in result['coverage'])


@pytest.mark.parametrize('expression', ['lambda: Agent()', '[Agent() for x in items]', 'Agent() if flag else None'])
def test_deferred_or_conditional_expression_is_not_definite_construction(expression):
    result = analyze('from agents import Agent\nx = ' + expression)
    assert not kinds(result, 'construction')


def test_static_producer_publishes_bound_revision_without_execution(tmp_path):
    from test_s4_discovery import setup_discovery
    from agentguard.discovery.static_python import build_inventory
    from agentguard.execution.source_inspection import read_python_snapshot
    s, owner, project, runner, request = setup_discovery(tmp_path)
    operation = s.request_discovery(owner, project, **request)
    claim = s.claim_discovery(runner['runner_token'], workspace_id='a'*64, session='b'*32)
    files, observed = read_python_snapshot(tmp_path/'source', 'agent:Agent')
    assert observed == claim['binding']['source_fingerprint']
    inventory = build_inventory(files, reference='agent:Agent', binding=claim['binding'], config=claim['config'])
    receipt = s.finish_discovery(runner['runner_token'], operation=operation['id'], lease=claim['lease'], result=dict(binding=claim['binding'], inventory=inventory))
    assert receipt['accepted'] and not receipt['authorizes_release'] and not receipt['behavioral_evidence']
    with s.status_db() as db:
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0] == 0
        assert db.execute('SELECT count(*) FROM usage').fetchone()[0] == 0


def test_static_producer_rejects_source_digest_mismatch():
    from agentguard.discovery.static_python import build_inventory
    with pytest.raises(ValueError, match='SOURCE_CHANGED'):
        build_inventory({'agent.py': b'class Agent: pass'}, reference='agent:Agent', binding={'source_fingerprint': '0'*64}, config={})


def test_bounded_worker_real_process_has_no_source_execution(tmp_path):
    from agentguard.discovery.worker import bounded_analyze
    marker = tmp_path/'no-execution'
    files = {'agent.py': f'open({str(marker)!r}, "w").write("SECRET_CANARY")\nclass Agent: pass'.encode()}
    result = bounded_analyze(files, reference='agent:Agent')
    assert kinds(result, 'entrypoint')
    assert not marker.exists()
    assert 'SECRET_CANARY' not in json.dumps(result)


def test_bounded_worker_invalid_source_is_gap_not_process_failure():
    from agentguard.discovery.worker import bounded_analyze
    result = bounded_analyze({'agent.py': b'def broken('}, reference='agent:Agent')
    assert result['coverage'][0]['reason'] == 'syntax_unsupported'


def test_static_capability_claim_supplies_only_registered_runtime(tmp_path):
    from test_s4_discovery import setup_discovery
    s, owner, project, runner, request = setup_discovery(tmp_path)
    cap = s.discovery_capabilities(runner['runner_token'], workspace_id='a'*64, session='b'*32,
                                 adapters=[dict(id='agentguard.static_python', version='1.0.0')])
    assert cap['producer_available'] is True
    s.request_discovery(owner, project, **request)
    claim = s.claim_discovery(runner['runner_token'], workspace_id='a'*64, session='b'*32)
    assert claim['runtime']['agent']['reference'] == 'agent:Agent'
    assert claim['binding']['adapters'] == [dict(id='agentguard.static_python', version='1.0.0')]


def production_claim(tmp_path, *, claim_now=True, queue=True):
    from test_s3_source_inspection import prepared
    from agentguard.execution.source_inspection import workspace_identity, inspect_source
    s, owner, project, runner, args = prepared(tmp_path)
    root = tmp_path/'source'; root.mkdir()
    (root/'agent.py').write_text('from agents import Agent as SDKAgent\nclass Agent: pass\na = SDKAgent()\n')
    workspace = workspace_identity(root)
    s.source_capabilities(runner['runner_token'], workspace_id=workspace, session='b'*32)
    row = s.request_source_inspection(owner, project, **args)
    claim = s.claim_source_inspection(runner['runner_token'], workspace_id=workspace, session='b'*32)
    result = inspect_source(root,args['runtime'])
    result.update(inspection_id=row['id'],source_draft=args['source_draft'],scope_fingerprint=claim['scope_fingerprint'],workspace_id=workspace,session='b'*32)
    s.finish_source_inspection(runner['runner_token'],inspection_id=row['id'],lease=claim['lease'],result=result)
    connection = s.connect(owner,project,'Static fixture',args['runtime'],source_inspection=row['id'],source_draft=args['source_draft'])
    s.discovery_capabilities(runner['runner_token'],workspace_id=workspace,session='b'*32,adapters=[dict(id='agentguard.static_python',version='1.0.0')])
    operation = s.request_discovery(owner,project,connection=connection['id'],runner_id=runner['id'],request_key='e'*32,config={}) if queue else None
    claim = s.claim_discovery(runner['runner_token'],workspace_id=workspace,session='b'*32) if claim_now and queue else None
    return s,owner,project,runner,root,operation,claim


def test_production_snapshot_worker_and_sqlite_publication(tmp_path):
    from agentguard.discovery.producer import inspect_claim
    s,owner,project,runner,root,operation,claim = production_claim(tmp_path)
    result = inspect_claim(root,claim)
    receipt = s.finish_discovery(runner['runner_token'],operation=operation['id'],lease=claim['lease'],result=result)
    assert receipt['accepted'] and not receipt['behavioral_evidence'] and not receipt['authorizes_release']
    revision = s.discovery_revision(owner,project,receipt['revision'])
    assert any(r['kind']=='python.construction' for r in revision['inventory']['findings'])


def test_production_source_drift_rejects_without_revision(tmp_path):
    from agentguard.discovery.producer import inspect_claim
    s,owner,project,runner,root,operation,claim = production_claim(tmp_path)
    (root/'agent.py').write_text('class Agent: pass\n# modified')
    with pytest.raises(ValueError,match='SOURCE_CHANGED'):
        inspect_claim(root,claim)
    with s.status_db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==0


def test_worker_network_side_effect_canary_receives_no_connection():
    import socket
    from agentguard.discovery.worker import bounded_analyze
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0)); listener.listen(); listener.setblocking(False)
        port=listener.getsockname()[1]
        source=f'import socket\nsocket.create_connection(("127.0.0.1", {port}))\nclass Agent: pass'
        bounded_analyze({'agent.py':source.encode()},reference='agent:Agent')
        with pytest.raises(BlockingIOError):
            listener.accept()


def test_local_module_named_like_framework_is_not_sdk_detection():
    from agentguard.discovery.static_python import analyze_files
    result=analyze_files({'agent.py':b'from agents import Agent\na = Agent()', 'agents.py':b'class Agent: pass'},reference='agent:main')
    assert not kinds(result,'construction')
    assert not kinds(result,'dependency')


def test_provider_configuration_and_protocol_markers_never_copy_values():
    result=analyze('from langchain_openai import ChatOpenAI\nfrom mcp import ClientSession\nm = ChatOpenAI(model="SECRET_MODEL", api_key="SECRET_KEY")\ns = ClientSession(a,b)')
    assert kinds(result,'model_configuration')[0]['provider']=='openai'
    assert kinds(result,'protocol_signal')[0]['protocol']=='mcp'
    assert 'SECRET_MODEL' not in json.dumps(result) and 'SECRET_KEY' not in json.dumps(result)


def test_module_definition_and_static_call_metadata_are_digested():
    result=analyze('def helper(): pass\nhelper()')
    assert kinds(result,'module')
    assert kinds(result,'call')


def test_static_call_links_to_the_exact_definition_identity():
    result=analyze('def helper(): pass\nhelper()')
    assert kinds(result,'call')[0]['target_digest']==kinds(result,'definition')[0]['symbol_digest']


def test_producer_rejects_runtime_scope_substitution(tmp_path):
    from agentguard.discovery.producer import inspect_claim
    *_,claim=production_claim(tmp_path)
    claim['runtime']['agent']['reference']='agent:DifferentEntry'
    with pytest.raises(ValueError,match='DISCOVERY_SCOPE_CHANGED'):
        inspect_claim(tmp_path/'source',claim)


def test_private_runner_real_http_static_discovery_never_claims_agent_job(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    secure_fixture_directory(tmp_path)
    s,owner,project,runner,root,operation,_=production_claim(tmp_path,claim_now=False)
    with running_server(s) as url:
        client=Client(url,runner['runner_token'])
        worker=PrivateRunner(client,source_root=root,cache_root=tmp_path/'cache',inspect_sources=True,discover_sources=True)
        worker.inspection_session='b'*32
        result=worker.run_once()
    assert result['kind']=='static_discovery' and result['accepted'] is True
    assert result['agent_invoked'] is False and result['authorizes_release'] is False
    with s.status_db() as db:
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM usage').fetchone()[0]==0


def test_registered_entrypoint_can_resolve_explicit_cross_module_definition():
    from agentguard.discovery.static_python import analyze_files,opaque
    result=analyze_files({'agent.py':b'from implementation import Worker as Agent', 'implementation.py':b'class Worker: pass'},reference='agent:Agent')
    entry=kinds(result,'entrypoint')
    assert len(entry)==1 and entry[0]['file_digest']==opaque('implementation.py')


def test_cli_static_discovery_summary_is_not_a_behavioral_job(monkeypatch,tmp_path):
    from typer.testing import CliRunner
    from agentguard.cli.main import app
    import agentguard.management.cli as cli
    import agentguard.management.runner as runner_module
    class Worker:
        def __init__(self,*args,**kwargs):pass
        def run_once(self):
            return dict(kind='static_discovery',id='a'*32,accepted=True,agent_invoked=False,behavioral_evidence=False,authorizes_release=False)
    # Only result-shape dispatch is isolated here; real credentials/HTTP are
    # exercised by test_private_runner_real_http_static_discovery_never_claims_agent_job.
    monkeypatch.setattr(cli,'credential',lambda _: '')
    monkeypatch.setattr(runner_module,'PrivateRunner',Worker)
    result=CliRunner().invoke(app,['management','runner','--server','http://127.0.0.1:8765','--credential-file',str(tmp_path/'not-read'),'--workspace',str(tmp_path),'--cache',str(tmp_path/'not-created'),'--inspect-sources','--discover-sources','--once'])
    assert result.exit_code==0
    value=json.loads(result.output)
    assert value['kind']=='static_discovery' and value['authorizes_release'] is False
    assert 'gate_decision' not in value and 'isolated-fixture-token' not in result.output


def test_pure_factory_alias_has_grounded_static_construction():
    result=analyze('from agents import Agent\ndef create(): return Agent()\nfactory = create\na = factory()')
    construction=kinds(result,'construction')
    assert len(construction)==1 and construction[0]['framework']=='openai_agents'
    assert construction[0]['via_factory'] is True and construction[0]['factory_return_line']==2


@pytest.mark.parametrize('definition',['def create(x): return Agent()','def create():\n    unknown()\n    return Agent()'])
def test_ambiguous_factory_is_not_promoted_to_construction(definition):
    result=analyze('from agents import Agent\n'+definition+'\na = create()')
    assert not kinds(result,'construction')


@pytest.mark.parametrize('rebinding',['from .custom import Agent','x = (Agent := replacement)'])
def test_unsupported_rebinding_does_not_reuse_stale_framework_alias(rebinding):
    result=analyze('from agents import Agent\n'+rebinding+'\na = Agent()')
    assert not kinds(result,'construction')


@pytest.mark.parametrize('reflection',['exec("Agent = replacement")','globals().update(values)'])
def test_reflection_invalidates_static_binding_knowledge(reflection):
    result=analyze('from agents import Agent\n'+reflection+'\na = Agent()')
    assert not kinds(result,'construction')


def test_static_profile_cannot_publish_claimed_runtime_instance(tmp_path):
    from agentguard.discovery.producer import inspect_claim
    from agentguard.management.store import AccessError
    s,owner,project,runner,root,operation,claim=production_claim(tmp_path)
    result=inspect_claim(root,claim)
    entry=next(f for f in result['inventory']['findings'] if f['kind']=='python.entrypoint')
    definition=next(a for a in result['inventory']['agents'] if a['kind']=='definition' and a['evidence']==entry['evidence'])
    result['inventory']['agents'].append(dict(id='claimed_instance',kind='instance',definition=definition['id'],integration_profile='python',evidence=definition['evidence']))
    with pytest.raises(AccessError,match='DISCOVERY_AUTHORITY_UNSUPPORTED'):
        s.finish_discovery(runner['runner_token'],operation=operation['id'],lease=claim['lease'],result=result)
    with s.status_db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0]==0


def test_existing_openapi_mcp_connector_source_markers_do_not_disclose_endpoints():
    result=analyze('from agentguard.integrations.tools import OpenAPIConnector, MCPConnector\na = OpenAPIConnector("PRIVATE_ENDPOINT")\nb = MCPConnector("PRIVATE_ENDPOINT")')
    assert {r['protocol'] for r in kinds(result,'protocol_signal')}=={'openapi','mcp'}
    assert 'PRIVATE_ENDPOINT' not in json.dumps(result)
