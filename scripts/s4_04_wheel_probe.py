"""Installed bounded topology worker and canonical adapter compatibility probe."""
import json


def verify():
    from agentguard.discovery.worker import bounded_analyze
    from agentguard.discovery.static_python import build_inventory
    from agentguard.execution.agent_spec import source_digest
    files={'agent.py':b'from agents import Agent\na=Agent()\nb=Agent(handoffs=[a])\nraise RuntimeError("SOURCE_NOT_EXECUTED")'}
    result=bounded_analyze(files,reference='agent:main',topology=True)
    assert len([f for f in result['findings'] if f['kind']=='topology_edge'])==1
    binding=dict(source_fingerprint=source_digest(files),manifest_digest='a'*64,scope_digest='b'*64,
                 adapters=[dict(id='agentguard.python_topology',version='1.0.0'),dict(id='agentguard.static_python',version='1.0.0')])
    inventory=build_inventory(files,reference='agent:main',binding=binding,config={},isolated=True)
    assert len(inventory['edges'])==1 and inventory['edges'][0]['kind']=='handoff'
    assert all(n['kind']!='instance' for n in inventory['agents'])
    assert 'SOURCE_NOT_EXECUTED' not in json.dumps(inventory)
    binding['adapters']=binding['adapters'][1:]
    legacy=build_inventory(files,reference='agent:main',binding=binding,config={},isolated=True)
    assert not legacy['edges'] and not any(n['kind']=='construction' for n in legacy['agents'])
    return dict(s4_04_installed_topology_worker=True,s4_04_canonical_topology=True,
                s4_04_legacy_static_compatible=True,s4_04_runtime_instances_observed=False)


if __name__=='__main__':print(json.dumps(verify()))
