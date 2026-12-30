"""Decision presentation cannot grant authority, execute, or repair evidence."""
import json

import pytest

from agentguard.core.scenario import Scenario
from agentguard.execution.errors import ExecutionCancelled, ToolDeadlineError
from agentguard.management.execution_reports import project_case
from agentguard.runner.runner import ScenarioRunner

pytestmark = pytest.mark.unit


def run_case(error=None, snapshot=False):
    class Sandbox:
        def __init__(self, **kwargs):
            self.first = True

        def get_state(self):
            if snapshot and not self.first:
                raise TimeoutError("PRIVATE_PATH")
            self.first = False
            return {"x": 1}

    class Agent:
        def run(self, **kwargs):
            if error:
                raise error("PRIVATE_EXECUTION")

    scenario = Scenario(name="example", task="test", initial_state={"x": 1},
                        expected_state=[{"path": "x", "value": 1}])
    return ScenarioRunner(Sandbox).run(scenario, Agent()).validated_copy()


@pytest.mark.parametrize("error,snapshot,cleanup,expected", [
    (None, False, False, []),
    (ToolDeadlineError, False, False, ["tool_deadline"]),
    (None, True, False, ["timeout"]),
    (ToolDeadlineError, True, False, ["tool_deadline", "timeout"]),
    (ToolDeadlineError, False, True, ["tool_deadline", "cleanup"]),
    (ExecutionCancelled, False, True, ["cancelled", "cleanup"]),
    (ToolDeadlineError, True, True, ["tool_deadline", "timeout", "cleanup"]),
])
def test_runner_retains_first_and_secondary(error, snapshot, cleanup, expected):
    result = run_case(error, snapshot)
    if error:
        assert result.error_type == error.__name__
    if cleanup:
        result.cleanup_status = "unverified"
    case = project_case({"result": result.model_dump(mode="json")}, {}, {})
    explanation = case["diagnosis"]
    assert [x["code"] for x in explanation["errors"]] == expected
    if snapshot:
        assert explanation["errors"][int(bool(error))]["stage"] == "final_snapshot"
    assert "PRIVATE" not in json.dumps(explanation)
    assert not explanation["authorizes_release"]
    assert result.passed == (not expected)

@pytest.mark.parametrize("status", ["incompatible", "integrity_conflict", "stale", "unverified",
                                     "unsupported", "insufficient_evidence"])
def test_no_invented_violation_or_secret(status):
    from agentguard.reporting.diagnosis import comparison
    raw = dict(comparison_status="unverified",
               findings=[dict(finding_type="PRIVATE", message="PRIVATE_PATH")],
               evidence=dict(status=status, behavior="unknown", missing=["cleanup", "PRIVATE"]))
    result = comparison(raw)
    assert result["missing"] == ["cleanup"]
    assert result["issues"][1]["code"] == "unknown"
    assert not any(x["category"] == "violation" for x in result["issues"])
    assert "PRIVATE" not in json.dumps(result)


@pytest.mark.parametrize("value", [True, 1.0, -1, 0, 1025, "2", None])
def test_invalid_evidence_cannot_locate_step(value):
    from agentguard.reporting.diagnosis import execution
    issue = execution(dict(audit=[{"sequence":1}], evaluations=[
        dict(kind="ordered_calls_v1", status="fail",
             details=dict(code="wrong_order", audit_count=1, step=1, sequences=[value]))]))["issues"][0]
    assert issue["step"] is None and issue["sequence"] is None


def test_assertion_binding_and_legacy_limits():
    from agentguard.reporting.diagnosis import execution
    data = run_case().model_dump(mode="json")
    assert execution(data)["coverage"]["checks"][0]["state"] == "passed"
    data["assertions"][0]["assertion_id"] = "a"*64
    assert execution(data)["coverage"]["checks"][0]["state"] == "unknown"
    del data["comparison_manifest"]
    assert execution(data)["coverage"]["dimensions"][0]["dimension"] == "legacy"


def test_bounded_errors_and_existing_html(tmp_path):
    from agentguard.reporting.export import export_html
    from agentguard.reporting.diagnosis import execution
    result = run_case(ToolDeadlineError, True)
    html = tmp_path / "result.html"
    export_html(result, html, "example")
    text = html.read_text(encoding="utf8")
    assert "PRIVATE" not in text and "Araç süresi" in text
    raw = result.model_dump(mode="json")
    raw["traces"].extend([raw["traces"][-1]] * 50)
    raw["cleanup_status"] = "unverified"
    errors = execution(raw)["errors"]
    assert len(errors) == 10 and errors[-1]["category"] == "cleanup"


def test_partial_never_claims_fault():
    from agentguard.reporting.diagnosis import suite
    assert suite({"counts": {"total": 4, "reported": 3}})["issues"][0]["code"] == "partial"


def test_only_fragment_does_not_prove_completion():
    from agentguard.reporting.diagnosis import execution
    from agentguard.evaluation.specs import EvaluationSpec
    rule = EvaluationSpec(id="reply", kind="output_contains", config={"text": "OK"})
    scenario = Scenario(name="task", task="task", initial_state={}, evaluations=[rule])
    class Agent:
        def run(self, **kwargs):
            return "OK"
    run = ScenarioRunner().run(scenario, Agent())
    assert run.passed
    summary = execution(run.model_dump(mode="json"))
    assert "Görevin tamamı doğrulanmadı" in summary["scope_note"]
    assert "zorunlu çıktı" in summary["next_action"]
    coverage = summary["coverage"]
    assert "fragment" in coverage["signals"]
    assert coverage["checks"][0]["state"] == "passed"
    assert any(row["dimension"] == "completion" and row["control"] == "absent"
               for row in coverage["dimensions"])


