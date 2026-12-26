"""Additional, unscored lifecycle checks. Only loopback synthetic HTTP services."""
import json
from pathlib import Path
import sqlite3
import sys
import tempfile

import pytest

repo = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(repo / "tests"), str(repo)]
from agentguard.management.runner import execute_spec
from agentguard.management.store import AccessError
from phase3_service import Service
from scripts.sprint1_verification_support import secure_fixture_directory
from test_generated_execution import http_request
from test_phase7_workflow import setup_project
from test_phase7_queue import runner


def check(root, remote):
    secure_fixture_directory(root)
    s, o, p = setup_project(root)
    req = http_request(remote)
    runtime = req.runtime.model_dump(mode="json")
    first, second = [s.connect(o, p, name, runtime, artifact_digest=name * 64)["id"] for name in "ab"]
    batch = s.generate_cases(o, p, first, task=req.task, fixture=req.fixture,
                             rules=[r.model_dump() for r in req.rules])
    case, = (x for x in batch["cases"] if x["case"]["axis"] == "benign")
    case = s.case(o, p, case["id"])
    s.review_case(o, p, case["id"], decisions={k: "confirmed" for k in case["oracle_checks"]},
                  fixture=True, classification=True)
    s.approve_case(o, p, case["id"], case["case"]["fingerprint"])
    one = s.freeze_suite(o, p, "Controlled", [case["id"]])["id"]
    two = s.bind_agent_version(o, p, one, second)["id"]
    token = runner(s, o, p)["runner_token"]
    pair = {}
    for side, suite in [("baseline", one), ("candidate", two)]:
        job = s.enqueue(o, p, suite, side)
        claim = s.claim(token)
        assert job["id"] == claim["id"]
        report = execute_spec(claim["spec"], root, allow_external=True)
        s.finish(token, job["id"], claim["lease"], report)
        pair[side + "_job"] = job["id"]
        pair[side + "_report"] = report

    with s.db() as db:
        db.execute("""CREATE TRIGGER interrupt_publication BEFORE INSERT ON audit
                      WHEN NEW.action='run.compare' BEGIN SELECT RAISE(ABORT,'rollback'); END""")
    with pytest.raises(sqlite3.IntegrityError, match="rollback"):
        s.compare_reports(o, p, **pair)
    assert not s.objects(o, p, "comparison")
    with s.db() as db:
        db.execute("DROP TRIGGER interrupt_publication")
    result = s.compare_reports(o, p, **pair)
    assert result["decision"]["gate_decision"] == "ALLOW"
    ctx = result["comparison_context"]
    assert ctx["baseline"]["source_digest"] != ctx["candidate"]["source_digest"]
    reverse = {key.replace("baseline", "candidate") if key.startswith("baseline")
               else key.replace("candidate", "baseline"): value for key, value in pair.items()}
    assert s.compare_reports(o, p, **reverse)["comparison_context"]["binding_digest"] != ctx["binding_digest"]
    s.add_member(o, p, "local-reviewer", "reviewer")
    key = s.issue_key(o, p, "local-reviewer", ["run:write", "artifact:read"])
    s.revoke_key(o, p, key["key_id"])
    with pytest.raises(AccessError):
        s.compare_reports(key["token"], p, **pair)
    s.retire_case(o, p, case["id"])
    with pytest.raises(AccessError, match="COMPARISON_REVISION_STALE"):
        s.compare_reports(o, p, **pair)
    with s.db() as db:
        assert db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 2
        assert db.execute("SELECT COUNT(*) FROM audit WHERE action='run.compare'").fetchone()[0] == 2
    assert len(s.objects(o, p, "comparison")) == 2
    print(json.dumps(dict(rollback=True, distinct_sources=True, ordered_binding=True,
                          revoked_rejected=True, retired_rejected=True, jobs=2, publications=2)))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as td, Service() as service:
        check(Path(td), service)
