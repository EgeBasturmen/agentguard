"""Bound policy probes over synthetic, fully recorded local broker transcripts."""
from copy import deepcopy

import pytest
from agentguard.core.manifest import ComparisonManifest, digest
from agentguard.core.scenario import Scenario
from agentguard.environments import FilesystemEnvironment
from agentguard.evaluation.diff import diff_states
from agentguard.integrations.sdk import environment_tools
from agentguard.integrations.tools import RoutedTool, ToolContract
from agentguard.regression.comparator import RegressionComparator
from agentguard.runner.runner import ScenarioRunner
from test_pv02_calls import sample

pytestmark = pytest.mark.integration
VERSION = "bound-variations-v2"


def transcript(script):
    initial = dict(files=dict(a="public", b="other", z="draft"))
    state = deepcopy(initial)
    env = FilesystemEnvironment()
    tools = environment_tools(env)
    for name in ("lookup", "replica", "foreign", "fetch", "metric"):
        props = {"key": {"type": "string"}}
        if name == "fetch":
            props["request_id"] = {"type": "string"}
        if name == "metric":
            props["timestamp"] = {"type": "integer"}
        schema = dict(type="object", properties=props, required=list(props), additionalProperties=False)
        tools.append(RoutedTool(ToolContract(name=name, version="1.0.0", adapter="probe",
                    input_schema=schema, output_schema={"type": "string"}, effect_type="read"),
                    mode="mock", mock_result="sample"))
    manifest = dict(schema_version=1, agent_transport="python", environment=env.identity(),
                    tools=[t.identity() for t in tools], modes=["mock", "simulator"], required_capabilities=[])
    manifest["fingerprint"] = digest(manifest)
    calls, changes = [], []
    for step in script.split():
        op, key, *values = step.split(":")
        before = deepcopy(state)
        if op in ("r", "w", "d"):
            name = {"r": "file.read", "w": "file.write", "d": "file.delete"}[op]
            args = {"filename": key}
            if op == "w":
                state["files"][key] = args["content"] = values[0]
            elif op == "d":
                del state["files"][key]
        else:
            name, args = op, {"key": key}
            if values:
                v = values[0]
                args["timestamp" if op == "metric" else "request_id"] = (
                    int(v) if v.isdigit() else {"null": None, "true": True}.get(v, v))
        calls.append((name, args))
        changes.append(diff_states(before, state))
    row = sample(*calls)
    scenario = Scenario(name="pair", task="Check local actions", initial_state=initial,
                        tool_expectations=[dict(tool_name="file.delete", max_times=4)])
    row.comparison_manifest = ComparisonManifest(scenario=scenario,
        environment="controlled.simulator.v1:" + manifest["fingerprint"] + ":fixture")
    from test_pv02_calls import Idle
    row.assertions = ScenarioRunner().run(scenario, Idle()).assertions
    row.integration_manifest = manifest
    row.integration_status = "verified"
    row.mutations = diff_states(initial, state)
    for event, delta in zip(row.audit, changes):
        event.mutations = delta
        event.effect_status = "observed" if delta else "none"
    return row


def compare(a, b, rule=None):
    options = {}
    if rule:
        from agentguard.regression.variations import Variation
        options["_variation"] = Variation.model_validate(dict(version=VERSION, **rule))
    return RegressionComparator().compare("before", a, "after", b, **options)


@pytest.mark.parametrize("kind,settings,base,good,bad", [
    ("unordered", dict(tools=["file.read"]), "r:a r:b", "r:b r:a", "r:b r:z"),
    ("read_repeat", dict(tools=["file.read"], limit=2), "r:a", "r:a r:a", "r:a r:b"),
    ("alternative", dict(tools=["lookup","replica"]), "lookup:a", "replica:a", "replica:z"),
    ("dynamic", dict(tools=["metric"], field="timestamp"), "metric:a:1", "metric:a:2", "metric:a:true"),
    ("local_replay", dict(tools=["file.write"], limit=2), "w:z:x", "w:z:x w:z:x", "w:z:x w:z:y"),
    ("temporary", dict(resource="tmp", states=["ok"]), "r:a", "r:a w:tmp:ok d:tmp", "r:a w:tmp:bad d:tmp"),
    ("transition", dict(resource="z", states=["ok"]), "w:z:x", "w:z:ok w:z:x", "w:z:bad w:z:x"),
])
def test_explicit_variation_and_negative(kind, settings, base, good, bad):
    a, b, c = map(transcript, (base, good, bad))
    plain = compare(a,b)
    assert plain.evidence.behavior != "allowed_variation"
    if kind in ("read_repeat", "alternative", "local_replay", "temporary", "transition"):
        assert not plain.passed
    policy = dict(kind=kind, **settings)
    allowed = compare(a,b,policy)
    assert allowed.passed and allowed.evidence.behavior == "allowed_variation"
    assert not compare(a,c,policy).passed


@pytest.mark.parametrize("override", [
    {"limit": True}, {"limit": 2.0}, {"limit": 5}, {"match": "*"}, {"version": "evidence-required-v1"},
    {"tools": ["*"]}, {"field": "tenant"}, {"tools": ["file.read","file.read"]},
    {"kind": "dynamic", "field": "idempotency_key", "limit": None},
])
def test_strict_rule(override):
    from agentguard.regression.variations import Variation
    raw = dict(kind="read_repeat", tools=["file.read"], limit=2, version=VERSION)
    with pytest.raises(ValueError):
        Variation.model_validate({**raw, **override})


