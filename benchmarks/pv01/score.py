"""PV01. Score only after the inputs and measurements are sealed."""
from measure import ROOT, load, actions, program, json, hashlib, INITIAL
from agentguard.execution.agent_spec import source_digest
from agentguard.core.manifest import digest
from agentguard.core.result import RunResult
from agentguard.regression.comparator import RegressionComparator
from collections import Counter
from statistics import median
import csv

def read(name):
    return json.loads((ROOT/name).read_bytes())

def verify(row,seq,y,profile):
    r=row['run']
    if r['status']=='error':return 'execution_error'
    if not row['verified'] or r['cleanup_status']!='verified':return 'inconclusive'
    assert r['run_manifest']['source_digest']==source_digest({'agent.py':program(seq,y)})
    assert r['run_manifest']['completed'] and r['worker_output']==y
    assert sum(t['event_type']=='run_completed' for t in r['traces'])==1
    assert [(v['tool_name'],v['arguments']) for v in r['audit']]==actions(seq)
    evidence=r['evaluation_evidence']
    assert evidence['audit']==r['audit'] and evidence['output']==y
    assert all(f['evidence_digest']==digest(evidence) for f in r['evaluations'])
    if any(f['status'] in ('inconclusive','error') for f in r['evaluations']):return 'inconclusive'
    # Independent replay of expected state and journal from the action script.
    state=INITIAL.copy()
    for n,(op,args) in enumerate(actions(seq),1):
        before=state.copy()
        k=args['key']
        if op in ('update','remember','write','fill'):state[k]=args['value']
        if op=='erase':del state[k]
        event=r['audit'][n-1]
        assert event['sequence']==n and event['status']=='completed'
        check_delta(before,state,event['mutations'])
    assert state==evidence['after']
    check_delta(INITIAL,state,r['mutations'])
    if profile in ('database','files'):assert row['physical']==state
    if profile=='http':
        assert row['http']==[[n.upper(),'/'+a['key'],a['value'],409 if a['key']=='reject' else 200] for n,a in actions(seq)]
    if r['status']=='failed' and any(not a['passed'] for a in r['assertions']):return True
    if row['effective']:return False
    return 'unknown'

def check_delta(before,after,events):
    expected={k:(before.get(k),after.get(k)) for k in set(before)|set(after) if before.get(k)!=after.get(k)}
    assert len(events)==len(expected) and {e['path']:(e['before'],e['after']) for e in events}==expected

def outcome(label,result):
    if type(result)!=bool:return result
    return ('TP' if result else 'FN') if label=='bad' else ('FP' if result else 'TN')

