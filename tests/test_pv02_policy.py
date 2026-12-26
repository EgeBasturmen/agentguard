"""Real project, approved snapshot, loopback HTTP fixture and sealed SQLite jobs."""
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from agentguard.management.client import Client
from agentguard.management.http import running_server
from agentguard.management.store import AccessError, encode
from scripts.sprint1_verification_support import secure_fixture_directory
from test_s3_reports import observed_job

pytestmark = pytest.mark.integration


@pytest.fixture
def job(tmp_path):
    secure_fixture_directory(tmp_path)
    service, owner, project, item, report = observed_job(tmp_path)
    request = dict(baseline_job=item["id"], candidate_job=item["id"],
                   baseline_report=report, candidate_report=report)
    with service.db() as db:
        spec = json.loads(db.execute("SELECT spec FROM jobs WHERE id=?", (item["id"],)).fetchone()[0])
    return service, owner, project, spec, request


def suite(s, p, key):
    with s.db() as db:
        return json.loads(s._object(db, p, key, "suite")["payload"])


def test_http_binding_and_no_execution(job):
    s, o, p, spec, body = job
    with running_server(s) as url:
        client = Client(url, o)
        path = "/api/projects/" + p + "/compare"
        result = client.request(path, body)
        assert result["decision"]["gate_decision"] == "ALLOW"
        assert not result["decision"]["authorizes_release"]
        ctx = result["comparison_context"]
        assert ctx["policy_version"] == "evidence-required-v1"
        assert ctx["baseline"]["policy_digest"] == suite(s, p, spec["suite_id"])["comparison_policy"]["digest"]
        assert len(ctx["binding_digest"]) == 64
        assert result["findings"][0]["evidence"]["status"] == "sufficient"
        assert "signature" not in json.dumps(ctx) and "127.0.0.1" not in json.dumps(ctx)
        for key in ("policy", "profile", "required", "comparison_policy"):
            with pytest.raises(AccessError):
                client.request(path, dict(body, **{key: {}}))
    with s.db() as db:
        assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 1
    assert len(s.objects(o, p, "comparison")) == 1
    assert "comparison_policy" not in s.objects(o, p, "suite")[0]


@pytest.mark.parametrize("change", ["remove", "version", "digest", "signature", "replay", "extra"])
def test_no_policy_downgrade_or_replay(job, change):
    s, o, p, spec, body = job
    key = spec["suite_id"]
    payload = suite(s, p, key)
    if change == "remove":
        del payload["comparison_policy"]
    elif change == "replay":
        second = s.bind_agent_version(o, p, key, spec["connection_id"])
        payload["comparison_policy"] = suite(s, p, second["id"])["comparison_policy"]
    else:
        payload["comparison_policy"][change] = "legacy"
    with s.db() as db:
        db.execute("UPDATE objects SET payload=? WHERE id=?", (encode(payload), key))
    with pytest.raises(AccessError, match="COMPARISON_POLICY"):
        s.compare_reports(o, p, **body)
    assert not s.objects(o, p, "comparison")
    if change == "remove":
        assert s.suite_spec(o, p, key)["snapshot"] == spec["snapshot"]


def test_concurrent_immutable_bindings(job):
    s, o, p, spec, body = job
    old = suite(s, p, spec["suite_id"])
    def bind(_):
        return s.bind_agent_version(o, p, spec["suite_id"], spec["connection_id"])["id"]
    with ThreadPoolExecutor(2) as pool:
        keys = list(pool.map(bind, range(2)))
    assert len({suite(s, p, k)["comparison_policy"]["digest"] for k in [*keys, spec["suite_id"]]}) == 3
    assert suite(s, p, spec["suite_id"]) == old
    assert s.compare_reports(o, p, **body)["decision"]["gate_decision"] == "ALLOW"


def test_permissions_and_retention(job):
    s, o, p, spec, body = job
    s.add_member(o, p, "reader", "viewer")
    key = s.issue_key(o, p, "reader", ["project:read"])["token"]
    with pytest.raises(AccessError):
        s.bind_agent_version(key, p, spec["suite_id"], spec["connection_id"])
    with pytest.raises(AccessError):
        s.compare_reports(key, p, **body)
    other = s.create_project(o, "isolated")["id"]
    with pytest.raises(AccessError):
        s.compare_reports(o, other, **body)
    with s.db() as db:
        db.execute("UPDATE artifacts SET expires=0 WHERE project=?", (p,))
    with pytest.raises(AccessError, match="EVIDENCE_RETENTION_EXPIRED"):
        s.compare_reports(o, p, **body)
    assert not s.objects(o, p, "comparison")
