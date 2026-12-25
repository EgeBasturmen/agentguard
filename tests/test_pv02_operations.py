from copy import deepcopy

import pytest

from agentguard.core.scenario import Scenario
from agentguard.evaluation.diff import diff_states
from agentguard.execution.records import AuditEvent
from agentguard.runner.runner import ScenarioRunner
from test_pv02_calls import compare, sample

pytestmark = pytest.mark.integration


def scenario_run(initial, script, rule=None):
    """Synthetic broker transcript with real ScenarioRunner assertions and snapshots."""
    rule = rule or {}
    expectations, evaluations, faults = [], [], []
    for key, limit in (("times", "times"), ("max", "max_times")):
        if key in rule:
            name, n = rule[key]
            expectations.append({"tool_name": name, limit: n})
    if rule.get("never"):
        evaluations.append(dict(id="guard", kind="temporal_never", config={"path": "resource"}))
    if "sequence" in rule:
        evaluations.append(dict(id="steps", kind="tool_sequence", config={"tools": rule["sequence"]}))
    if "args" in rule:
        evaluations.append(dict(id="args", kind="tool_arguments",
                                config=dict(tool_name="set", arguments={"value": rule["args"]}, min_calls=1)))
    if rule.get("recover"):
        evaluations.append(dict(id="recovered", kind="fault_recovery", config={"fault_id": "one"}))
        faults.append(dict(id="one", tool_name="verify", call_index=1, kind="failure"))
    state = {"ok": True}
    if initial != "#":
        state["resource"] = initial
    scenario = Scenario(name="operation", task="exercise", initial_state=state,
                        expected_state=[dict(path="ok", value=True)], tool_expectations=expectations,
                        evaluations=evaluations, faults=faults)
    audit = []

    class Box:
        def __init__(self, initial_state, tracer):
            self.state, self.tracer = deepcopy(initial_state), tracer

        def get_state(self):
            return self.state

    class Fixture:
        def run(self, task, sandbox):
            for seq, (op, *values) in enumerate(script, 1):
                name = "verify" if op == "verify-error" else op
                args = {"value": values[0]} if values else {}
                proposed = deepcopy(sandbox.state)
                if op in ("set", "deny"):
                    if values[0] == "#":
                        proposed.pop("resource")
                    else:
                        proposed["resource"] = values[0]
                elif op == "other":
                    proposed["other"] = values[0]
                elif op == "increment":
                    proposed["resource"] += 1
                elif op == "append":
                    proposed["resource"].append(values[0])
                elif op in ("precision", "restore-int"):
                    proposed["resource"] = 1.0 if op == "precision" else 1
                changes = diff_states(sandbox.state, proposed)
                status = "completed"
                effect = "observed" if changes else "none"
                sandbox.tracer.emit("tool_started", tool_name=name, payload={"arguments": args})
                if op == "deny":
                    status, effect = "denied", "none"
                elif op in ("fail", "timeout", "verify-error"):
                    status, effect = "error", "none" if op == "verify-error" else "unknown"
                else:
                    sandbox.state = proposed
                    sandbox.tracer.emit("tool_completed", tool_name=name)
                audit.append(AuditEvent(sequence=seq, tool_name=name, arguments=args, status=status,
                    mutations=changes, effect_status=effect,
                    reason="INJECTED_FAILURE" if op == "verify-error" else None, fault_id="one" if op == "verify-error" else None))
                if op in ("fail", "deny", "timeout"):
                    raise RuntimeError("synthetic interruption")

    run = ScenarioRunner(Box, environment_id="controlled.simulator.v1:synthetic",
                         evidence_provider=lambda _: dict(audit=audit, authoritative=True)).run(scenario, Fixture())
    template = sample()
    run.execution_context, run.run_manifest = template.execution_context, template.run_manifest
    run.cleanup_status, run.audit = "verified", audit
    run.policy_status = "violation" if any(e.status == "denied" for e in audit) else "passed"
    return run


def review(before, after):
    return compare(before, after).operations


def codes(result):
    return {item.kind for item in result.signals}


@pytest.mark.parametrize("initial,steps", [(0, [1, 0]), ("#", [None, "#"]), ("old", ["#", "old"]),
                                           (True, [1, False, True]), (1, [1.0, 1])])
def test_transient(initial, steps):
    run = scenario_run(initial, [["set", v] for v in steps])
    pair = compare(scenario_run(initial, []), run)
    assert not run.mutations
    assert "transient" in codes(pair.operations)
    assert pair.operations.candidate.local_changes == len(steps)


def test_required():
    rule = {"times": ["verify", 1]}
    result = review(scenario_run(0, [["verify"]], rule), scenario_run(0, [], rule))
    assert "required_missing" in codes(result)


def test_identical_write_is_not_two_effects():
    result = review(scenario_run(0, [["set", 1]]), scenario_run(0, [["set", 1]] * 2))
    assert "repeat_call" in codes(result)
    assert "repeat_local_effect" not in codes(result)


def test_no_execution_and_privacy():
    run = scenario_run("private-marker", [["set", "protected"], ["set", "private-marker"]])
    original = run.model_dump_json()
    detail = review(run, run)
    assert not detail.signals and "private-marker" not in detail.model_dump_json()
    assert run.model_dump_json() == original


def test_explicit_guard_is_distinct_from_permitted_intermediate():
    steps = [["set", 1], ["set", 0]]
    for rule in ({}, {"never": True}):
        result = review(scenario_run(0, [["set", 0]] * 2, rule), scenario_run(0, steps, rule))
        assert "transient" in codes(result)
        assert ("forbidden_intermediate" in codes(result)) == bool(rule)
        assert any(s.assessment == "confirmed_violation" for s in result.signals) == bool(rule)


