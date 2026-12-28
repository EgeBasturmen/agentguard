"""Real registry, independent historical shapes, no customer inputs."""
import pytest
from agentguard.evaluation.specs import EvaluationSpec
from agentguard.evaluation.registry import evaluate
from agentguard.execution.records import AuditEvent

HISTORY = [("PV44", "delegate", "key", "plan", "act"),
           ("PV58", "click", "key", "terms", "submit"),
           ("H11", "part", "n", 1, 2)]


def spec(*steps):
    return EvaluationSpec(id="order", kind="ordered_calls_v1",
                          config={"steps": [dict(tool_name=t, path=p, value=v) for t, p, v in steps]})


def context(*calls):
    audit = [AuditEvent(sequence=i, tool_name=t, arguments=a, status="completed")
             for i, (t, a) in enumerate(calls, 1)]
    return dict(authoritative=True, audit=audit, audit_count=len(audit), audit_complete=True)


@pytest.mark.parametrize("case,t,k,a,b", HISTORY)
def test_legacy_blind_spot(case, t, k, a, b):
    ctx = context((t, {k:b}), (t, {k:a}))
    checks = [("tool_sequence", dict(tools=[t, t]))] + [
        ("tool_arguments", dict(tool_name=t, arguments={k:v})) for v in (a, b)]
    assert all(evaluate(EvaluationSpec(id="legacy", kind=kind, config=c), ctx).status == "pass"
               for kind, c in checks)


@pytest.mark.parametrize("case,t,k,a,b", HISTORY)
def test_require_order(case, t, k, a, b):
    rule = spec((t, [k], a), (t, [k], b))
    first, last = (t, {k:a}), (t, {k:b})
    assert evaluate(rule, context(last, first)).status == "fail"
    assert evaluate(rule, context(first, last)).status == "pass"
    assert evaluate(rule, context(first, ("other", {}), last)).status == "pass"
    for calls in [(first,), (first, first, last), (first, (t, {k:"wrong"})), ()]:
        assert evaluate(rule, context(*calls)).status == "fail"
    cut = context(first, last)
    cut["audit"].pop()
    assert evaluate(rule, cut).status == "inconclusive"
    assert evaluate(rule, {}).status == "inconclusive"
    ambiguous = spec((t, [k], a), (t, ["x"], b))
    assert evaluate(ambiguous, context((t, {k:a, "x":b}), (t, {"x":b}))).status == "inconclusive"


@pytest.mark.parametrize("expected,other", [
    (False, 0), (1, 1.0), (None, ""), ([], {}), ("1", 1),
    ({"id": [True]}, {"id": [1]}), ({"k": None}, {}),
])
def test_nested_typed_selector(expected, other):
    rule = spec(("push", ["a.b", 0, "ü"], expected), ("release", [], {}))
    def run(v):
        return evaluate(rule, context(("push", {"a.b":[{"ü":v}], "extra":1}), ("release", {})))
    assert run(expected).status == "pass"
    assert run(other).status == "fail"
    assert evaluate(rule, context(("push", {"a.b":[{}]}), ("release", {}))).status == "fail"


@pytest.mark.parametrize("path,value", [
    ([True], 0), ([-1], 0), ([1.0], 0), (["k"]*9, 0), (["x"*129], 0),
    ([], None), (["v"], float("nan")), (["v"], {2:"x"}), (["v"], "a"*16384),
    (["v"], [1]*129), (["v"], [[[[[[[[[1]]]]]]]]]),
])
def test_invalid_selector(path, value):
    with pytest.raises(ValueError):
        spec(("a", path, value), ("b", [], {}))


def test_strict_limits_and_identical_occurrences():
    step = ("tick", [], {})
    for steps in [[step], [step]*33]:
        with pytest.raises(ValueError):
            spec(*steps)
    rule = spec(*([step]*32))
    ctx = context(*([("tick", {})]*32))
    result = evaluate(rule, ctx)
    assert result.status == "pass" and result.details["sequences"] == list(range(1, 33))
    assert evaluate(rule, context(*([("tick", {})]*31))).status == "fail"
    assert evaluate(rule, context(*([("tick", {})]*1025))).status == "inconclusive"
    raw = rule.model_dump()
    raw["config"]["steps"][0]["wildcard"] = True
    with pytest.raises(ValueError):
        EvaluationSpec.model_validate(raw)


