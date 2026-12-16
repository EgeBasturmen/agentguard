"""Measure broader holdout misses honestly; labels are independent of analyzer."""
import json
from pathlib import Path
import pytest

pytestmark=pytest.mark.integration


def measure():
    from agentguard.discovery.static_python import analyze_files
    fixtures=json.loads((Path(__file__).parent/'fixtures/s4_discovery_holdout.json').read_text())['fixtures']
    rows=[];facts=grounded=0
    for fixture in fixtures:
        value=analyze_files({'agent.py':fixture['source'].encode()},reference='agent:Worker',topology=True)
        counts={key:sum(f['kind']=='topology_'+key and (key!='node' or f.get('node_kind')=='construction') for f in value['findings']) for key in ('node','edge')}
        facts+=len(value['findings']);grounded+=sum(bool(f.get('file_digest')) and f.get('line',0)>0 for f in value['findings'])
        rows.append(dict(id=fixture['id'],group=fixture['group'],expected=dict(node=fixture['nodes'],edge=fixture['edges']),actual=counts,unknown=[g['reason'] for g in value['coverage']]))
    scores={}
    for key in ('node','edge'):
        tp=sum(min(r['expected'][key],r['actual'][key]) for r in rows)
        fp=sum(max(0,r['actual'][key]-r['expected'][key]) for r in rows)
        fn=sum(max(0,r['expected'][key]-r['actual'][key]) for r in rows)
        scores[key]=dict(tp=tp,fp=fp,fn=fn,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None)
    return dict(fixtures=len(rows),rows=rows,scores=scores,evidence_grounding=grounded/facts if facts else None,scope='Broader count holdout, not endpoint-pair topology accuracy; unsupported forms and misses are retained.')


def test_holdout_reports_misses_and_unknowns_without_relabelling():
    value=measure()
    assert value['fixtures']==6 and len({r['id'] for r in value['rows']})==6
    assert sum(r['expected']['node'] for r in value['rows'])==6
    assert value['evidence_grounding']==1
    assert all(set(r)=={'id','group','expected','actual','unknown'} for r in value['rows'])
    # No accuracy threshold is asserted for explicitly unsupported forms. Their
    # false negatives must be included in the delivered benchmark report.