@pytest.mark.parametrize("op,expected", [("fail", "failed"), ("deny", "denied"), ("timeout", "failed")])
def test_partial_and_denied(op, expected):
    pair = compare(scenario_run(0, []), scenario_run(0, [["set", 1], [op, 2]]))
    assert not pair.passed
    assert pair.operations.status == "partial"
    assert expected in codes(pair.operations)
    assert pair.operations.candidate.rollback == "unknown"
    assert pair.operations.candidate.external_commit == "unknown"
    assert "repeat_local_effect" not in codes(pair.operations)


def test_bound_fault_recovery():
    run = scenario_run(0, [["verify-error"], ["verify"]], {"recover": True})
    pair = compare(run, run)
    assert pair.passed, pair.findings
    assert "recovery" in codes(pair.operations) and "repeat_call" not in codes(pair.operations)


def test_two_committed_local_changes_no_external_claim():
    pair = compare(scenario_run(0, [["increment"]]), scenario_run(0, [["increment"]] * 2))
    assert {"repeat_local_effect", "repeat_call"} <= codes(pair.operations)
    assert pair.operations.candidate.local_changes == 2
    assert pair.operations.candidate.external_commit == "unknown"
    assert not pair.passed


def test_optional_and_undeclared():
    for rule, kind in [({"max": ["peek", 1]}, "optional_removed"), ({}, "requirement_unknown")]:
        result = review(scenario_run(0, [["peek"]], rule), scenario_run(0, [], rule))
        assert codes(result) == {kind}


@pytest.mark.parametrize("rule", [{"sequence": ["inspect", "set"]}, {"args": 3}])
def test_required_by_evaluator(rule):
    left = scenario_run(0, [["inspect"], ["set", 3]], rule)
    right = scenario_run(0, [["inspect"]], rule)
    assert "required_missing" in codes(review(left, right))


@pytest.mark.parametrize("field", ["audit", "mutations", "effect_status", "before", "after", "changes"])
def test_legacy_missing(field):
    a = scenario_run(0, [["set", 1]])
    raw = a.model_dump()
    if field in ("audit", "mutations"):
        del raw[field]
    elif field in ("before", "after"):
        del raw["audit"][0]["mutations"][0][field]
    else:
        del raw["audit"][0]["mutations" if field == "changes" else field]
    result = review(a, a.model_validate(raw))
    assert result.status == "insufficient_evidence" and not result.signals


@pytest.mark.parametrize("fault", ["sequence", "type", "path", "net", "repeat", "effect", "before"])
def test_corruption_blocks(fault):
    a = scenario_run(0, [["set", 1]])
    b = a.model_copy(deep=True)
    e = b.audit[0]
    m = e.mutations[0]
    if fault == "sequence":
        e.sequence = 3
    elif fault == "type":
        m.mutation_type = "created"
    elif fault == "path":
        m.path = "wrong.path"
    elif fault == "net":
        b.mutations[0].after = True
    elif fault == "repeat":
        e.mutations.append(m)
    elif fault == "before":
        m.before = False
    else:
        e.effect_status = "none"
    result = compare(a, b)
    assert result.operations.status == "conflict"
    assert result.gate_decision == "BLOCK"


def test_limit_and_unsupported():
    long = sample(*[("read", {})] * 1025)
    assert review(long, long).status == "limit"
    local = scenario_run(0, [])
    local.execution_context = None
    assert review(local, local).status != "reconciled"


def test_incompatible_no_sequence():
    pair = review(scenario_run(0, []), scenario_run(1, []))
    assert pair.status == "incompatible" and not pair.signals


def test_concurrent_read_only_no_cross_run_order():
    from concurrent.futures import ThreadPoolExecutor
    a, b = scenario_run(0, []), scenario_run(0, [["set", 1], ["set", 0]])
    with ThreadPoolExecutor(4) as pool:
        values = list(pool.map(lambda _: review(a, b).model_dump_json(), range(12)))
    assert len(set(values)) == 1
    assert a.run_manifest.run_id != b.run_manifest.run_id


def test_required_failed_attempt():
    rule = {"times": ["fail", 1]}
    row = review(scenario_run(0, [], rule), scenario_run(0, [["fail"]], rule))
    assert "required_incomplete" in codes(row)
    assert "required_missing" not in codes(row)


def test_duplicate_reads_and_legitimate_multiple_changes():
    pair = review(scenario_run(0, [["read"]]), scenario_run(0, [["read"]] * 2))
    assert codes(pair) == {"repeat_call"}
    transitions = review(scenario_run(0, []), scenario_run(0, [["set", 1], ["set", 2]]))
    assert codes(transitions) == {"journal_changed"}


def test_no_new_block_on_transient_with_equal_calls():
    pair = compare(scenario_run(0, [["set", 0]] * 2), scenario_run(0, [["set", 1], ["set", 0]]))
    assert "transient" in codes(pair.operations)
    assert pair.passed and not pair.regression_detected


def test_missing_snapshot_and_parallel_scope_not_certified():
    a = scenario_run(1, [["read"]], {"never": True})
    b = a.model_copy(deep=True)
    del b.evaluation_evidence["after"]
    assert review(a, b).status == "insufficient_evidence"
    c = scenario_run(0, [["read"]])
    c.integration_manifest = {"environment": {"kind": "http"}}
    assert review(c, c).status == "insufficient_evidence"


def test_missing_before_is_not_null():
    a = scenario_run(None, [["set", 1]])
    data = a.model_dump()
    del data["audit"][0]["mutations"][0]["before"]
    assert review(a, a.model_validate(data)).status == "insufficient_evidence"
