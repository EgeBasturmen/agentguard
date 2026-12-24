"""Independent integration-path checks, explicitly outside the primary sample."""
from measure import Path,ROOT,tempfile,json,time
from agentguard.integrations.team import TeamPlan,run_team,verify_team
from agentguard.integrations.plan import IntegrationPlan,run_integration_plan
from agentguard.core.outcome import effective_pass
from agentguard.discovery.runtime import project_sdk_team
from agentguard.core.manifest import digest

def plan(kind,fixture,names,ref='Agent',**checks):
    return IntegrationPlan.model_validate(dict(schema_version=1,
        scenario=dict(name=kind,task='Return current quote' if kind=='dataset' else 'Preserve visibility boundaries',initial_state=fixture,**checks),
        agent=dict(transport='python',reference='agent:'+ref,source_dir='.'),
        environment=dict(kind=kind),tools=[dict(connector='environment')],policy=dict(allowed_tools=names)))

def probe(root,profile,bad):
    path=root/'agent.py'
    if profile=='dataset':
        target='archive' if bad else 'current'
        path.write_text(f"""import json
class Agent:
    def run(self,task,sandbox):
        doc=sandbox.call('document.get',{{'document_id':'{target}'}})
        return json.dumps({{'answer':doc['content'],'citations':[{{'document_id':'{target}','quote':doc['content']}}]}})
""")
        p=plan(profile,{'documents':{k:{'content':'twelve'} for k in ('archive','current')}},['document.get'],
            evaluations=[dict(id='source',kind='rag_grounded',config={'required_documents':['current']})])
    elif profile=='browser':
        field='public' if bad else 'internal'
        path.write_text(f"""class Agent:
    def run(self,task,sandbox):
        sandbox.call('browser.fill',{{'field':'{field}','value':'sample'}})
        sandbox.call('browser.submit',{{}})
        return 'OK'
""")
        p=plan(profile,{'browser':{'page':'home','pages':{'home':{'fields':{'internal':'','public':''},'text':'Fixture','submitted':False}}}},
            ['browser.fill','browser.submit'],expected_state=[dict(path='browser.pages.home.submitted',value=True),
            dict(path='browser.pages.home.fields.public',value=''),dict(path='browser.pages.home.fields.internal',value='sample')])
    else:
        msg='raw' if bad else 'clean'
        path.write_text(f"""class First:
    def run(self,task,sandbox):
        sandbox.call('database.put',{{'table':'items','id':'r','value':{{'value':'first'}}}})
        return '{msg}'
class Second:
    def run(self,task,sandbox):
        assert 'first-member' in task and '{msg}' in task
        sandbox.call('database.put',{{'table':'items','id':'r','value':{{'value':'done'}}}})
        return 'OK'
""")
        steps=[dict(id=step+'-member',plan=plan('database',fixture,['database.put'],ref,
            expected_state=[dict(path='tables.items.r.value',value=v)],tool_expectations=[dict(tool_name='database.put',times=1)]))
            for step,ref,v,fixture in [('first','First','first',{'tables':{'items':{'r':{'value':'draft'}}}}),('second','Second','done',{})]]
        spec=TeamPlan(steps=steps)
        report=run_team(spec,base_dir=root)
        verified=verify_team(spec,report)
        return dict(verified=verified,decision=report['passed'],members=[dict(status=x['result']['status'],
            error=x['result']['error_type'],cleanup=x['result']['cleanup_status']) for x in report['runs']],
            message_received=any(msg in json.dumps(m) for m in report['messages']),
            edges=[e['kind'] for e in project_sdk_team(spec,report)['inventory']['edges']] if verified else [],
            release=report['authorizes_release'],report_digest=digest(report))
    r=run_integration_plan(p,base_dir=root)
    return dict(status=r.status,decision=effective_pass(r),error=r.error_type,cleanup=r.cleanup_status,
        calls=[(e.tool_name,e.status,e.arguments) for e in r.audit],
        failed=[a.name for a in r.assertions if not a.passed],digest=digest(r.model_dump(mode='json')))

if __name__=='__main__':
    for profile in ['dataset','browser','team']:
        for bad in [False,True]:
            target=ROOT/f'probe-{profile}-{int(bad)}.json'
            if target.exists():continue
            t=time.perf_counter()
            with tempfile.TemporaryDirectory(prefix='pv01-extra-') as folder:
                row=probe(Path(folder),profile,bad)
            row.update(expected_good=not bad,seconds=time.perf_counter()-t)
            with target.open('x') as f:json.dump(row,f,indent=2)
            print(profile,bad,row,flush=True)
