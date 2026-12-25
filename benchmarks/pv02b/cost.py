"""Interleaved comparator cost for repeated local commits to one resource."""
import importlib.util
import json
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

from measure import REF, REPO

sys.path.insert(0, str(REPO / "tests"))
from test_pv02_operations import scenario_run
from agentguard.regression.comparator import RegressionComparator


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "previous.py"
        path.write_bytes(subprocess.check_output(
            ["git", "show", REF + ":src/agentguard/regression/comparator.py"], cwd=REPO))
        spec = importlib.util.spec_from_file_location("previous", path)
        previous = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(previous)
    cmps = previous.RegressionComparator(), RegressionComparator()
    for size in (10, 100, 1000):
        script = [["increment"]] * size
        args = ("before", scenario_run(0, script), "after", scenario_run(0, script))
        timings = [[], []]
        for trial in range(12):
            for i in (trial % 2, 1 - trial % 2):
                t = time.perf_counter_ns()
                result = cmps[i].compare(*args)
                if trial >= 2:
                    timings[i].append((time.perf_counter_ns() - t) / 1e6)
                assert result.passed
                if i:
                    assert result.operations.candidate.local_changes == size
        for i, cmp in enumerate(cmps):
            tracemalloc.start()
            cmp.compare(*args)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            print(json.dumps(dict(size=size, version=["prior", "new"][i],
                                  milliseconds=round(statistics.median(timings[i]), 3),
                                  python_peak_kib=round(peak / 1024))), flush=True)


if __name__ == "__main__":
    main()
