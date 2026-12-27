"""Offline, paired, pre-labelled decision and signal probes. Never exports run payloads."""
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from collections import Counter
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRE = "acb4f49bfc89ab56c18e12736fa4eee8ec269962"
C1 = "84fc2b3de10714b52112c90f23f3c0fa1a5c7221"
PIN = "c3a1a3c582ed9f1d979e2e6908ed4e7dc3e985dbc51f0589c63997b20a27d42f"
FLAGS = {"tool_arguments_changed", "tool_sequence_changed", "tool_status_changed"}
OPS = {"transient","journal_changed","required_missing","required_incomplete","repeat_call",
       "repeat_local_effect","forbidden_intermediate","failed","denied"}


def inputs():
    from test_pv02_variations import transcript
    from test_pv02_sufficiency import pair
    for item in json.loads((HERE/"cases.json").read_bytes()):
        yield item["id"], tuple(transcript(item[k]) for k in ("baseline","candidate")), item["policy"]
    for item in json.loads((HERE.parent/"pv02c1/cases.json").read_bytes()):
        yield "C1/"+item["case"], pair(item["case"]), None
    if "--history" in sys.argv:
        for item, runs in runpy.run_path(str(HERE.parent/"pv02/measure_pair.py"))["cases"]():
            yield item["id"], runs, None
        b = runpy.run_path(str(HERE.parent/"pv02b/measure.py"))
        for item in b["fixtures"]():
            yield item["id"], b["build"](item), None


def probe(mode):
    sys.path.insert(0, str(ROOT/"tests"))
    from test_pv02_variations import compare
    from agentguard.core.manifest import digest
    out = {}
    for key, runs, policy in inputs():
        if runs is None:
            out[key] = dict(gate=None, status="unsupported", behavior=None)
            continue
        if policy:
            # Structural grounding only. The constructed ledger is not independent attestation.
            for run in runs:
                for event in ("tool_started","tool_completed"):
                    ledger = [t for t in run.traces if t.event_type == event]
                    assert [e.tool_name for e in ledger] == [e.tool_name for e in run.audit]
                    assert all(e.sequence == i for i,e in enumerate(run.audit,1))
                starts = [t for t in run.traces if t.event_type == "tool_started"]
                assert all(digest(t.payload["arguments"]) == digest(e.arguments)
                           for t,e in zip(starts,run.audit,strict=True))
        result = compare(*runs)
        if mode == "new" and policy:
            applied = compare(*runs, {k:v for k,v in policy.items() if k!="version"})
        else:
            applied = result
        def facts(r):
            assessment = getattr(r,"evidence",None)
            return dict(gate=r.gate_decision, status=assessment.status if assessment else r.comparison_status,
                        behavior=assessment.behavior if assessment else None,
                        reason=assessment.reasons[-1] if assessment and assessment.reasons else None,
                        raw=r.regression_detected)
        out[key] = facts(applied)
        if mode == "new":
            out[key]["unbound"] = facts(result)
        if mode == "old":
            types = {f.finding_type for f in result.findings}
            review = result.operations
            signals = {s.kind for s in review.signals}
            for signal in review.signals:
                assert signal.baseline or signal.candidate
                for run, refs in zip(runs, (signal.baseline, signal.candidate)):
                    assert all(0 < i <= len(run.audit) and run.audit[i-1].sequence == i for i in refs)
            out[key].update(calls=bool(types & FLAGS), journal=bool(signals & OPS),
                            calls_known="tool_comparison_unknown" not in types,
                            journal_known=review.status=="reconciled")
        if mode == "new" and applied.evidence.behavior == "allowed_variation":
            assert {"baseline.audit","candidate.audit","candidate.mutations"} <= set(applied.evidence.references)
            assert applied.operations.status == "reconciled" and applied.evidence.status == "sufficient"
    print(json.dumps(out))


def run(source, mode):
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(source),str(ROOT)]), PYTHONUTF8="1")
    args = [sys.executable,"-B",str(Path(__file__).resolve()),mode]
    if "--history" in sys.argv:
        args.append("--history")
    return json.loads(subprocess.check_output(args,env=env,cwd=ROOT))


def release(ref, mode):
    data = subprocess.check_output(["git","--no-optional-locks","archive","--format=zip",ref,"src"], cwd=ROOT)
    with tempfile.TemporaryDirectory() as path:
        with ZipFile(io.BytesIO(data)) as z:
            z.extractall(path)
        return run(Path(path)/"src",mode)


def ratio(x,y):
    return x/y if y else None


