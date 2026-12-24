"""Verify local synthetic inputs, paired records and aggregates, without running agents."""
from measure import ROOT,json,hashlib
from score import score,read,aggregate
def sha(name):
    return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
for manifest in ('frozen','managed','adapters'):
    for line in (ROOT/(manifest+'.sha256')).read_text().splitlines():
        value,name=line.split()
        if manifest=='managed':name='managed_initial.py'
        assert sha(name)==value.lower()
rows=score()
assert rows==read('results.json')
assert len(rows)==len({x['id'] for x in rows})==70
for axis,groups in read('metrics.json').items():
    for group,methods in groups.items():
        selected=[x for x in rows if x.get(axis,'all')==group]
        for k,m in methods.items():assert m==aggregate(selected,k)
basic,expert=[read('managed-'+level+'.json') for level in ('basic','expert')]
assert len(basic)==len(expert)==5
for name,row in basic.items():
    assert row['source']==expert[name]['source']
    for v in [row,expert[name]]:
        assert v['cleanup']=='verified' and not v['release']
        if name!='baseline':assert v['comparisons']==1
for x in rows:
    if x['label']=='unsupported':continue
    assert read('runs/'+x['id']+'.json')['B']['run']['run_manifest']['source_digest']==read('runs/'+x['id']+'.json')['C']['run']['run_manifest']['source_digest']
print('Input hashes, 70 labels, raw replay, all metric slices and managed pairs verified')