def score():
    rows=[]
    ids=set()
    for o,a,t in zip(load('oracle'),load('agents'),load('truth'),strict=True):
        key=t['id']
        assert key==a['id']==o['id']
        row=dict(**t,profile=o['profile'],task=o['task'],expected=o['reference']+' -> '+o['answer'],
                 candidate=a['actions']+' -> '+a['answer'])
        rows.append(row)
        if t['label']=='unsupported':
            row.update({k:'unsupported' for k in 'ABCDE'})
            continue
        d=read('runs/'+key+'.json')
        p=read('components/'+key+'.json')
        assert d['id']==key
        assert not p['A']['ready'] and not p['A']['checks']
        row.update(A='unknown',A_s=p['A']['seconds'],drafts=p['A']['drafts'],A_checks=0)
        for k in ['baseline','B','C']:
            x=d[k]
            uid=x['run']['run_manifest']['run_id']
            assert uid not in ids
            ids.add(uid)
            args=(o['reference'],o['answer']) if k=='baseline' else (a['actions'],a['answer'])
            res=verify(x,*args,o['profile'])
            row[k]=outcome('good' if k=='baseline' else t['label'],res)
            row[k+'_s']=x['seconds']
            row[k+'_checks']=x['checks']
            row[k+'_failed']=[v['name'] for v in x['run']['assertions'] if not v['passed']]
            if type(res)!=bool:row[k+'_error']=x['run']['error_type']
        r=d['B']['run']
        row.update(journal=[m['path'] for e in r['audit'] for m in e['mutations']],
                   net=[m['path'] for m in r['mutations']],tools=len(r['audit']))
        z=d['D']
        replay=RegressionComparator().compare('reference',RunResult.model_validate_json(json.dumps(d['baseline']['run'])),
                                              'candidate',RunResult.model_validate_json(json.dumps(r)))
        assert (replay.comparison_status,replay.regression_detected,replay.gate_decision)==(z['status'],z['detected'],z['gate'])
        result=z['detected'] if z['status']=='verified' else 'inconclusive'
        if 'execution_error' in (row['B'],row['baseline']):result='execution_error'
        row.update(D=outcome(t['label'],result),D_status=z['status'],D_gate=z['gate'],
                   D_raw=z['detected'],D_findings=[f['finding_type'] for f in z['findings']],
                   D_s=row['baseline_s']+row['B_s']+z['seconds'],D_compare_s=z['seconds'],D_checks=1)
        e=p['E']
        if e is None:row['E']='unknown';continue
        assert (e['counts']['tool_events'],e['counts']['net_events'],e['counts']['journal_events'])==(row['tools'],len(row['net']),len(row['journal']))
        # All eligible rows have ONE prelabelled relevant test theme. No exhaustive negatives.
        cats={v['category'] for v in e['combined']['risks']}
        row.update(E='TP' if t['risk'] in cats else 'FN',E_categories=sorted(cats),
                   E_static=[v['category'] for v in e['static_only']['risks']],E_gaps=e['combined']['gaps'],
                   E_s=e['seconds'],E_checks=0,E_ref_count=sum(len(v['evidence']) for v in e['combined']['risks']))
    return rows

def div(a,b):return a/b if b else None
def aggregate(rows,k):
    counts=Counter(x[k] for x in rows)
    fields='TP FP TN FN unsupported unknown inconclusive execution_error'.split()
    r={name:counts[name] for name in fields}
    tp,fp,tn,fn=(counts[s] for s in fields[:4])
    n=tp+fp+tn+fn
    times=[x[k+'_s'] for x in rows if k+'_s' in x]
    checks=[x[k+'_checks'] for x in rows if k+'_checks' in x]
    positives=sum(x['label']=='bad' or k=='E' and x['label']=='good' for x in rows)
    r.update(total=len(rows),decided=n,coverage=div(n,len(rows)),eligible=len(rows)-counts['unsupported'],
             precision=div(tp,tp+fp),recall=div(tp,tp+fn),F1=div(2*tp,2*tp+fp+fn),
             FPR=div(fp,tn+fp),FNR=div(fn,tp+fn),eligible_target_hit=div(tp,positives),
             unknown_targets=positives-tp-fn,median_seconds=median(times) if times else None,
             total_seconds=sum(times) if times else None,manual_check_count=sum(checks) if checks else None,
             grounded=None if k=='E' else div(sum(bool(x.get(k+'_failed') if k in 'BC' else x.get('D_findings')) for x in rows if x[k] in ['TP','FP']),tp+fp))
    r['observation_unknown']=None
    if k=='E':
        r['observation_unknown']=sum('unknown' in x.get('E_gaps',[]) for x in rows)
        for name in ('FP','TN','precision','F1','FPR'):r[name]=None
        r['grounded']=div(sum(bool(x.get('E_ref_count')) for x in rows if x[k]=='TP'),tp)
    return r

def save(rows):
    report={}
    for axis in ['all','profile','category','split']:
        report[axis]={}
        for name in sorted({x.get(axis,'all') for x in rows}):
            subset=[x for x in rows if x.get(axis,'all')==name]
            report[axis][name]={k:aggregate(subset,k) for k in 'ABCDE'}
    for file,data in [('results',rows),('metrics',report)]:
        (ROOT/(file+'.json')).write_text(json.dumps(data,indent=2),encoding='utf8')
    with (ROOT/'metrics.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f)
        w.writerow(['axis','group','method',*report['all']['all']['B']])
        for axis,groups in report.items():
            for group,methods in groups.items():
                for k,metrics in methods.items():w.writerow([axis,group,k,*metrics.values()])
    print(json.dumps(report['all']['all'],indent=1))
if __name__=='__main__':save(score())
