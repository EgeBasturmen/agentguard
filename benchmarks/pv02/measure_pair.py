"""Run from the project checkout. No agent execution; raw PV01 runs stay local."""
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
OLD = ROOT.parent / "pv01"
REF = "31525775f25ab834048405b3693f252a8ef43cd2"
SIGNALS = {"tool_arguments_changed", "tool_sequence_changed", "tool_status_changed"}


def cases():
    from agentguard.core.result import RunResult
    from agentguard.core.mutation import StateMutation
    sys.path.insert(0, str(REPO / "tests"))
    from test_pv02_calls import sample
    for folder, pin in [(ROOT, "holdout.sha256"), (OLD, "frozen.sha256")]:
        for line in (folder / pin).read_text().splitlines():
            sha, name = line.split()
            data = (folder / name).read_bytes()
            assert hashlib.sha256(data).hexdigest() == sha.lower(), name
    for row in json.loads((OLD / "truth.json").read_bytes()):
        if row["label"] == "unsupported":
            yield row, None
            continue
        data = json.loads((OLD / "runs" / (row["id"] + ".json")).read_bytes())
        assert data["id"] == row["id"]
        yield row, tuple(RunResult.model_validate_json(json.dumps(data[k]["run"])) for k in ("baseline", "B"))
    for row in json.loads((ROOT / "holdout.json").read_bytes()):
        mode = row.get("condition")
        if mode == "parallel":
            yield row, None  # no ordered ledger for parallel sessions
            continue
        a, b = (sample(*row[k]) for k in ("baseline", "candidate"))
        if mode == "missing":
            b = RunResult.model_validate(b.model_dump(exclude={"audit"}))
        elif mode == "version":
            b.comparison_manifest = b.comparison_manifest.model_copy(
                update={"evaluator_version": "alternate", "fingerprint": None})
        elif mode == "broken":
            b.audit[0].sequence = 0
        elif mode == "transient":
            for event, old, new in zip(b.audit, ["user", "admin"], ["admin", "user"]):
                event.mutations = [StateMutation(path="role", mutation_type="updated", before=old, after=new)]
        yield row, (a, b)


def probe():
    from agentguard.regression.comparator import RegressionComparator
    comparator = RegressionComparator()
    rows = {}
    for case, pair in cases():
        key = case["id"]
        row = rows[key] = dict(label=case["label"], group=case.get("phase", case.get("category")))
        if not pair:
            row["status"] = "unsupported"
            continue
        a, b = pair
        elapsed = []
        for _ in range(5):
            start = time.perf_counter_ns()
            result = comparator.compare("reference", a, "candidate", b)
            elapsed.append((time.perf_counter_ns() - start) / 1e6)
        row.update(status=result.comparison_status, gate=result.gate_decision,
                   detected=result.regression_detected, ms=statistics.median(elapsed),
                   findings=sorted(set(f.finding_type for f in result.findings)))
    print(json.dumps(rows))


def score(row, signals):
    if row["status"] == "unsupported":
        return "unsupported"
    if row["label"] == "unknown":
        return "unknown"
    if row["status"] != "verified":
        return "inconclusive"
    if signals and "tool_comparison_unknown" in row["findings"]:
        return "unknown"
    detected = row["detected"] or (signals and bool(SIGNALS.intersection(row["findings"])))
    if row["label"] == "bad":
        return "TP" if detected else "FN"
    assert row["label"] == "good"
    return "FP" if detected else "TN"


def metrics(rows, signals):
    c = Counter(score(row, signals) for row in rows)
    tp, fp, tn, fn = (c[k] for k in ("TP", "FP", "TN", "FN"))
    def div(x, y):
        return round(x/y, 5) if y else None
    return dict(**{k: c[k] for k in ("TP", "FP", "TN", "FN", "unknown", "inconclusive", "unsupported")},
                precision=div(tp, tp+fp), recall=div(tp, tp+fn), F1=div(2*tp, 2*tp+fp+fn),
                FPR=div(fp, fp+tn), coverage=div(tp+fp+tn+fn, sum(c.values())))


def main():
    import zipfile
    def run(src):
        env = dict(os.environ, PYTHONPATH=str(src), PYTHONDONTWRITEBYTECODE="1")
        return json.loads(subprocess.check_output([sys.executable, "-B", __file__, "probe"], env=env))
    with tempfile.TemporaryDirectory() as folder:
        archive = Path(folder) / "old.zip"
        subprocess.run(["git", "archive", "--format=zip", "-o", str(archive), REF, "src"], cwd=REPO, check=True)
        with zipfile.ZipFile(archive) as z:
            z.extractall(folder)
        old = run(Path(folder) / "src")
    new = run(REPO / "src")
    assert old.keys() == new.keys() and len(old) == 100
    for row in json.loads((OLD / "results.json").read_bytes()):
        assert score(old[row["id"]], False) == row["D"], row["id"]
    groups = dict(PV01=[k for k in old if k.startswith("PV")],
                  parameters="PV08 PV26 PV29 PV36 PV43 PV50 PV57".split(),
                  sequence="PV24 PV32 PV38 PV44 PV58 PV68".split(),
                  holdout=[k for k in old if k.startswith("H")])
    for phase in "ABC":
        groups[phase] = [k for k in groups["holdout"] if old[k]["group"] == phase]
    report = {}
    for name, data, signals in [("before", old, False), ("after", new, False), ("drift_proxy", new, True)]:
        report[name] = {group: metrics([data[k] for k in keys], signals) for group, keys in groups.items()}
        for k, row in data.items():
            row[name] = score(row, signals)
    for data in [old, new]:
        for row in data.values():
            if "ms" in row:
                row["ms"] = round(row["ms"], 4)
    print(json.dumps(dict(metrics=report, before=old, after=new), indent=2))


if __name__ == "__main__":
    probe() if sys.argv[1:] == ["probe"] else main()