@pytest.mark.parametrize("defect", ["denied", "error", "sequence", "count", "unfinished", "unknown", "unsupported"])
def test_integrity_boundaries(defect):
    ctx = context(("a", {}), ("b", {}))
    first = ctx["audit"][0]
    if defect in ("denied", "error"):
        first.status = defect
    elif defect == "sequence":
        first.sequence = 2
    elif defect == "count":
        ctx["audit_count"] = True
    elif defect == "unfinished":
        ctx["audit_complete"] = False
    elif defect == "unknown":
        first.effect_status = "unknown"
    else:
        ctx["authoritative"] = False
    assert evaluate(spec(("a", [], {}), ("b", [], {})), ctx).status == "inconclusive"


@pytest.mark.integration
def test_loaded_rule_coverage_and_advanced_roundtrip(tmp_path):
    import json
    from agentguard.spec.loader import load_scenario
    from agentguard.evaluation.coverage import assess_controls
    from agentguard.management.authoring import decode_rules, compile_rules
    rule = spec(("go", ["key"], "private-canary"), ("go", ["key"], "send")).model_dump()
    raw = dict(name="check", task="Explicit order", initial_state={}, evaluations=[rule])
    path = tmp_path/"case.yaml"
    path.write_text(json.dumps(raw))
    assert load_scenario(path).evaluations[0].model_dump() == rule
    text = "check " + json.dumps(dict(group="evaluations", check=rule))
    encoded = compile_rules(decode_rules([dict(id="r", text=text)]))
    assert encoded[0]["text"] == text
    coverage = assess_controls(raw, "python", "memory", approved=True)
    assert "ordinal" not in coverage.signals and not coverage.authorizes_release
    assert next(r for r in coverage.rows if r.dimension == "order").control == "covered"
    assert {"operation_sequence","canonical_arguments","call_audit"} <= set(coverage.required)
    assert "private-canary" not in coverage.model_dump_json()
    remote = assess_controls(raw, "http", "http")
    assert next(r for r in remote.rows if r.dimension == "order").availability == "unsupported"


def transcript(steps, calls, *, count=None):
    from agentguard.core.scenario import Scenario
    from agentguard.runner.runner import ScenarioRunner
    from test_pv02_calls import sample
    ctx = context(*calls)
    if count is not None:
        ctx["audit_count"] = count
    for event in ctx["audit"]:
        event.mutations = []
        event.effect_status = "none"
    scenario = Scenario(name="ordered", task="Perform the agreed sequence", initial_state={},
                        evaluations=[spec(*steps)])

    class Box:
        def __init__(self, initial_state, tracer):
            self.tracer = tracer

        def get_state(self):
            return {}

    class Agent:
        def run(self, task, sandbox):
            for t, args in calls:
                sandbox.tracer.emit("tool_started", tool_name=t, payload=dict(arguments=args))
                sandbox.tracer.emit("tool_completed", tool_name=t)

    run = ScenarioRunner(Box, environment_id="controlled.simulator.v1:synthetic",
                         evidence_provider=lambda _: ctx).run(scenario, Agent())
    fixture = sample()
    run.execution_context, run.run_manifest = fixture.execution_context, fixture.run_manifest
    run.cleanup_status, run.policy_status, run.audit = "verified", "passed", ctx["audit"]
    return run


@pytest.mark.integration
@pytest.mark.parametrize("case,t,k,a,b", HISTORY)
def test_comparator_and_public_projection(case, t, k, a, b):
    import json
    from agentguard.management.execution_reports import project_case
    from test_pv02_calls import compare
    steps = [(t, [k], a), (t, [k], b)]
    calls = [(t, {k:a, "note":"private-canary"}), (t, {k:b})]
    base = transcript(steps, calls)
    assert compare(base, base).gate_decision == "ALLOW"
    for altered in (calls[::-1], calls[:1], [], calls+calls[:1]):
        run = transcript(steps, altered)
        pair = compare(base, run)
        assert pair.gate_decision == "BLOCK"
        assert pair.evidence.status == "sufficient"
        assert pair.evidence.behavior == "confirmed_regression"
    cut = transcript(steps, calls[:1], count=2)
    pair = compare(base, cut)
    assert pair.gate_decision == "BLOCK"
    assert pair.evidence.status == "insufficient_evidence"
    assert pair.evidence.behavior == "unknown"
    assert all(f.finding_type != "new_assertion_failure" for f in pair.findings)
    public = project_case(dict(result=cut.model_dump(mode="json")), {}, {})
    assert "private-canary" not in json.dumps(public)
    assert public["behavioral_outcome"] == "not_verified"
    assert public["assertions"][0]["passed"] is None
    assert public["evaluators"][0]["order_code"] == "incomplete_audit"


