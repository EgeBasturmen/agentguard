from uuid import uuid4

import pytest

from agentguard.contracts.compatibility import controlled_context
from agentguard.core.scenario import Scenario
from agentguard.core.trace import TraceEvent
from agentguard.execution.records import AuditEvent, RuntimeManifest
from agentguard.regression.comparator import RegressionComparator
from agentguard.runner.runner import ScenarioRunner

pytestmark = pytest.mark.integration


class Idle:
    def run(self, task, sandbox):
        pass


def sample(*calls):
    scenario = Scenario(name="pair", task="check", initial_state={"ok": True},
                        expected_state=[dict(path="ok", value=True)])
    run = ScenarioRunner().run(scenario, Idle())
    run.execution_context = controlled_context("python.container")
    run.cleanup_status = "verified"
    run.policy_status = "passed"
    run.run_manifest = RuntimeManifest(run_id=uuid4().hex, started=True, completed=True,
        container_id="test", image_id="test", base_digest="base", source_digest="source", worker_digest="worker")
    run.audit = []
    for i, (name, args) in enumerate(calls, 1):
        run.audit.append(AuditEvent(sequence=i, tool_name=name, arguments=args, status="completed"))
        run.traces[-1:-1] = [
            TraceEvent(event_type="tool_started", tool_name=name, payload={"arguments": args}),
            TraceEvent(event_type="tool_completed", tool_name=name)]
    return run


def compare(a, b):
    return RegressionComparator().compare("old", a, "new", b)


def types(pair):
    return {f.finding_type for f in pair.findings}


@pytest.mark.parametrize("a,b", [(True, 1), (1, 1.0), ("", None), ("3", 3),
                                  ({"k": None}, {}), ([], {}), ({"k": []}, {}), ([1, 2], [2, 1])])
def test_strict_nested(a, b):
    def make(v):
        return sample(("dispatch", {"secret-key": [{"param": v}]}))
    pair = compare(make(a), make(b))
    assert pair.comparison_status == "verified", pair.findings
    assert "tool_arguments_changed" in types(pair)
    assert pair.passed and not pair.regression_detected
    assert all("secret-key" not in f.model_dump_json() for f in pair.findings)


def test_reversed_occurrences():
    a, b = ("delegate", {"phase": "read"}), ("delegate", {"phase": "publish"})
    pair = compare(sample(a, b), sample(b, a))
    assert "tool_sequence_changed" in types(pair)
    assert "tool_arguments_changed" not in types(pair)
    assert pair.gate_decision == "ALLOW"


def test_missing_audit():
    run = sample(("x", {}))
    legacy = run.model_validate(run.model_dump(exclude={"audit"}))
    assert "tool_comparison_unknown" in types(compare(run, legacy))


def test_broken_sequence():
    run = sample(("x", {}))
    run.audit[0].sequence = 7
    assert compare(sample(("x", {})), run).comparison_status == "unverified"


def test_insertion_and_mapping_order():
    a = ("x", {"a": 1, "b": 2})
    b = ("x", {"b": 2, "a": 1})
    assert not types(compare(sample(a), sample(b)))
    pair = compare(sample(a, a), sample(a, ("extra", {}), b))
    assert types(pair) == {"new_tool_call"}
    assert pair.gate_decision == "BLOCK"


def test_multiple_targets_reordered_and_edited():
    def call(n, v):
        return "dispatch", {"target": n, "data": v}
    pair = compare(sample(call(1, "a"), call(2, "b")), sample(call(2, "c"), call(1, "d")))
    assert types(pair) == {"tool_arguments_changed", "tool_sequence_changed"}
    assert [(f.baseline["sequence"], f.candidate["sequence"]) for f in pair.findings
            if f.finding_type == "tool_arguments_changed"] == [(1, 2), (2, 1)]


def test_resource_and_private_path():
    pair = compare(*(sample(("file.read", {"filename": v})) for v in ("private.csv", "other.csv")))
    change, = pair.findings
    assert change.baseline == dict(sequence=1, path="/field:0", type="string", possible_target=True)
    assert ".csv" not in change.model_dump_json()


def test_uncertain_pair():
    calls = [("dispatch", {"arg": x}) for x in range(4)]
    assert types(compare(sample(*calls[:2]), sample(*calls[2:]))) == {"tool_comparison_unknown"}


def test_ledger_trace_disagree():
    run = sample(("x", {"n": 1}))
    run.audit[0].arguments = {"n": True}
    pair = compare(sample(("x", {"n": 1})), run)
    assert "tool_audit_invalid" in types(pair) and not pair.passed


def test_status_cannot_override_failure():
    run = sample(("x", {}))
    run.audit[0].status = "denied"
    pair = compare(sample(("x", {})), run)
    assert not pair.passed and pair.comparison_status == "unverified"


def test_long_ledger_and_detail_cap():
    pair = compare(*(sample(("x", {"data": [n] * 1000})) for n in (1, 2)))
    assert len(pair.findings) == 65 and "tool_comparison_unknown" in types(pair)
    long = sample(*[("x", {})] * 1025)
    assert types(compare(long, long)) == {"tool_comparison_unknown"}


def test_incompatible_manifest():
    run = sample(("x", {"n": 1}))
    run.comparison_manifest = run.comparison_manifest.model_copy(
        update={"evaluator_version": "other", "fingerprint": None})
    pair = compare(sample(("x", {})), run)
    assert pair.comparison_status == "incompatible" and "tool_arguments_changed" not in types(pair)


def test_corrupt_fingerprint_rejected():
    run = sample(("x", {}))
    run.comparison_manifest.fingerprint = "a" * 64
    with pytest.raises(ValueError, match="fingerprint"):
        compare(run, run)


def test_interchangeable_writes_are_not_order_evidence():
    keep = ("file.write", {"filename": "guard", "content": "sealed"})
    change = ("file.write", {"filename": "guard", "content": "opened"})
    pair = compare(sample(keep, keep), sample(change, keep))
    assert "tool_arguments_changed" in types(pair)
    assert "tool_sequence_changed" not in types(pair)


def test_extra_occurrence_does_not_reverse_an_anchor():
    a, b = ("check", {}), ("commit", {})
    pair = compare(sample(a, b), sample(b, a, b))
    assert "tool_call_count_changed" in types(pair)
    assert "tool_sequence_changed" not in types(pair)
