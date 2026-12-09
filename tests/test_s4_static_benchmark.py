"""Frozen expected labels include known misses; unknowns stay in denominators."""
import json
from pathlib import Path
import pytest

pytestmark = pytest.mark.integration


def measure():
    from agentguard.discovery.static_python import analyze_files
    from agentguard.discovery.benchmark import score
    data=json.loads((Path(__file__).parent/'fixtures/s4_static_python_benchmark.json').read_text())
    rows=[];unknown=0;facts=0;grounded=0;unknown_by_framework={};labelled_unresolved=0
    for fixture in data['fixtures']:
        result=analyze_files({'agent.py':fixture['source'].encode()},reference='agent:main')
        actual=any(f['kind']=='construction' and f.get('framework')==fixture['framework'] for f in result['findings'])
        unresolved=any(g['reason']=='call_target_or_factory_unresolved' for g in result['coverage'])
        unknown+=unresolved
        unknown_by_framework[fixture['framework']]=unknown_by_framework.get(fixture['framework'],0)+int(unresolved)
        labelled_unresolved+=bool(fixture.get('unresolved'))
        facts+=len(result['findings'])
        grounded+=sum(bool(f.get('file_digest')) and f.get('line',0)>0 for f in result['findings'])
        rows.append(dict(framework=fixture['framework'],method='static',entity='construction',expected=[fixture['id']] if fixture['expected'] else [],actual=[fixture['id']] if actual else []))
    return dict(score=score(rows),fixtures=len(rows),unresolved=unknown,unknown_by_framework=unknown_by_framework,
                labelled_unresolved=labelled_unresolved,evidence_coverage=grounded/facts)


def test_independent_fixture_benchmark_counts_all_hand_labelled_expectations():
    result=measure()
    assert result['fixtures']==18 and result['unresolved']==5 and result['labelled_unresolved']==1
    groups=result['score']['groups']
    assert sum(g['true_positive'] for g in groups)==7
    assert sum(g['false_positive'] for g in groups)==0
    assert sum(g['false_negative'] for g in groups)==0
    assert result['evidence_coverage']==1
    assert next(g for g in groups if g['framework']=='openai_agents')['recall']==1
