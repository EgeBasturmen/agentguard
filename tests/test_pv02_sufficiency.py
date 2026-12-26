import pytest
from test_pv02_calls import compare, sample
from test_pv02_operations import scenario_run
from agentguard.regression.gate import GateAPI

pytestmark = pytest.mark.integration


def pair(case):
    def change(a, b, key):
        return a, b.model_validate(b.model_dump(exclude={key}))

    if case == "H27":
        return (sample(("sense", {"v": 1}), ("sense", {"v": 1})),
                sample(("sense", {"v": 2}), ("sense", {"v": 3})))
    if case == "H24":
        a = sample(("tag", {}))
        return change(a, a, "audit")
    if case in {"B27", "missing_trace", "read", "stale", "unsupported", "legacy_version"}:
        a = scenario_run(0, [["inspect"]])
        b = a.model_copy(deep=True)
        if case == "B27":
            return change(a, b, "audit")
        if case == "missing_trace":
            return change(a, b, "traces")
        if case == "stale":
            b.admission_status = "stale"
        if case == "unsupported":
            for r in (a, b):
                r.execution_context.capabilities.supports_tool_observation = False
        if case == "legacy_version":
            b.comparison_manifest = b.comparison_manifest.model_copy(
                update={"evaluator_version": "other", "fingerprint": None})
        return a, b
    if case == "empty":
        return sample(), sample()
    if case == "limit":
        a = sample(*[("read", {})] * 1025)
        return a, a
    if case == "repeated":
        return sample(("read", {}), ("read", {})), sample(("read", {}), ("read", {}))
    if case == "changed_manifest":
        return scenario_run(1, []), scenario_run(2, [])
    if case == "denied":
        return scenario_run(0, []), scenario_run(0, [["deny", 1]])
    if case in {"forbidden", "missing_snapshot"}:
        a = scenario_run(0, [["set", 0]], {"never": True})
        b = scenario_run(0, [["set", 1]], {"never": True})
        if case == "missing_snapshot":
            b = a.model_copy(deep=True)
            del b.evaluation_evidence["after"]
        return a, b
    if case == "combined":
        rule = {"times": ["verify", 1]}
        a, b = scenario_run(0, [["verify"]], rule), scenario_run(0, [], rule)
        return change(a, b, "mutations")
    a = scenario_run(0, [["set", 1]])
    b = a.model_copy(deep=True)
    if case == "journal":
        raw = b.model_dump()
        del raw["audit"][0]["mutations"]
        b = b.model_validate(raw)
    elif case == "missing_net":
        return change(a, b, "mutations")
    elif case == "conflict":
        b.mutations[0].after = 2
    elif case == "corrupt_order":
        b.audit[0].sequence = 5
    elif case == "wrong_binding":
        b.audit[0].arguments = {"value": True}
    elif case == "optional":
        return change(a, b, "model_evidence")
    elif case == "no_output":
        return change(a, b, "worker_output")
    else:
        assert case == "success"
    return a, b


@pytest.mark.parametrize("case", ["H24", "H27", "B27", "journal", "missing_net", "limit"])
def test_required_gap_blocks_without_agent_failure(case):
    result = compare(*pair(case))
    assert result.gate_decision == "BLOCK"
    assert not result.regression_detected
    assert GateAPI.evaluate(result).gate_decision == "BLOCK"
    assert result.evidence.status == "insufficient_evidence"
    assert result.evidence.behavior == "unknown"
    assert result.evidence.missing


@pytest.mark.parametrize("case", ["empty", "read", "success", "optional", "no_output", "repeated"])
def test_positive(case):
    result = compare(*pair(case))
    assert result.gate_decision == "ALLOW"
    assert result.evidence.status == "sufficient"
    assert result.evidence.behavior == "verified_equivalent"


@pytest.mark.parametrize("case,expected", [
    ("stale", "stale"), ("unsupported", "unsupported"), ("legacy_version", "incompatible"),
    ("wrong_binding", "integrity_conflict"), ("conflict", "integrity_conflict"),
    ("corrupt_order", "integrity_conflict"), ("changed_manifest", "incompatible"),
    ("missing_snapshot", "insufficient_evidence"), ("missing_trace", "insufficient_evidence")])
def test_diagnostics(case, expected):
    result = compare(*pair(case))
    assert result.evidence.status == expected
    assert result.evidence.behavior == "unknown"
    assert not result.passed


@pytest.mark.parametrize("case", ["combined", "forbidden", "denied"])
def test_independent_violation(case):
    result = compare(*pair(case))
    assert not result.passed
    assert result.evidence.behavior in {"confirmed_violation", "confirmed_regression"}
    if case == "combined":
        assert result.evidence.missing == ["final_snapshot"]


def test_report_roundtrip_cannot_create_a_ledger():
    from agentguard.reporting.comparison import compare_reports
    from agentguard.reporting.models import RunReport, validate_report
    complete = sample()
    raw = RunReport.from_result(complete, "example").model_dump(mode="json")
    del raw["result"]["audit"]
    parsed = validate_report(raw)
    for value in (raw, parsed, parsed.model_dump(mode="json"), RunReport.from_result(parsed.result, "copy")):
        assert not compare_reports(value, value).passed


def test_policy_is_strict_and_no_extra_fields():
    from pydantic import ValidationError
    from agentguard.regression.sufficiency import ComparisonPolicy
    policy = compare(*pair("empty")).evidence.policy
    for fields in (dict(version=True), dict(version="legacy"), dict(override=True)):
        with pytest.raises(ValidationError):
            ComparisonPolicy.model_validate({**policy.model_dump(), **fields})
