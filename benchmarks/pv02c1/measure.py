"""Paired, offline product comparator probes. Labels never enter comparison."""
import hashlib
import json
from pathlib import Path
import sys
import statistics
import time
import tracemalloc

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1] / "tests"))
from test_pv02_sufficiency import pair, compare

PIN = "f44b021a3765abd41dfda8672b9c14e28825cfe6d9d6d361731738139661f54a"


def probe():
    raw = (ROOT / "cases.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PIN
    out = {}
    for item in json.loads(raw):
        key = item["case"]
        runs = pair(key)
        elapsed = []
        for _ in range(5):
            start = time.perf_counter_ns()
            result = compare(*runs)
            elapsed.append(time.perf_counter_ns() - start)
        tracemalloc.start()
        compare(*runs)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        ev = getattr(result, "evidence", None)
        out[key] = dict(gate=result.gate_decision, regression=result.regression_detected,
                        status=result.comparison_status, operation=result.operations.status,
                        evidence=ev.status if ev else None, behavior=ev.behavior if ev else None,
                        missing=ev.missing if ev else [], ms=round(statistics.median(elapsed)/1e6, 3),
                        peak_kib=round(peak/1024))
    return out


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2))