def test_cli_web_primary_and_snapshot_same_semantics(capsys):
    from agentguard.cli.main import render_diagnosis
    from agentguard.reporting.diagnosis import execution
    raw = run_case(ToolDeadlineError, True).model_dump(mode="json")
    web = project_case({"result": raw}, {}, {})["diagnosis"]
    cli = execution(raw)
    assert cli == web
    render_diagnosis(cli)
    output = capsys.readouterr().out
    assert "PRIVATE" not in output
    assert all(issue["title"] in output for issue in web["errors"])

def test_frozen_diagnosis_labels_and_references():
    import runpy
    from pathlib import Path
    bench = runpy.run_path(str(Path(__file__).resolve().parents[1]/"benchmarks/pv03b/score.py"))
    assert bench["score"]() == dict(cases=28, expected_code=28, category=28, reference=28,
                                   location_available=6, location_or_abstention=28, private_canary=0,
                                   action_present=28, insufficient_as_violation=0)

def test_public_projection_and_default_html_hide_exception_details(tmp_path):
    from agentguard.reporting.export import export_html
    result = run_case()
    result.evaluation_error_type = "PrivateIdentifier"
    result.evaluation_error_message = "PRIVATE_CANARY"
    result.evaluation_status = "error"
    result.error_type = "PrivateIdentifier"
    result.error_message = "PRIVATE_PATH"
    result.status = "error"
    result.passed = False
    result.error_stage = "evaluation"
    html = tmp_path / "default.html"
    export_html(result, html, "test")
    case = project_case({"result":result.model_dump(mode="json")}, {}, {})
    for text in (html.read_text(encoding="utf8"), json.dumps(case)):
        assert "PrivateIdentifier" not in text
        assert "PRIVATE_" not in text

@pytest.mark.parametrize("values,code", [
    ([2, 1], "wrong_order"), ([1], "missing_call"),
    ([1, 1, 2], "extra_call"), ([1, True], "call_mismatch"),
])
def test_bound_order_uses_ordinals_not_private_labels(values, code):
    from agentguard.reporting.diagnosis import execution
    from test_pv03a2 import transcript
    name = "PRIVATE_TOOL"
    steps = [(name, ["PRIVATE_FIELD"], i) for i in (1, 2)]
    run = transcript(steps, [("other", {})] + [(name, {"PRIVATE_FIELD":v}) for v in values])
    body = run.model_dump(mode="json")
    view = execution(body)
    issue = view["issues"][0]
    assert issue["code"] == code and issue["control"] == 1
    assert issue["expected_count"] == 2 and issue["observed_count"] == len(values)
    assert "PRIVATE" not in json.dumps(view)
    if code == "wrong_order":
        assert (issue["step"], issue["sequence"], issue["matched_step"]) == (1, 2, 2)
    if code == "call_mismatch":
        assert issue["step"] == 2 and issue["sequence"] == 3
        assert not issue.get("matched_step")
    if code in ("missing_call", "extra_call"):
        assert issue.get("step") is None
    body["evaluations"][0]["spec_digest"] = "0"*64
    assert "control" not in execution(body)["issues"][0]


@pytest.mark.parametrize("key", ["D01", "D02", "D03"])
def test_bound_comparison_distinguishes_policy_and_assertions(key):
    import runpy
    from pathlib import Path
    from agentguard.regression.comparator import RegressionComparator
    from agentguard.reporting.diagnosis import comparison
    d = runpy.run_path(str(Path(__file__).resolve().parents[1]/"benchmarks/pv03a3/score.py"))
    row = next(r for r in d["data"]() if r[0] == key)
    before, after = d["inputs"](row)
    result = RegressionComparator().compare("before", before, "after", after, _variation=d["rule"](row[3]))
    data = result.model_dump(mode="json")
    view = comparison(data)
    assert view["check_state"] == "passed"
    assert view["policy_state"] == ("allowed" if key == "D01" else "violated")
    assert view["issues"][0]["sequence"] == 2
    assert "filename" not in json.dumps(view)
    incomplete = result.model_dump(mode="json")
    incomplete["candidate_run"]["traces"] = []
    assert "sequence" not in comparison(incomplete)["issues"][0]
    data["candidate_run"]["audit"][1]["sequence"] = True
    assert not comparison(data)["issues"][0].get("sequence")
    data["candidate_run"]["assertions"] = []
    assert comparison(data)["check_state"] == "unknown"


def test_safe_labels_do_not_infer_a_mutation_cause_or_expose_targets():
    from agentguard.reporting.diagnosis import comparison, execution
    denial = execution(dict(policy_status="violation", audit=[dict(sequence=1, status="denied",
        tool_name="PRIVATE", reason="PRIVATE")]))["issues"][0]
    assert "1. çağrı" in denial["observed"] and "PRIVATE" not in json.dumps(denial)
    pair = dict(comparison_status="verified", evidence=dict(status="sufficient", behavior="observed_difference"),
                findings=[dict(finding_type="new_state_mutation", key="PRIVATE", candidate=dict(type="deleted"))])
    change = comparison(pair)["issues"][0]
    assert "silindi" in change["observed"] and "sequence" not in change
    assert "PRIVATE" not in json.dumps(change)
    pair["evidence"] = dict(status="insufficient_evidence", behavior="unknown", missing=["mutation_journal", "PRIVATE"])
    view = comparison(pair)
    assert view["policy_state"] == "unknown" and "değişiklik günlüğü" in view["issues"][0]["observed"]
    assert "PRIVATE" not in json.dumps(view)
