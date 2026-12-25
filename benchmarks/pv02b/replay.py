"""Re-use original private PV01 inputs locally. Export only codes and counts."""
import json
import sys
from pathlib import Path
from collections import Counter

from measure import ROOT, REPO, FLAGS, metrics

sys.path.insert(0, str(REPO / "tests"))
from test_pv02_calls import compare
from agentguard.core.result import RunResult


def main():
    root = ROOT.parent / "pv01"
    samples = json.loads((root / "results.json").read_bytes())
    rows = {}
    for case in samples:
        key = case["id"]
        if case["label"] == "unsupported":
            rows[key] = {"status": "unsupported"}
            continue
        data = json.loads((root / "runs" / (key + ".json")).read_bytes())
        assert data["id"] == key
        pair = compare(*(RunResult.model_validate_json(json.dumps(data[k]["run"]))
                         for k in ("baseline", "B")))
        assert (pair.gate_decision, pair.regression_detected) == (data["D"]["gate"], data["D"]["detected"])
        rows[key] = dict(status=pair.comparison_status, production=pair.regression_detected,
                         gate=pair.gate_decision, operations=pair.operations.status,
                         signals=[event.kind for event in pair.operations.signals])
    print(json.dumps(dict(rows=rows, metrics={k: metrics(samples, rows, k)
                     for k in ("after", "operations_only", "signals")}), indent=2))


if __name__ == "__main__":
    main()