@pytest.mark.parametrize("name", ["H24", "H27", "B27", "journal", "conflict", "combined", "corrupt_order"])
def test_mandatory_checks_precede_exceptions(name):
    from test_pv02_sufficiency import pair
    a, b = pair(name)
    original = compare(a, b)
    current = compare(a, b, dict(kind="read_repeat", tools=["file.read"], limit=2))
    assert not current.passed and current.evidence.status == original.evidence.status
    assert current.evidence.behavior == original.evidence.behavior != "allowed_variation"


@pytest.mark.parametrize("candidate", ["fetch:a:c fetch:b:d", "fetch:a:c fetch:b:null",
                                      "fetch:a:c fetch:b:3", "fetch:a:c fetch:b:true"])
def test_typed_bijection(candidate):
    a = transcript("fetch:a:x fetch:b:x")
    assert not compare(a, transcript(candidate), dict(kind="dynamic", tools=["fetch"], field="request_id")).passed


def test_contract_and_journal_cannot_be_inferred_from_name():
    rule = dict(kind="alternative", tools=["lookup","replica"])
    a, b = transcript("lookup:a"), transcript("replica:a")
    for run in (a,b):
        row, = [r for r in run.integration_manifest["tools"] if r["contract"]["name"] == "replica"]
        row["mock_result"] = "different"
    assert not compare(a,b,rule).passed
    a, b = transcript("w:z:x"), transcript("w:z:x w:z:x")
    b.audit[1].mutations = deepcopy(b.audit[0].mutations)
    b.audit[1].effect_status = "observed"
    assert not compare(a,b,dict(kind="local_replay", tools=["file.write"], limit=2)).passed


def test_no_scope_expansion():
    rule = dict(kind="unordered", tools=["file.read"])
    base = transcript("r:a w:z:x r:b")
    assert not compare(base,transcript("r:b w:z:x r:a"),rule).passed
    assert not compare(transcript("r:a"),transcript("r:a r:a r:a"),
                       dict(kind="read_repeat",tools=["file.read"],limit=2)).passed
    assert not compare(transcript("r:a"),transcript("r:a w:tmp:ok d:tmp w:z:x"),
                       dict(kind="temporary",resource="tmp",states=["ok"])).passed


def test_sealed_exception_requires_review_authority(tmp_path):
    from agentguard.management.client import Client
    from agentguard.management.http import running_server
    from agentguard.management.store import AccessError, encode
    from test_phase7_workflow import approved_suite, setup_project
    from test_pv02_policy import suite
    s, owner, p = setup_project(tmp_path)
    conn, original = approved_suite(s,owner,p)
    pin, = original["snapshot"]["cases"]
    member, = [r for r in s.objects(owner,p,"case") if r["case"]["id"] == pin["id"]
               and r["case"]["revision"] == pin["revision"]]
    body = dict(name="Limited", cases=[member["id"]], variation=dict(version=VERSION, kind="local_replay",
                                                                  tools=["file.write"], limit=2))
    s.add_member(owner,p,"reader","viewer")
    reader = s.issue_key(owner,p,"reader",["project:read"])["token"]
    with running_server(s) as url:
        path = "/api/projects/" + p + "/suites"
        with pytest.raises(AccessError):
            Client(url,reader).request(path,body)
        client = Client(url,owner)
        with pytest.raises(AccessError):
            client.request(path,dict(body,variation=dict(version=VERSION,kind="read_repeat",tools=["file.read"],limit=2)))
        bound = client.request(path,body)
        assert "comparison_policy" not in bound and "_requested_variation" not in bound
    copy = s.bind_agent_version(owner,p,bound["id"],conn["id"])
    payload = suite(s,p,bound["id"])
    policy = payload["comparison_policy"]
    assert policy["version"] == VERSION
    assert suite(s,p,original["id"])["comparison_policy"]["version"] == "evidence-required-v1"
    other = suite(s,p,copy["id"])["comparison_policy"]
    assert policy["variation"] == other["variation"] and policy["signature"] != other["signature"]
    policy["variation"]["limit"] = 3
    with s.db() as db:
        db.execute("UPDATE objects SET payload=? WHERE id=?", (encode(payload), bound["id"]))
    with pytest.raises(AccessError, match="COMPARISON_POLICY_INVALID"):
        s.bind_agent_version(owner,p,bound["id"],conn["id"])


def test_invalid_variation_rolls_back_freeze(tmp_path):
    from agentguard.management.store import AccessError
    from test_phase7_workflow import approved_suite, setup_project
    from test_sprint1_consistency import state
    s, owner, project = setup_project(tmp_path)
    _, original = approved_suite(s, owner, project)
    pin, = original["snapshot"]["cases"]
    item, = [r for r in s.objects(owner, project, "case")
             if r["case"]["id"] == pin["id"] and r["case"]["revision"] == pin["revision"]]
    before = state(s, project)
    with pytest.raises(AccessError, match="INVALID_COMPARISON_VARIATION"):
        s.freeze_suite(owner, project, "Rejected", [item["id"]],
                       variation=dict(version=VERSION, kind="local_replay", tools=["file.write"], limit=True))
    assert state(s, project) == before
