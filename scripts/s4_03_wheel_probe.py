"""Installed static tool discovery, not native framework execution."""
import json


def verify():
    from agentguard.discovery.worker import bounded_analyze
    from agentguard.discovery.static_python import build_inventory
    from agentguard.execution.agent_spec import source_digest
    from agentguard.discovery.contracts import contract_inventory
    files={'agent.py':b'from agents import Agent, function_tool\nimport os\n@function_tool\ndef f(x: str): os.remove("PRIVATE_LITERAL")\na=Agent(tools=[f])'}
    result=bounded_analyze(files,reference='agent:f')
    assert len([f for f in result['findings'] if f['kind']=='tool_definition'])==1
    assert len([f for f in result['findings'] if f['kind']=='tool_registration'])==1
    assert any(f.get('category')=='filesystem.delete' for f in result['findings'])
    binding=dict(source_fingerprint=source_digest(files),manifest_digest='a'*64,scope_digest='b'*64,adapters=[dict(id='agentguard.static_python',version='1.0.0')])
    inventory=build_inventory(files,reference='agent:f',binding=binding,config={},isolated=True)
    assert any(c['kind']=='tool' and c['properties']['registration'] for c in inventory['capabilities'])
    assert all(c['dimension']=='potential' for c in inventory['capabilities'])
    assert 'PRIVATE_LITERAL' not in json.dumps(inventory)
    assert contract_inventory({'tools':[{'connector':'mcp'}]})['coverage']
    return dict(s4_03_static_tools=True,s4_03_canonical_capabilities=True,s4_03_no_tool_invocation=True,s4_03_offline_contracts=True)


if __name__=='__main__':print(json.dumps(verify()))
