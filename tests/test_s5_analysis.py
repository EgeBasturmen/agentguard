"""Offline analysis acceptance. PYTEST_DONT_REWRITE"""
import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from test_s4_dashboard import discovery
from agentguard.management.store import AccessError
from agentguard.management.http import running_server
from agentguard.management.client import Client

pytestmark = pytest.mark.integration


@pytest.fixture
def context(discovery):
    service, owner, project, _, connection, receipt, _ = discovery
    revision = receipt["revision"]
    view = service.discovery_revision(owner, project, revision)
    ref = min(item["id"] for item in view["inventory"]["evidence"])
    return service, owner, project, dict(schema_version=1, request_key="a"*32,
        connection=connection, revision=revision, evidence_id=ref)


def step(key="b", role="analyst"):
    return dict(schema_version=1, call_key=key*32, role=role)


def test_http_offline_proposal(context):
    s, t, p, body = context
    with running_server(s) as url:
        client = Client(url, t)
        path = f"/api/projects/{p}/analyses"
        request = client.request(path, body)
        assert request == client.request(path, body)
        path += "/" + request["id"]
        result = client.request(path + "/calls", step())
        assert result == client.request(path + "/calls", step()) == client.request(path)
        assert result["calls"][0]["proposal"]["kind"] == "hypothesis"
        assert result["calls"][0]["proposal"]["evidence_digest"] == result["snapshot"]["evidence_digest"]
        assert result["behavioral_evidence"] is result["authorizes_release"] is False
        assert result["mode"] == "mock"
    with s.status_db() as db:
        assert not db.execute("SELECT 1 FROM jobs").fetchone()


@pytest.mark.parametrize("change", [
    {"schema_version": True}, {"schema_version": 1.0}, {"schema_version": 2},
    {"provider":"live"}, {"evidence_id":"absent"}, {"connection":"f"*32},
    {"revision":"0"*32}, {"observation":"a"*32}, {"manual":True},
])
def test_invalid_scope(context, change):
    s, t, p, body = context
    with pytest.raises(AccessError):
        s.request_analysis(t, p, body | change)


def test_budget_survives_new_instances(context):
    s, t, p, body = context
    a = s.request_analysis(t, p, body)["id"]
    s.analysis_call(t, p, a, step())
    second = s.analysis_call(t, p, a, step("c","critic"))
    assert len(second["calls"]) == 2
    with pytest.raises(AccessError, match="BUDGET"):
        s.analysis_call(t, p, a, step("d"))
    with pytest.raises(AccessError, match="REPLAY"):
        s.analysis_call(t, p, a, step(role="critic"))
    assert a != s.request_analysis(t, p, body | {"request_key":"f"*32})["id"]


def test_concurrent_reservation_cancellation_without_db_lock(context, monkeypatch):
    from threading import Event
    from agentguard.management import analysis
    s, t, p, body = context
    key = s.request_analysis(t, p, body)["id"]
    entered, release = Event(), Event()
    original = analysis.offline_call

    def wait(*args):
        entered.set()
        assert release.wait(30)
        return original(*args)

    monkeypatch.setattr(analysis, "offline_call", wait)
    with ThreadPoolExecutor(1) as pool:
        pending = pool.submit(s.analysis_call, t, p, key, step())
        try:
            assert entered.wait(30)
            duplicate = s.analysis_call(t, p, key, step())
            assert duplicate["calls"][0]["usage"] is None
            with pytest.raises(AccessError, match="USAGE_UNKNOWN"):
                s.analysis_call(t, p, key, step("c"))
            assert s.cancel_analysis(t, p, key)["state"] == "cancelled"
        finally:
            release.set()
        with pytest.raises(AccessError, match="SETTLEMENT_REJECTED"):
            pending.result()
    assert s.analysis(t, p, key)["charged"] == dict(calls=1,tokens=1024,cost_micro_usd=2500)


@pytest.mark.parametrize("stage", ["reserve","settle"])
def test_atomic_audit_rollback(context, monkeypatch, stage):
    s, t, p, body = context
    key = s.request_analysis(t,p,body)["id"]
    event = s.event

    def fail(*args):
        event(*args)
        if args[-2].startswith("analysis."+stage+"."):
            raise RuntimeError("fault")

    monkeypatch.setattr(s,"event",fail)
    with pytest.raises(RuntimeError):
        s.analysis_call(t,p,key,step())
    calls = s.analysis(t,p,key)["calls"]
    if stage == "reserve":
        assert not calls
    else:
        assert len(calls) == 1 and calls[0]["usage"] is None
        assert "proposal" not in calls[0]


def test_process_exit_after_reservation(context):
    import subprocess
    import sys
    s,t,p,body = context
    key = s.request_analysis(t,p,body)["id"]
    code = """
import sys, os, json
from agentguard.management import analysis
from agentguard.management.service import ControlPlane
root,t,p,key,step = json.load(sys.stdin)
analysis.offline_call = lambda *args: os._exit(73)
ControlPlane(root).analysis_call(t,p,key,step)
"""
    child = subprocess.run([sys.executable,"-B","-c",code], capture_output=True, timeout=45,
        input=json.dumps([str(s.root),t,p,key,step()]).encode())
    assert child.returncode == 73
    restarted = type(s)(s.root)
    replay = restarted.analysis_call(t,p,key,step())
    assert replay["calls"][0]["usage"] is None
    assert replay["charged"]["cost_micro_usd"] == 2500
    with pytest.raises(AccessError, match="USAGE_UNKNOWN"):
        restarted.analysis_call(t,p,key,step("d"))


