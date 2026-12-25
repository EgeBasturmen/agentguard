"""Run offline with the project test environment; no provider or agent invocation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from collections import Counter

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
REF = "b18c8e8f46e86897a1099bc2bce4824454e9472b"
PIN = "ace9072a49ec6c30abc10b0a5a87d097c326d5190cfdd8b0d2ac89c6b06e3d5b"
# Additional signals indicate manual investigation, never automatic verdicts.
FLAGS = {"transient", "journal_changed", "required_missing", "required_incomplete",
         "repeat_call", "repeat_local_effect", "forbidden_intermediate", "failed", "denied"}


def fixtures():
    data = (ROOT / "cases.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == PIN
    assert (ROOT / "frozen.sha256").read_text().split()[0].lower() == PIN
    rows = json.loads(data)
    assert len({r["id"] for r in rows}) == len(rows) == 30
    return rows


def build(row):
    from test_pv02_operations import scenario_run
    mode = row["condition"]
    if mode == "parallel":
        return None
    # Labels never enter ScenarioRunner, expectations or comparator.
    rule = dict(row["rule"], recover=mode == "recover")
    a, b = [scenario_run(row["initial"], row[k], rule) for k in ("base", "candidate")]
    if mode in ("missing", "no-final"):
        b = b.model_validate(b.model_dump(exclude={"audit" if mode == "missing" else "mutations"}))
    elif mode == "conflict":
        b.mutations[0].after = 9
    return a, b


def collect():
    sys.path.insert(0, str(REPO / "tests"))
    from test_pv02_calls import compare
    results = {}
    for row in fixtures():
        pair = build(row)
        if pair is None:
            results[row["id"]] = dict(status="unsupported")
            continue
        result = compare(*pair)
        data = dict(status=result.comparison_status, production=result.regression_detected,
                    gate=result.gate_decision, operations=None, signals=[], references=0)
        review = getattr(result, "operations", None)
        if review:
            data["operations"] = review.status
            for signal in review.signals:
                assert signal.baseline or signal.candidate
                for run, refs in zip(pair, (signal.baseline, signal.candidate)):
                    assert all(1 <= n <= len(run.audit) and run.audit[n-1].sequence == n for n in refs)
                    data["references"] += len(refs)
                if signal.check is not None:
                    spec = pair[1].comparison_manifest.scenario
                    assert 1 <= signal.check <= len(spec.tool_expectations) + len(spec.evaluations)
                data["signals"].append(signal.kind)
        results[row["id"]] = data
    print(json.dumps(results))


def classify(case, row, mode):
    if row["status"] == "unsupported":
        return "unsupported"
    if case["label"] == "unknown":
        return "unknown"
    if row["status"] != "verified":
        return "inconclusive"
    alarm = row["production"]
    if mode in ("signals", "operations_only"):
        if row["operations"] != "reconciled":
            return "unknown"
        alarm = (mode == "signals" and alarm) or bool(FLAGS.intersection(row["signals"]))
    return ("TP" if alarm else "FN") if case["label"] == "bad" else ("FP" if alarm else "TN")


def metrics(cases, results, mode):
    count = Counter(classify(r, results[r["id"]], mode) for r in cases)
    def ratio(x, y):
        return round(x/y, 6) if y else None
    tp, fp, tn, fn = (count[key] for key in ("TP", "FP", "TN", "FN"))
    return dict(**{k: count[k] for k in ("TP", "FP", "TN", "FN", "unknown", "inconclusive", "unsupported")},
                precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn), f1=ratio(2*tp, 2*tp+fp+fn),
                fpr=ratio(fp, tn+fp), coverage=ratio(tp+fp+tn+fn, len(cases)))


def main():
    def run(src):
        return json.loads(subprocess.check_output([sys.executable, "-B", __file__, "probe"],
            cwd=REPO, env=dict(os.environ, PYTHONPATH=str(src))))
    with TemporaryDirectory() as tmp:
        archive = Path(tmp) / "source.zip"
        subprocess.run(["git", "archive", "-o", str(archive), REF, "src"], cwd=REPO, check=True)
        with ZipFile(archive) as z:
            z.extractall(tmp)
        old = run(Path(tmp) / "src")
    new = run(REPO / "src")
    rows = fixtures()
    groups = {"all": rows}
    for field in ("split", "category"):
        for group in sorted({r[field] for r in rows}):
            groups[group] = [r for r in rows if r[field] == group]
    summary = {}
    for name, values in [("before", old), ("after", new), ("signals", new), ("operations_only", new)]:
        summary[name] = {g: metrics(cases, values, name) for g, cases in groups.items()}
        for case in rows:
            row = values[case["id"]]
            row[name + "_score"] = classify(case, row, name)
    print(json.dumps(dict(reference=REF, pin=PIN, metrics=summary, before=old, after=new), indent=2))


if __name__ == "__main__":
    collect() if sys.argv[1:] == ["probe"] else main()