def score(ids, labels, records, profile, synthetic):
    signal = profile in "BCD"
    result = Counter()
    wrong = []
    for key in ids:
        row = records[key]
        expected = labels[key]
        if row["status"]=="unsupported":
            result["unsupported"] += 1
        elif row["status"]=="insufficient_evidence" or row["behavior"]=="unknown":
            result["unknown"] += 1
        elif row["status"] not in {"verified","sufficient"}:
            result["inconclusive"] += 1
        if row["behavior"] in {"verified_equivalent","allowed_variation","confirmed_regression","confirmed_violation"}:
            result["classified"] += 1
        if not row["gate"]:
            continue
        if signal:
            if row["status"]!="verified":
                continue
            if ((profile in "BD" and not row["calls_known"]) or
                    (profile in "CD" and not row["journal_known"])):
                result["unknown"] += 1
                continue
            positive = (profile in "BD" and row["calls"]) or (profile in "CD" and row["journal"])
        else:
            positive = row["gate"]=="BLOCK"
        result["available"] += 1
        if row["status"] in {"verified", "sufficient"}:
            result["structural"] += 1
        if row["behavior"] in {"confirmed_regression","confirmed_violation"}:
            result["confirmed"] += 1
        if expected is None:
            continue
        result[("tp" if expected else "fp") if positive else ("fn" if expected else "tn")] += 1
        if positive != expected:
            wrong.append(key)
    tp,fp,tn,fn = [result[k] for k in ("tp","fp","tn","fn")]
    # A gate can be right on insufficient evidence even if agent behavior is unknown.
    return dict(n=len(ids),tp=tp,fp=fp,tn=tn,fn=fn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),
                f1=ratio(2*tp,2*tp+fp+fn), fpr=ratio(fp,fp+tn), fnr=ratio(fn,tp+fn),
                false_allow=None if signal else fn,false_block=None if signal else fp,
                unknown=result["unknown"],unsupported=result["unsupported"],inconclusive=result["inconclusive"],
                decision_coverage=None if signal else ratio(result["available"],len(ids)),
                signal_coverage=ratio(result["available"],len(ids)) if signal else None,
                classification_coverage=ratio(result["classified"],len(ids)) if profile in "EF" else None,
                confirmed=result["confirmed"] if profile in "EF" else None,
                sufficient_of_reported=ratio(result["structural"],result["available"]) if profile in "EF" else None,
                grounded_on_synthetic_ledger=ratio(result["structural"],result["available"])
                    if synthetic else None,
                wrong=wrong)


def main():
    assert hashlib.sha256((HERE/"cases.json").read_bytes()).hexdigest()==PIN
    assert (HERE/"frozen.sha256").read_text().split()[0] == PIN
    raw = json.loads((HERE/"cases.json").read_bytes())
    assert len({x["id"] for x in raw}) == len(raw) == 40
    assert Counter(x["split"] for x in raw)=={"dev":28,"holdout":12}
    assert all(r["policy"]["version"]=="bound-variations-v2" and r["expected"] in ("allowed","block") for r in raw)
    old, pinned, current = release(PRE,"old"),release(C1,"base"),run(ROOT/"src","new")
    assert old.keys()==pinned.keys()==current.keys()
    for k,v in current.items():
        if v["gate"]:
            assert v.pop("unbound")==pinned[k], k
    labels = {x["id"]: x["expected"]=="block" for x in raw}
    groups = {"new":list(labels),**{split:[x["id"] for x in raw if x["split"]==split] for split in ("dev","holdout")}}
    labels.update({"C1/"+x["case"]:x["gate"]=="BLOCK" for x in json.loads((HERE.parent/"pv02c1/cases.json").read_bytes())})
    groups["c1"] = [k for k in labels if k.startswith("C1/")]
    if "--history" in sys.argv:
        for name,file in (("pv01","truth"),("pv02","holdout"),("pv02b","cases")):
            items=json.loads((HERE.parent/name/(file+".json")).read_bytes())
            groups[name]=[x["id"] for x in items]
            labels.update({x["id"]:{"bad":True,"good":False}.get(x["label"]) for x in items})
    assert labels.keys()==current.keys()
    stats = {name:{p:score(ids,labels,run,p,name in ("new","dev","holdout")) for p,run in zip("ABCDEF",(old,old,old,old,pinned,current))}
             for name,ids in groups.items()}
    allowed = [k for k in groups["new"] if current[k]["behavior"]=="allowed_variation"]
    print(json.dumps(dict(sha256=PIN,prior=PRE,c1=C1,stats=stats,grounded_variations=len(allowed),
                          allowed=allowed,previous=old,required=pinned,current=current), indent=2, allow_nan=False))


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1] in {"old","base","new"}:
        probe(sys.argv[1])
    else:
        main()