@pytest.mark.parametrize("tamper", ["forged", "rollback", "duplicate"])
def test_signed_head(context, tamper):
    s,t,p,body = context
    key = s.request_analysis(t,p,body)["id"]
    with s.status_db() as db:
        old = s._object(db,p,key)["payload"]
    s.analysis_call(t,p,key,step())
    if tamper == "forged":
        old = json.dumps(dict(json.loads(old),state="cancelled"))
    if tamper == "duplicate":
        old = '{"schema_version":1,'+old[1:]
    with s.db() as db:
        db.execute("UPDATE objects SET payload=? WHERE id=?",(old,key))
    with pytest.raises(AccessError, match="UNVERIFIED"):
        s.analysis(t,p,key)


def test_authorization(context):
    s,t,p,body = context
    s.add_member(t,p,"limited","analyst")
    with pytest.raises(AccessError):
        s.issue_key(t,p,"limited",["suite:review","analysis:write"])
    read = s.issue_key(t,p,"limited",["project:read"])["token"]
    with pytest.raises(AccessError):
        s.request_analysis(read,p,body)
    writer = s.issue_key(t,p,"limited",["project:read","analysis:write"])
    key = s.request_analysis(writer["token"],p,body)["id"]
    with pytest.raises(AccessError):
        s.analysis(t,p,key)
    other = s.create_workspace(t,"another","Another tenant")
    with pytest.raises(AccessError):
        s.analysis(other["token"],p,key)
    s.revoke_key(t,p,writer["key_id"])
    with pytest.raises(AccessError):
        s.analysis_call(writer["token"],p,key,step())


@pytest.mark.parametrize("field,value", [("max_tokens",1023),("max_cost_micro_usd",2499)])
def test_independent_ceiling(context,field,value):
    s,t,p,body = context
    key = s.request_analysis(t,p,body | {field:value})["id"]
    with pytest.raises(AccessError,match="BUDGET"):
        s.analysis_call(t,p,key,step())
    assert not s.analysis(t,p,key)["calls"]


def test_expiry_and_scope_replay(context,monkeypatch):
    s,t,p,body = context
    a = s.request_analysis(t,p,body)
    with pytest.raises(AccessError,match="REQUEST_REPLAY"):
        s.request_analysis(t,p,body | {"max_calls":1})
    monkeypatch.setattr(s,"clock",lambda:a["expires"])
    with pytest.raises(AccessError,match="CLOSED"):
        s.analysis_call(t,p,a["id"],step())


def test_source_drift(context):
    s,t,p,body = context
    key = s.request_analysis(t,p,body)["id"]
    with s.db() as db:
        row = json.loads(s._object(db,p,body["connection"])["payload"])
        row["artifact_digest"] = "0"*64
        db.execute("UPDATE objects SET payload=? WHERE id=?",(json.dumps(row),body["connection"]))
    with pytest.raises(AccessError,match="STALE"):
        s.analysis_call(t,p,key,step())


@pytest.mark.parametrize("bad", ["duplicate","scope","approval","manual","number","free_text"])
def test_gateway_response_cannot_grant_authority(context,monkeypatch,bad):
    from agentguard.model_gateway.gateway import ModelGateway
    s,t,p,body = context
    key = s.request_analysis(t,p,body)["id"]
    generate = ModelGateway.generate

    def inject(*args,**kwargs):
        raw = generate(*args,**kwargs)
        if bad == "duplicate":
            return '{"schema_version":1,'+raw[1:]
        change = dict(scope={"scope_digest":"0"*64}, approval={"authorizes_release":True},
                      manual={"origin":"manual"}, number={"schema_version":1.0},
                      free_text={"text":"PRIVATE_CANARY"})
        return json.dumps(json.loads(raw) | change[bad])

    monkeypatch.setattr(ModelGateway,"generate",inject)
    with pytest.raises(AccessError,match="RESULT_UNVERIFIED"):
        s.analysis_call(t,p,key,step())
    result = s.analysis(t,p,key)
    assert "PRIVATE_CANARY" not in json.dumps(result)
    assert "proposal" not in result["calls"][0]
    assert result["calls"][0]["usage"] is None


def test_lost_response_is_not_another_call(context,monkeypatch):
    from agentguard.management import analysis
    s,t,p,body = context
    key = s.request_analysis(t,p,body)["id"]
    s.analysis_call(t,p,key,step())  # committed response discarded
    def forbidden(*args):
        raise AssertionError("duplicate provider invocation")
    monkeypatch.setattr(analysis,"offline_call",forbidden)
    result = type(s)(s.root).analysis_call(t,p,key,step())
    assert result["charged"]["calls"] == 1
    assert result["calls"][0]["status"] == "settled"


def test_revoked_during_call_cannot_publish(context,monkeypatch):
    from agentguard.management import analysis
    s,t,p,body = context
    s.add_member(t,p,"operator","analyst")
    who = s.issue_key(t,p,"operator",["project:read","analysis:write"])
    key = s.request_analysis(who["token"],p,body)["id"]
    original = analysis.offline_call
    def revoke(*args):
        result = original(*args)
        s.revoke_key(t,p,who["key_id"])
        return result
    monkeypatch.setattr(analysis,"offline_call",revoke)
    with pytest.raises(AccessError,match="UNAUTHENTICATED"):
        s.analysis_call(who["token"],p,key,step())
    with s.status_db() as db:
        call, = json.loads(s._object(db,p,key)["payload"])["calls"]
        assert call["usage"] is None and "proposal" not in call


def test_parallel_requests_create_one_record(context):
    s,t,p,body = context
    with ThreadPoolExecutor(2) as pool:
        first, second = pool.map(lambda _: s.request_analysis(t,p,body), range(2))
    assert first == second
    with s.status_db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE kind='analysis'").fetchone()[0] == 1
