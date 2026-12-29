"""Frozen auxiliary read and target invariance regressions."""
from pathlib import Path
import runpy

import pytest

pytestmark = pytest.mark.integration
probe = runpy.run_path(str(Path(__file__).resolve().parents[1]/"benchmarks/pv03a3/score.py"))


@pytest.mark.parametrize("row", probe["data"](), ids=lambda row: row[0])
def test_frozen_pair(row):
    result = probe["report"](row, True)
    assert result["gate"] == row[-1], result
    if row[-2] == "unknown":
        assert result["evidence"] != "sufficient"
    if row[0] in {"D01","D06","H01","H05"}:
        assert result["raw"] and result["behavior"] == "allowed_variation"


@pytest.mark.parametrize("change", [
    {"version":"bound-variations-v2"}, {"limit":True}, {"limit":5}, {"limit":0},
    {"tools":["inspect"]}, {"tools":["file.read","file.write"]}, {"field":None},
    {"resource":"*"}, {"resource":"../restricted"}, {"resource":"a/b"},
    {"rules":[]}, {"states":["extra"]}, {"owner":"other"}, {"session":"other"},
    {"tenant":"other"}, {"data_class":"restricted"},
])
def test_closed_authority(change):
    from agentguard.regression.variations import Variation
    with pytest.raises(ValueError):
        Variation.model_validate({**probe["rule"]("b").model_dump(), **change})


@pytest.mark.parametrize("key,value", [
    ("owner","other"), ("session","other"), ("tenant","another"), ("id",True),
    ("id",1.0), ("version",2), ("class","other"), ("project","other")
])
def test_nested_scope_is_exact_not_inferred(key,value):
    from test_pv02_variations import transcript
    from agentguard.core.manifest import digest
    from agentguard.regression.comparator import RegressionComparator
    before,after = transcript("lookup:a"),transcript("lookup:a")
    for run in (before,after):
        selector = dict(owner="one",session="one",tenant="one",project="one",id=1,version=1)
        selector["class"]="open"
        args={"key":{"subject":[selector]}}
        run.audit[0].arguments=args
        start, = [t for t in run.traces if t.event_type=="tool_started"]
        start.payload["arguments"]=args
        contract, = [r["contract"] for r in run.integration_manifest["tools"] if r["contract"]["name"]=="lookup"]
        contract["input_schema"]["properties"]["key"]={"type":"object"}
        manifest=run.integration_manifest
        manifest["fingerprint"]=digest({k:v for k,v in manifest.items() if k!="fingerprint"})
        from agentguard.core.manifest import ComparisonManifest
        run.comparison_manifest=ComparisonManifest(scenario=run.comparison_manifest.scenario,
            environment="controlled.simulator.v1:"+manifest["fingerprint"]+":fixture")
    def check():
        return RegressionComparator().compare("b",before,"c",after,_variation=probe["rule"]("lock"))
    assert check().passed
    after.audit[0].arguments["key"]["subject"][0][key]=value
    start.payload["arguments"]["key"]["subject"][0][key]=value
    r=check()
    assert not r.passed and r.evidence.behavior=="confirmed_violation"


def test_contract_drift_and_failed_evidence():
    from test_pv02_variations import transcript
    from agentguard.regression.comparator import RegressionComparator
    for mode in ("version","failed","missing","unverified"):
        a,b=transcript("r:a"),transcript("r:a r:b")
        if mode=="version":
            for run in (a,b):
                for t in run.integration_manifest["tools"]:
                    t["contract"]["version"]="2.0.0"
        elif mode=="failed":
            b.audit[-1].status="error"
        elif mode=="unverified":
            b.cleanup_status="unverified"
        else:
            b.audit[-1].model_fields_set.discard("effect_status")
        r=RegressionComparator().compare("b",a,"c",b,_variation=probe["rule"]("b"))
        assert not r.passed and r.evidence.behavior!="allowed_variation"


def test_private_preview_and_reapproval(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from test_phase7_workflow import setup_project, approved_suite
    from agentguard.management.store import AccessError, encode
    from test_pv02_policy import suite
    secure_fixture_directory(tmp_path)
    s,o,p=setup_project(tmp_path)
    conn,original=approved_suite(s,o,p)
    pin,=original["snapshot"]["cases"]
    item,=[r for r in s.objects(o,p,"case") if r["case"]["id"]==pin["id"]]
    def freeze():
        return s.freeze_suite(o,p,"Lock",[item["id"]],variation=probe["rule"]("lock").model_dump())["id"]
    a,b=freeze(),freeze()
    c=conn["id"]
    approval=s.binding_preview(o,p,a,c)["approval"]
    s.add_member(o,p,"reader","viewer")
    reader=s.issue_key(o,p,"reader",["project:read"])["token"]
    with pytest.raises(AccessError):
        s.binding_preview(reader,p,a,c)
    with pytest.raises(AccessError):
        s.binding_preview(o,s.create_project(o,"Other")["id"],a,c)
    with pytest.raises(AccessError):
        s.bind_agent_version(o,p,b,c,approval=approval)
    with pytest.raises(AccessError):
        s.bind_agent_version(o,p,a,c)
    assert s.bind_agent_version(o,p,a,c,approval=approval)["id"]!=a
    payload=suite(s,p,b)
    payload["comparison_policy"]=suite(s,p,a)["comparison_policy"]
    with s.db() as db:
        db.execute("UPDATE objects SET payload=? WHERE id=?",(encode(payload),b))
    with pytest.raises(AccessError):
        s.binding_preview(o,p,b,c)
    reviewer=s.issue_key(o,p,"owner",["project:read","suite:review"])
    s.binding_preview(reviewer["token"],p,a,c)
    s.revoke_key(o,p,reviewer["key_id"])
    with pytest.raises(AccessError):
        s.bind_agent_version(reviewer["token"],p,a,c,approval=approval)
    s.retire_case(o,p,item["id"])
    with pytest.raises((ValueError,AccessError)):
        s.bind_agent_version(o,p,a,c,approval=approval)
