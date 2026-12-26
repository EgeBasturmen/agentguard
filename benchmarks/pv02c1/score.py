"""Recheck the pinned pair set against the pre-change commit and local product."""
import hashlib
import io
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter

BASE = "acb4f49bfc89ab56c18e12736fa4eee8ec269962"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def run(source):
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(source), str(ROOT)]))
    return json.loads(subprocess.check_output(
        [sys.executable, "-B", str(HERE / "measure.py")], env=env, cwd=ROOT))


def matrix(labels, values):
    pairs = list(zip(labels, values, strict=True))
    counts = Counter(pairs)
    tp, fp, tn, fn = [counts[p] for p in ((True, True), (False, True), (False, False), (True, False))]
    def ratio(x, y):
        return x / y if y else None
    return dict(n=len(pairs), tp=tp, fp=fp, tn=tn, fn=fn, precision=ratio(tp, tp+fp),
                recall=ratio(tp, tp+fn), f1=ratio(2*tp, 2*tp+fp+fn))


def summarize(rows, runs):
    def keys(*labels):
        return [x["case"] for x in rows if not labels or x["expected"] in labels]
    cases = keys()
    blocks = [runs[k]["gate"] == "BLOCK" for k in cases]
    labeled = keys("violation", "equivalent")
    violations = keys("violation")
    labels = [k in violations for k in labeled]
    old = runs[cases[0]]["evidence"] is None
    known = ["confirmed_regression", "confirmed_violation", "verified_equivalent", "observed_difference"]
    confirmed = [k for k in cases if runs[k]["behavior"] in known[:2]]
    return dict(
        n=len(cases),
        gate_block=matrix([x["gate"] == "BLOCK" for x in rows], blocks),
        false_allow=[x["case"] for x in rows if x["gate"] == "BLOCK" and runs[x["case"]]["gate"] == "ALLOW"],
        false_block=[x["case"] for x in rows if x["gate"] == "ALLOW" and runs[x["case"]]["gate"] == "BLOCK"],
        gate_coverage=sum(runs[k]["gate"] in {"ALLOW", "BLOCK"} for k in cases)/len(cases),
        raw_regression=[k for k in cases if runs[k]["regression"]],
        raw_regression_on_labeled=matrix(labels, [runs[k]["regression"] for k in labeled]),
        confirmed_on_labeled=None if old else matrix(labels, [k in confirmed for k in labeled]),
        behavior_coverage=None if old else sum(runs[k]["behavior"] in known for k in cases)/len(cases),
        evidence=None if old else Counter(runs[k]["evidence"] for k in cases),
        behavior=None if old else Counter(runs[k]["behavior"] for k in cases),
        comparison_median_ms=statistics.median(runs[k]["ms"] for k in cases),
        max_peak_kib=max(runs[k]["peak_kib"] for k in cases))


def main():
    inputs = json.loads((HERE / "cases.json").read_bytes())
    assert len({x["case"] for x in inputs}) == len(inputs) == 24
    assert Counter(x["split"] for x in inputs) == {"dev": 12, "holdout": 12}
    archive = subprocess.check_output(
        ["git", "--no-optional-locks", "archive", "--format=zip", BASE, "src"], cwd=ROOT)
    with tempfile.TemporaryDirectory() as td:
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            z.extractall(td)
        before = run(Path(td) / "src")
    after = run(ROOT / "src")
    assert set(before) == set(after) == {x["case"] for x in inputs}
    out = dict(base=BASE, labels_sha256=hashlib.sha256((HERE / "cases.json").read_bytes()).hexdigest())
    for name, data in [("before", before), ("after", after)]:
        out[name] = dict(cases=data, overall=summarize(inputs, data))
        for split in ("dev", "holdout"):
            out[name][split] = summarize([x for x in inputs if x["split"] == split], data)
    print(json.dumps(out, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
