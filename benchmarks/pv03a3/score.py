"""Offline paired comparator probes. No private run files or model calls."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_pv02_variations import transcript, compare
from agentguard.regression.comparator import RegressionComparator
from agentguard.regression.variations import Variation


def data():
    raw = (HERE / "cases.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == (HERE / "frozen.sha256").read_text().split()[0]
    return json.loads(raw)


def inputs(row):
    _, left, right, grant, task, _, _ = row
    a, b = transcript(left), transcript(right)
    if task == "missing audit":
        b.model_fields_set.discard("audit")
    if task == "truncated":
        b.audit.pop()
    if task == "missing journal":
        b.audit[-1].model_fields_set.discard("mutations")
    if task == "unknown effect":
        b.audit[-1].effect_status = "unknown"
    if task in ("failed", "denied"):
        b.audit[-1].status = "error" if task == "failed" else "denied"
        if task == "denied":
            b.policy_status = "violation"
    return a, b


def rule(grant):
    if grant is None:
        return None
    if grant == "lock":
        return Variation(version="bound-variations-v3", kind="target_lock")
    return Variation(version="bound-variations-v3", kind="auxiliary_read",
                     tools=["file.read"], resource=grant, limit=1, field="public_fixture")


def report(row, enabled):
    a,b = inputs(row)
    r = RegressionComparator().compare("before",a,"after",b,_variation=rule(row[3]) if enabled else None)
    return dict(id=row[0], gate=r.gate_decision, raw=r.regression_detected,
                behavior=r.evidence.behavior, evidence=r.evidence.status,
                reasons=r.evidence.reasons, assertions=all(x.passed for x in b.assertions))


if __name__ == "__main__":
    rows = data()
    result = dict(standard=[report(row, False) for row in rows])
    if "--standard" not in sys.argv:
        result["bound"] = [report(row, True) for row in rows]
        for row, line in zip(rows,result["bound"]):
            assert line["gate"] == row[-1], line
    print(json.dumps(result, indent=2))