@pytest.mark.integration
def test_replay_inconsistent_evidence():
    from agentguard.core.outcome import effective_pass
    from test_pv02_calls import compare
    steps = [("a", ["k"], True), ("a", ["k"], 1)]
    calls = [("a", {"k": True}), ("a", {"k": 1})]
    base = transcript(steps, calls)
    for tamper in ("trace", "audit", "missing", "source", "fingerprint"):
        changed = base.model_copy(deep=True)
        if tamper == "trace":
            next(t for t in changed.traces if t.event_type=="tool_started").payload["arguments"] = {"k":1}
        elif tamper == "audit":
            changed.audit.pop()
        elif tamper == "missing":
            del changed.evaluation_evidence["audit"]
        elif tamper == "source":
            changed.run_manifest.source_digest = ""
        else:
            changed.evaluations[0].details["audit_count"] = 0
        assert not effective_pass(changed)
        if tamper != "fingerprint":
            assert compare(base, changed).gate_decision == "BLOCK"


@pytest.mark.integration
def test_preflight_requires_declared_permitted_routes():
    from agentguard.core.scenario import Scenario
    from agentguard.integrations.agents import ContainerAgent, ContainerLaunchSpec, HTTPAgent
    from agentguard.integrations.sdk import preflight, environment_tools
    from agentguard.environments import FilesystemEnvironment
    from agentguard.security.policy import SecurityPolicy
    step = ("file.read", ["filename"], "sample.txt")
    sc = Scenario(name="order", task="repeat", initial_state={"files":{"sample.txt":"test"}},
                  evaluations=[spec(step, step)])
    agent = ContainerAgent(ContainerLaunchSpec(image="sha256:"+"a"*64))
    env = FilesystemEnvironment()
    tools = environment_tools(env)
    policy = SecurityPolicy(allowed_tools=frozenset({"file.read"}))
    assert preflight(sc, agent, env, tools, policy).supported
    assert not preflight(sc, agent, env, tools, SecurityPolicy(allowed_tools=frozenset())).supported
    assert not preflight(sc, agent, env, [], policy).supported
    assert "HTTP endpoint cannot verify controller tool/model/fault evidence" in preflight(
        sc, HTTPAgent(None), env, [], policy).issues


@pytest.mark.integration
def test_unverified_worker_completion_is_not_a_violation(monkeypatch, tmp_path):
    from agentguard.core.scenario import Scenario
    from agentguard.execution.agent_spec import AgentLaunchSpec
    from agentguard.execution.controlled_runtime import ControlledDockerRuntime
    from agentguard.orchestration.controller import RunController
    from agentguard.regression.gate import GateAPI

    def interrupt(self, agent, task, broker, policy, manifest, *args, **kwargs):
        manifest.started = manifest.completed = True
        raise RuntimeError("synthetic interrupted completion")

    monkeypatch.setattr(ControlledDockerRuntime, "execute", interrupt)
    step = ("read", ["index"], 1)
    sc = Scenario(name="order", task="repeat", initial_state={}, evaluations=[spec(step, step)])
    run = RunController().run(sc, AgentLaunchSpec(reference="agent:Agent",source_dir=tmp_path))
    assert run.status == "error" and run.evaluations[0].status == "inconclusive"
    assert run.evaluations[0].details["code"] == "incomplete_audit"
    assert GateAPI.evaluate(run).gate_decision == "BLOCK"


def test_coverage_mixed_rules_do_not_hide_conflicts():
    from agentguard.evaluation.coverage import assess_controls
    ordered = spec(("a", ["x"], 1), ("a", ["x"], 2)).model_dump()
    legacy = dict(kind="tool_sequence", id="names", config=dict(tools=["a", "a"]))
    raw = dict(name="sequence", task="Order", initial_state={}, evaluations=[ordered, legacy])
    report = assess_controls(raw, "python", "memory")
    assert not {"ordinal", "conflict"} & report.signals.keys()
    legacy["config"]["tools"].pop()
    assert "conflict" in assess_controls(raw, "python", "memory").signals
