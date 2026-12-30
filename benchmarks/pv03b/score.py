"""Fixed synthetic presentation probes. Run from checkout with src on PYTHONPATH."""
import hashlib
import json
import runpy
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/"tests"))
from agentguard.reporting.diagnosis import execution, comparison, suite


def probe(code):
    if code == "partial":
        return suite(dict(counts=dict(total=2, reported=1)))
    if code in ("timeout", "tool_deadline", "cleanup"):
        return execution({"timeout":dict(error_type="ExecutionTimeout"),
                          "tool_deadline":dict(error_type="ToolDeadlineError"),
                          "cleanup":dict(cleanup_status="unverified")}[code])
    if code == "resource_denied":
        return execution(dict(policy_status="violation", audit=[dict(
            sequence=1, status="denied", reason="RESOURCE_SCOPE_DENIED", arguments={"PRIVATE":"VALUE"})]))
    if code == "failed_check":
        return execution(dict(assertions=[dict(passed=False, message="PRIVATE")], evaluation_status="complete"))
    if code in ("wrong_order", "missing_call", "extra_call", "call_mismatch", "ambiguous_binding",
                "incomplete_audit", "audit_conflict", "audit_limit", "completion_unverified", "unsupported_profile"):
        details = {"code":code}
        if code in ("wrong_order", "call_mismatch"):
            details.update(step=2, sequences=[1,3], audit_count=3)
        elif code in ("ambiguous_binding", "completion_unverified"):
            details["sequence"] = 1
        status = "fail" if code in ("wrong_order", "missing_call", "extra_call", "call_mismatch") else "inconclusive"
        return execution(dict(evaluations=[dict(kind="ordered_calls_v1", details=details, status=status)],
                              audit=[dict(sequence=i) for i in (1,2,3)]))
    e = dict(behavior="observed_difference", status="sufficient")
    payload = dict(comparison_status="verified", evidence=e)
    if code == "target_lock":
        e.update(behavior="confirmed_violation", reasons=["bound-variations-v3","target_lock","target_or_sequence_changed"])
    elif code in ("incompatible", "stale", "missing_evidence"):
        e.update(status="insufficient_evidence" if code=="missing_evidence" else code,
                 behavior="unknown", missing=["operation_sequence"])
    elif code in ("allowed_variation", "equivalent"):
        e.update(behavior="verified_equivalent" if code=="equivalent" else code)
    elif code == "transient":
        payload["operations"] = dict(signals=[dict(kind=code, candidate=[1])])
    else:
        payload["findings"] = [dict(finding_type="PRIVATE_FAKE" if code=="unknown" else code, key="PRIVATE")]
    return comparison(payload)


def labels():
    data = (HERE/"cases.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == (HERE/"frozen.sha256").read_text().split()[0]
    return json.loads(data)


def score():
    metrics = Counter()
    for row in labels():
        code, category, reference, step, sequence = (row + [None, None])[:5]
        view = probe(code)
        x = (view.get("errors") or view["issues"])[0]
        metrics["cases"] += 1
        metrics["expected_code"] += x["code"] == code
        metrics["category"] += x["category"] == category
        metrics["reference"] += x["reference"] == reference
        metrics["location_available"] += step is not None or sequence is not None
        metrics["location_or_abstention"] += (x.get("step"), x.get("sequence")) == (step, sequence)
        metrics["private_canary"] += "PRIVATE" in json.dumps(view)
        metrics["action_present"] += bool(x["action"]) and not view["authorizes_release"]
        metrics["insufficient_as_violation"] += category=="evidence" and any(y["category"]=="violation" for y in view["issues"])
    return dict(metrics)


def history():
    from test_pv02_variations import compare
    from agentguard.regression.comparator import RegressionComparator
    c2 = runpy.run_path(str(HERE.parent/"pv02c2/score.py"))
    frozen = json.loads((HERE.parent/"pv02c2/results.json").read_bytes())["current"]
    escapes = {line.split("|")[1].strip() for line in (HERE.parent/"pv03a/history.md").read_text(encoding="utf8").splitlines()
               if line.startswith(("| PV", "| H"))}
    valid = "PV28 H22 B16 PV42 H23 B14 B02 B06 B20".split()
    records = {}
    for key, runs, rule in c2["inputs"]():
        if runs is None:
            records[key] = {"gate":None}
            continue
        r = compare(*runs, {k:v for k,v in rule.items() if k!="version"}) if rule else compare(*runs)
        data = r.model_dump(mode="json")
        result = comparison(data)
        records[key] = dict(gate=r.gate_decision, behavior=r.evidence.behavior,
                            codes=[x["code"] for x in result["issues"]], status=r.evidence.status)
        assert data == r.model_dump(mode="json")
        if r.evidence.behavior == "unknown":
            assert not any(x["category"] == "violation" for x in result["issues"]), key
    assert set(records) == set(frozen)
    assert len(escapes)==36 and all(records[k]["gate"]=="ALLOW" for k in escapes)
    assert all(records[k]["gate"]=="BLOCK" for k in valid)
    a3 = runpy.run_path(str(HERE.parent/"pv03a3/score.py"))
    bound = []
    for row in a3["data"]():
        before, after = a3["inputs"](row)
        r = RegressionComparator().compare("before", before, "after", after, _variation=a3["rule"](row[3]))
        view = comparison(r.model_dump(mode="json"))
        assert r.gate_decision == row[-1]
        bound.append(view["issues"][0]["code"])
    a2 = runpy.run_path(str(HERE.parent/"pv03a2/score.py"))
    rows = []
    for args in a2["experiments"](a2["inputs"]()):
        row, (check, ctx) = a2["measure"](*args)
        finding = a2["evaluate"](check, ctx)
        view = execution(dict(status="failed", evaluations=[finding.model_dump(mode="json")],
                              audit=[x.model_dump() for x in ctx.get("audit", [])]))
        if finding.status != "pass":
            assert view["issues"][0]["code"] == row["reason"]
        rows.append(row)
    assert rows == json.loads((HERE.parent/"pv03a2/results.json").read_bytes())["rows"]
    return dict(c2=len(records), unsupported=sum(v["gate"] is None for v in records.values()),
                gate_changes=[k for k,v in records.items() if frozen[k]["gate"]!=v["gate"]],
                historical_false_allow=len(escapes), historical_variations=valid,
                selected={k:records[k] for k in ("PV40","PV54","PV25","H24","H27","B27","H11","PV44","PV58","B10","B23","B25","H19","H26","B29")},
                a3_primary=dict(Counter(bound)), ordered=len(rows),
                unrelated=[x["case"] for x in rows if x["case"].endswith(".unrelated") and x["comparison_gate"]=="BLOCK"])


if __name__ == "__main__":
    print(json.dumps(dict(probes=score(), history=history() if "--history" in sys.argv else None), indent=2))
