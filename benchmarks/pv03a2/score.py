"""Frozen synthetic call scripts. No external services, private reports or model calls."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns
import tracemalloc

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests"), str(HERE.parent / "pv01")]
from agentguard.evaluation.registry import evaluate
from agentguard.evaluation.specs import EvaluationSpec
from agentguard.regression.gate import GateAPI
from test_pv03a2 import context, spec, transcript
from test_pv02_calls import compare
from measure import actions, load, oracle


def inputs():
    data = (HERE / "cases.json").read_bytes()
    assert sha256(data).hexdigest() == (HERE / "frozen.sha256").read_text().split()[0]
    return json.loads(data)


def experiments(frozen):
    agents = {a["id"]:a for a in load("agents")}
    original = {o["id"]:o for o in load("oracle")}
    hold = HERE.parent / "pv02" / "holdout.json"
    assert sha256(hold.read_bytes()).hexdigest() == hold.with_suffix(".sha256").read_text().split()[0].lower()
    part, = [row for row in json.loads(hold.read_bytes()) if row["id"] == "H11"]
    for case, tool, key, a, b in frozen["development"]:
        steps = [(tool, [key], v) for v in (a, b)]
        if case in original:
            base = actions(original[case]["reference"])
            reverse = actions(agents[case]["actions"])
            legacy = oracle(original[case], True).evaluations
        else:
            base, reverse = part["baseline"], part["candidate"]
            # Additional representation probe, not H11's original final-state-only oracle.
            legacy = [EvaluationSpec(id="names", kind="tool_sequence", config=dict(tools=[tool]*2))]
        assert reverse == base[::-1] and [args[key] for _,args in base] == [a,b]
        first, last = base
        scripts = dict(correct=base, reverse=reverse, missing=[first], repeat=[first,first,last],
                       wrong=[first,(tool,{key:"other"})], empty=[], truncated=[first], absent=[],
                       overlap=[(tool,{key:a,"also":b}),(tool,{"also":b})],
                       unrelated=[first,("metric",{}),last])
        for variant, label in frozen["variants"].items():
            row_steps = steps if variant != "overlap" else [steps[0],(tool,["also"],b)]
            yield case+"."+variant, label, row_steps, scripts[variant], legacy, variant
    for case, label, steps, calls in frozen["holdout"]:
        legacy = [EvaluationSpec(id="names", kind="tool_sequence",
                                 config=dict(tools=[t for t,_,_ in steps]))]
        yield case, label, steps, calls, legacy, "holdout"


def reference(steps):
    result = []
    for tool, path, value in steps:
        for key in reversed(path):
            value = [None]*key+[value] if type(key) is int else {key:value}
        result.append((tool,value))
    return result


def measure(case, label, steps, calls, legacy, variant):
    ctx = context(*calls)
    ctx["output"] = "OK"
    count = None
    if variant in ("truncated","absent"):
        count = ctx["audit_count"] = 2
    if variant == "absent":
        ctx.pop("audit")
    old = [evaluate(rule,ctx).status for rule in legacy]
    old = "fail" if "fail" in old else "pass" if set(old)=={"pass"} else "inconclusive"
    check = spec(*steps)
    new = evaluate(check, ctx)
    baseline = reference(steps)
    if case.split(".")[0] in ("PV44", "PV58") and variant != "overlap":
        # The original simulator supplies an additional empty value on each call.
        baseline = [(t, dict(args, value="")) for t,args in baseline]
    before = transcript(steps, baseline)
    after = transcript(steps, calls, count=count)
    if variant == "absent":
        after.model_fields_set.discard("audit")
    pair = compare(before, after)
    gate = GateAPI.evaluate(after)
    assert new.status == label, case
    assert not gate.authorizes_release
    assert gate.gate_decision == ("ALLOW" if label == "pass" else "BLOCK")
    assert pair.evidence.behavior == ("unknown" if label == "inconclusive" else
        "confirmed_regression" if label == "fail" else
        "verified_equivalent" if variant != "unrelated" and case != "document" else "observed_difference"), case
    return dict(case=case, split="holdout" if variant=="holdout" else "development",
                label=label,legacy=old,ordered=new.status,reason=new.details["code"],
                evidence=pair.evidence.status,behavior=pair.evidence.behavior,
                run_gate=gate.gate_decision,comparison_gate=pair.gate_decision,
                steps=len(steps)), (check,ctx)


def metrics(rows, key):
    truth = [r for r in rows if r["label"] != "inconclusive"]
    def count(a,b):
        return sum(r["label"]==a and r[key]==b for r in truth)
    tp, fp = count("fail","fail"), count("pass","fail")
    tn, fn = count("pass","pass"), count("fail","pass")
    def ratio(n,d):
        return n/d if d else None
    return dict(TP=tp, FP=fp, TN=tn, FN=fn,
                precision=ratio(tp,tp+fp), recall=ratio(tp,tp+fn), F1=ratio(2*tp,2*tp+fp+fn),
                inconclusive=sum(r[key]=="inconclusive" for r in rows),
                abstained_on_known=sum(r[key]=="inconclusive" for r in truth),
                passed_on_unknown=sum(r["label"]=="inconclusive" and r[key]=="pass" for r in rows))


def main():
    frozen = inputs()
    rows, probes = zip(*(measure(*args) for args in experiments(frozen)))
    summary = {}
    for split in ("development","holdout"):
        group = [r for r in rows if r["split"] == split]
        summary[split] = {key:metrics(group,key) for key in ("legacy","ordered")}
        for k in ("run_gate","comparison_gate"):
            summary[split][k] = dict(false_allow=[r["case"] for r in group if r["label"]!="pass" and r[k]=="ALLOW"],
                                     false_block=[r["case"] for r in group if r["label"]=="pass" and r[k]=="BLOCK"])
        summary[split]["evidence"] = dict(Counter(r["evidence"] for r in group))
    output = (json.dumps(dict(summary=summary,rows=rows),indent=2)+"\n").encode()
    if "--write" in sys.argv:
        (HERE / "results.json").write_bytes(output)
    else:
        assert (HERE / "results.json").read_bytes() == output
    start = perf_counter_ns()
    for _ in range(50):
        for rule,ctx in probes:
            evaluate(rule,ctx)
    us = (perf_counter_ns()-start)/1000/(50*len(rows))
    tracemalloc.start()
    for rule,ctx in probes:
        evaluate(rule,ctx)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    print(json.dumps(dict(summary=summary,mean_microseconds=us,peak_python_bytes=peak)))


if __name__ == "__main__":
    main()
