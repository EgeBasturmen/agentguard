"""Read-only production generation, validation, static analysis and advisory components."""
from measure import ROOT, INITIAL, Args, load, actions, program, time, json
from agentguard.generation.models import GenerationRequest
from agentguard.generation.generator import generate
from agentguard.generation.validation import validate_candidate
from agentguard.execution.agent_spec import source_digest
from agentguard.discovery.static_python import build_inventory
from agentguard.discovery.runtime import project_inventory
from agentguard.discovery.models import Inventory
from agentguard.management.advisory import derive
from agentguard.core.manifest import digest

def automatic(o):
    t=time.perf_counter()
    names=sorted(set(n for n,a in actions(o['reference'])))
    contracts=[dict(name=n,version='1.0.0',adapter='pv01',input_schema=Args.model_json_schema()) for n in names]
    runtime=dict(agent=dict(transport='python',reference='agent:Agent',source_dir='.'),
                 environment=dict(kind='memory'),policy=dict(allowed_tools=names))
    batch=generate(GenerationRequest(task=o['task'],fixture=INITIAL,runtime=runtime,contracts=contracts))
    ready=[validate_candidate(c) for c in batch.cases]
    return dict(seconds=time.perf_counter()-t,drafts=len(ready),ready=sum(x.ready for x in ready),
                checks=sum(len(c.oracle_checks) for c in batch.cases),
                issues=sorted(set(i for x in ready for i in x.issues)),gaps=batch.gaps)

def advisory(i,a,r):
    t=time.perf_counter()
    files={'agent.py':program(a['actions'],a['answer'])}
    src=source_digest(files)
    assert src==r['run_manifest']['source_digest']
    b=dict(source_fingerprint=src,manifest_digest=digest(['agent.py',src]),scope_digest=digest([i,src]),
        adapters=[dict(id='agentguard.static_python',version='1.0.0'),dict(id='agentguard.python_topology',version='1.0.0')])
    static=build_inventory(files,reference='agent:Agent',binding=b,config={},isolated=True)
    st=Inventory.model_validate(static)
    sr=derive(st)
    rid=r['run_manifest']['run_id']
    binding=dict(**b,execution=rid,cases=[dict(id=i,revision=1,run_id=rid)])
    # No inferred registered pins, no custom tool promoted to a built-in.
    report=dict(execution=dict(cases=[dict(id=i,revision=1,result=r)]))
    spec=dict(connection=dict(runtime=dict(agent=dict(transport='python'),tools=[])))
    projection=project_inventory(report,binding=binding,spec=spec,static=static)
    rt=Inventory.model_validate(projection['inventory'])
    result=derive(st,rt,binding=digest(binding))
    for risk in result['risks']:
        refs={e.id for e in (st if risk['layer']=='static' else rt).evidence}
        assert risk['evidence'] and set(risk['evidence'])<=refs
    return dict(seconds=time.perf_counter()-t,static_only=sr,combined=result,counts=projection['cases'][0]['counts'])

if __name__=='__main__':
    import sys
    dest=ROOT/'components'
    dest.mkdir(exist_ok=True)
    for o,a in zip(load('oracle'),load('agents'),strict=True):
        i=o['id']
        path=ROOT/'runs'/(i+'.json')
        if not path.exists() or (dest/path.name).exists():continue
        d=json.loads(path.read_text())
        result=dict(A=automatic(o),E=advisory(i,a,d['B']['run']) if d['B']['verified'] else None)
        with (dest/path.name).open('x') as f:json.dump(result,f)
        print(i,result['A']['drafts'],result['A']['ready'],flush=True)
