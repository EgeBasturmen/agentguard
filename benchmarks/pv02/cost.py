"""Interleave public comparisons. Only the pinned, reviewed comparator is loaded."""
import json
import statistics
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

from measure_pair import REF, REPO
sys.path.insert(0, str(REPO / "tests"))
from test_pv02_calls import sample, RegressionComparator

old = subprocess.check_output(["git", "show", REF + ":src/agentguard/regression/comparator.py"], cwd=REPO)
namespace = {}
exec(compile(old, "<pinned-comparator>", "exec"), namespace)
comparators = [namespace["RegressionComparator"](), RegressionComparator()]
for n in (10, 100, 1000):
    calls = [("route", {"target": i % 5}) for i in range(n)]
    pair = ("baseline", sample(*calls), "candidate", sample(*calls[:-1], ("route", {"target": -1})))
    times = [[], []]
    for i in range(22):
        for j in (i % 2, 1 - i % 2):
            start = time.perf_counter_ns()
            comparators[j].compare(*pair)
            if i >= 2:
                times[j].append((time.perf_counter_ns() - start) / 1e6)
    for j, cmp in enumerate(comparators):
        tracemalloc.start()
        cmp.compare(*pair)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(json.dumps(dict(version=["old", "new"][j], calls=n,
                              median_ms=round(statistics.median(times[j]), 3),
                              peak_python_kib=round(peak / 1024))))
