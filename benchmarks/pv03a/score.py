"""Projection only. Does not start any agent or use any private execution reports."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from collections import Counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
from agentguard.evaluation.coverage import assess_controls


def cases():
    raw = (HERE / "cases.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != (HERE / "frozen.sha256").read_text().split()[0]:
        raise ValueError("Fixture hash mismatch")
    return json.loads(raw)


def measure(items):
    records = []
    counts = Counter()
    for item in items:
        profile = item["profile"]
        view = assess_controls(item["supplied"], profile["transport"], profile["kind"])
        label = item["label"]
        expected, found = set(label["signals"]), set(view.signals)
        counts[("tp" if expected else "fp") if found else ("fn" if expected else "tn")] += 1
        counts["extra_signals"] += len(found - expected)
        counts["missed_signals"] += len(expected - found)
        counts["avoid_violations"] += len(found.intersection(label["avoid"]))
        counts["exact_sets"] += found == expected
        counts["hidden"] += bool(label["hidden"])
        counts["unknown_controls"] += any(r.control == "unknown" for r in view.rows)
        counts["unsupported_checks"] += any(r.assertion and r.availability == "unsupported" for r in view.rows)
        counts["unknown_support"] += any(r.assertion and r.availability == "unknown" for r in view.rows)
        counts["unsupported_boundaries"] += any(r.control == "unsupported" for r in view.rows)
        for row in view.rows:
            if row.assertion:
                counts["assertions"] += 1
                counts["grounded"] += bool(row.evidence and row.refs and all(
                    1 <= r <= len(view.checks) for r in row.refs))
        counts["signals"] += len(found)
        counts["referenced"] += sum(bool(refs) and all(1 <= r <= len(view.checks) for r in refs)
                                    for refs in view.signals.values())
        counts["false_assurance_flags"] += any(
            row.control == "covered" and row.dimension in
            {"completion","permission","approval","duplicates","external","target","isolation","source_version"}
            for row in view.rows)
        counts["check_kinds"] += len(view.checks)
        counts["matched_kinds"] += sum(a == b for a,b in zip(view.checks, (
            ["expected"] * len(item["supplied"].get("expected_state", [])) +
            ["unchanged"] * len(item["supplied"].get("forbidden_changes", [])) +
            ["tool"] * len(item["supplied"].get("tool_expectations", [])) +
            [e["kind"] for e in item["supplied"]["evaluations"]])))
        records.append(dict(id=item["id"],signals=sorted(found),missed=sorted(expected-found),
                            extra=sorted(found-expected),checks=list(view.checks),
                            rows={r.dimension:[r.control,r.availability] for r in view.rows}))
    tp,fp,tn,fn = (counts[k] for k in ("tp","fp","tn","fn"))
    def ratio(a,b):
        return a/b if b else None
    return dict(n=len(items), **{k:v for k,v in counts.items() if k not in ("tp","fp","tn","fn")},
                tp=tp,fp=fp,tn=tn,fn=fn,precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),
                f1=ratio(2*tp,2*tp+fp+fn),records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--holdout", action="store_true", help="Include locked split after development")
    args = parser.parse_args()
    splits = ["development"] + (["holdout"] if args.holdout else [])
    print(json.dumps({s:measure([x for x in cases() if x["split"] == s]) for s in splits},
                     indent=2, allow_nan=False))
