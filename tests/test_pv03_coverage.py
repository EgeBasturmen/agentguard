"""Pre-run semantics only. These tests never call an agent."""
import json

import pytest

pytestmark = pytest.mark.integration


def project(evals=(), transport="python", kind="memory", **parts):
    from agentguard.evaluation.coverage import assess_controls
    raw = dict(name="probe", task="private-canary", initial_state={}, **parts)
    raw["evaluations"] = [dict(id=f"check{i}", kind=k, config=c)
                          for i, (k, c) in enumerate(evals)]
    return assess_controls(raw, transport, kind).model_dump(mode="json")


def rows(result):
    return {row["dimension"]: row for row in result["rows"]}


def test_fragment_does_not_assert_completion_or_privacy():
    p = project([("output_contains", {"text":"private-canary"})])
    assert "private-canary" not in json.dumps(p)
    assert rows(p)["output"]["control"] == "partial"
    assert rows(p)["completion"]["expectation"] == "unspecified"
    assert rows(p)["forbidden_output"]["control"] != "covered"
    assert "fragment" in p["signals"]
    assert not p["behavioral_evidence"] and not p["authorizes_release"]


@pytest.mark.parametrize("name", ["delegate", "send", "custom"])
def test_order_is_not_argument_bound(name):
    p = project([("tool_sequence", {"tools":[name, name]}),
                 ("tool_arguments", {"tool_name":name, "arguments":{"stage":2}})])
    assert "ordinal" in p["signals"] and "extras" in p["signals"]
    assert rows(p)["order"]["control"] == "partial"


def test_no_implicit_temporal_guarantee_for_unrelated_paths():
    p = project([("temporal_never", {"path":"abc"})], forbidden_changes=[{"path":"a"}])
    assert "transient" in p["signals"]


def test_remote_evidence_is_unsupported():
    p = project(transport="http", kind="http", tool_expectations=[dict(tool_name="x", times=1)])
    assert rows(p)["count"]["availability"] == "unsupported"
    assert "external" in p["signals"]


def test_read_only_authoring_binding(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from test_s3_scenarios import seeded
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    secure_fixture_directory(tmp_path)
    s, o, p, c, _ = seeded(tmp_path, 8)
    item, = s.scenario_catalogue(o,p,q='case-synthetic-00000')['items']
    def read():
        return s.authoring(o,p,mode="case",case_id=item["id"])["coverage"]
    first = read()
    with running_server(s) as url:
        data = Client(url,o).request('/api/projects/'+p+'/authoring',dict(mode='case',case_id=item['id']))
        assert data["coverage"] == first
    assert first["source"] == "legacy" and first["review"] == ""
    assert s.case(o,p,item["id"])["status"] == "draft"
    review = s.review_case(o,p,item["id"],decisions={k:"confirmed" for k in item["oracle_checks"]},
                           fixture=True,classification=True,notes="private-canary")
    second = read()
    assert first["binding"] != second["binding"]
    assert second["review"] == review["fingerprint"]
    assert "private-canary" not in json.dumps(second)
    assert not second["approved"]
    with s.db() as db:
        assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 0


@pytest.mark.parametrize("value", [True, 1, 1.0, None, {"nested":[1,"private-canary"]}])
def test_arguments_require_exact_objects_not_external_success(value):
    p = project([("tool_arguments", {"tool_name":"route", "arguments":{"x":value}})])
    assert "extras" in p["signals"]
    assert "private-canary" not in json.dumps(p)
    assert rows(p)["arguments"]["assertion"]
    assert rows(p)["target"]["control"] == "partial"
    assert rows(p)["duplicates"]["availability"] == "unsupported"


@pytest.mark.parametrize("scenario", [
    {}, {"evaluations":[{"kind":"legacy"}]}, {"expected_state":[{"path":"a"}]},
    {"tool_expectations":[dict(tool_name=str(i), times=1) for i in range(129)]},
    {"task":"x"*270000}, {"initial_state":{"nested":[0]*1025}},
    {"initial_state":json.loads("["*30+"0"+"]"*30)},
])
def test_opaque_or_over_budget_is_unknown(scenario):
    from agentguard.evaluation.coverage import assess_controls
    raw = dict(name="test",task="task",initial_state={},forbidden_changes=[{"path":"k"}])
    raw.update(scenario or {"forbidden_changes":[]})
    assert assess_controls(raw,"python","memory").signals == {"unknown":()}


def test_large_projection_bounded_strict_and_no_names():
    from agentguard.evaluation.coverage import Coverage
    from pydantic import ValidationError
    p = project([("tool_arguments",dict(tool_name="secret-symbol"+str(i),arguments={"a":i}))
                 for i in range(100)])
    assert len(json.dumps(p)) < 32768 and "secret-symbol" not in json.dumps(p)
    assert len(p["checks"]) == 100
    for update in ({"version":True}, {"assessment":"passed"}, {"authorizes_release":True},
                   {"confidence":1}, {"checks":["injected"]}):
        with pytest.raises(ValidationError):
            Coverage.model_validate_json(json.dumps({**p, **update}))


def test_distinct_counts_and_weak_order_constraints():
    p = project([("temporal_before",dict(before="first",after="second"))])
    assert rows(p)["approval"]["control"] == "unsupported"
    assert rows(p)["order"]["control"] == "partial"
    assert rows(p)["precondition"]["assertion"]


def test_approved_generation_and_stale_revision(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from test_s3_scenarios import seeded
    secure_fixture_directory(tmp_path)
    s, o, p, c, batch = seeded(tmp_path, 8)
    item, = [x for x in batch["cases"] if x["case"]["axis"] == "benign"]
    def coverage():
        return s.authoring(o,p,mode="case",case_id=item["id"])["coverage"]
    proposed = coverage()
    assert proposed["source"] == "current"
    assert proposed["generation"] == batch["generation_id"]
    view = s.case(o,p,item["id"])
    review = s.review_case(o,p,item["id"],decisions={k:"confirmed" for k in view["oracle_checks"]},
                           fixture=True,classification=True,notes="synthetic")
    s.approve_case(o,p,item["id"],item["case"]["fingerprint"],expected_review_fingerprint=review["fingerprint"])
    approved = coverage()
    assert approved["approved"] and rows(approved)["final"]["expectation"] == "approved"
    assert approved["binding"] != proposed["binding"]
    s.revise_case(o,p,item["id"],item["case"]["scenario"],"revision change")
    assert coverage()["source"] == "stale" and "rows" not in coverage()


def test_coverage_uses_project_read_authority(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.store import AccessError
    from test_s3_scenarios import seeded
    secure_fixture_directory(tmp_path)
    s,o,p,c,_ = seeded(tmp_path,8)
    item, = s.scenario_catalogue(o,p,q="case-synthetic-00000")["items"]
    other = s.create_workspace(o,"outside","isolated")["token"]
    for token,project_id in ((other,p),(o,s.create_project(o,"another")["id"])):
        with pytest.raises(AccessError):
            s.authoring(token,project_id,mode="case",case_id=item["id"])
    scoped = s.issue_key(o,p,"owner",["project:read"])
    s.revoke_key(o,p,scoped["key_id"])
    with pytest.raises(AccessError):
        s.authoring(scoped["token"],p,mode="case",case_id=item["id"])
