import pytest
pytestmark=pytest.mark.unit


def test_benchmark_scores_are_stratified_and_empty_denominators_unknown():
    from agentguard.discovery.benchmark import score
    rows=[dict(framework='generic',method='static',entity='tool',expected=['read','write'],actual=['read','extra']),
          dict(framework='blackbox',method='contract',entity='agent',expected=[],actual=[])]
    result=score(rows)
    assert result['groups'][0]['precision'] is None
    tool=next(r for r in result['groups'] if r['entity']=='tool')
    assert tool['precision']==0.5 and tool['recall']==0.5 and tool['false_positive']==1
    assert result['targets_measured'] is False


def test_benchmark_rejects_duplicate_ids_and_cannot_invent_ground_truth():
    from agentguard.discovery.benchmark import score
    with pytest.raises(ValueError):score([dict(framework='generic',method='static',entity='tool',expected=['x','x'],actual=['x'])])


def test_core_ground_truth_fixture_is_independent_and_versioned():
    import json
    from pathlib import Path
    raw=json.loads((Path(__file__).parent/'fixtures/discovery/core-v1.json').read_text())
    assert raw['schema_version']==1 and len(raw['cases'])==6
    assert len({r['id'] for r in raw['cases']})==6
    assert raw['algorithm_output_used_as_oracle'] is False
