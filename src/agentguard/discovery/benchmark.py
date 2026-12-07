"""Pure stratified scoring. Expected sets must be curated independently."""
from agentguard.discovery.models import bounded_json


def score(rows):
    bounded_json(rows)
    groups={}
    for row in rows:
        if set(row)!={'framework','method','entity','expected','actual'}:raise ValueError('BENCHMARK_FIELDS')
        key=tuple(row[k] for k in ('framework','method','entity'))
        if any(not isinstance(v,str) or not 1<=len(v)<=100 for v in key):raise ValueError('BENCHMARK_GROUP')
        for name in ('expected','actual'):
            values=row[name]
            if not isinstance(values,list) or any(not isinstance(v,str) for v in values) or len(set(values))!=len(values):raise ValueError('BENCHMARK_IDENTITIES')
        expected,actual=set(row['expected']),set(row['actual'])
        tp,fp,fn=groups.get(key,(0,0,0))
        groups[key]=(tp+len(expected&actual),fp+len(actual-expected),fn+len(expected-actual))
    result=[]
    for (framework,method,entity),(tp,fp,fn) in sorted(groups.items()):
        result.append(dict(framework=framework,method=method,entity=entity,true_positive=tp,false_positive=fp,false_negative=fn,
                           precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None))
    return dict(schema_version=1,groups=result,targets_measured=False,
                assurance='Synthetic finite benchmark; not general framework accuracy or customer validation.')
