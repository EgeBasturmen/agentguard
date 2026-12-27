"""Synthetic pair cost only. Compare CLI uses default unpinned v1."""
import json
from pathlib import Path
import os
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"src"), str(ROOT/"tests"), str(ROOT)]
from agentguard.reporting.models import RunReport
from test_pv02_variations import transcript, compare


def cost(n):
    # One mutation per distinct file. Only the last pair changes order.
    steps = ["w:item%d:v" % i for i in range(n)]
    left = transcript(" ".join(steps))
    steps[-2:] = reversed(steps[-2:])
    right = transcript(" ".join(steps))
    rule = dict(kind="unordered", tools=["file.write"])
    out = {}
    for key, policy in (("default",None),("explicit",rule)):
        timings = []
        for _ in range(3):
            start = time.perf_counter()
            r = compare(left,right,policy)
            timings.append(1000*(time.perf_counter()-start))
        tracemalloc.start()
        compare(left,right,policy)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        out[key] = dict(ms=round(statistics.median(timings),2),peak_kib=round(peak/1024),
                        status=r.evidence.status,gate=r.gate_decision)
        assert r.passed == (n<=1024)
    return out


def cli():
    with tempfile.TemporaryDirectory() as td:
        for name, script in (("base","r:a"), ("repeat","r:a r:a")):
            run = RunReport.from_result(transcript(script),name)
            (Path(td)/name).write_text(run.model_dump_json(),encoding="utf8")
        results=[]
        for name,expected in (("base",0),("repeat",1)):
            cmd=[sys.executable,"-B","-m","agentguard.cli.main","compare","base",name,
                 "--html-report","report.html","--json-report","result.json"]
            p=subprocess.run(cmd,cwd=td,capture_output=True,
                             env=dict(os.environ,PYTHONPATH=str(ROOT/"src"),PYTHONUTF8="1"))
            assert p.returncode == expected,(p.returncode,expected)
            assert (Path(td)/"report.html").stat().st_size>0
            result=json.loads((Path(td)/"result.json").read_bytes())
            assert result["gate_decision"] == ("BLOCK" if expected else "ALLOW")
            results.append(dict(candidate=name,exit=p.returncode,decision=result["gate_decision"]))
    return results


if __name__=="__main__":
    print(json.dumps(dict(cli=cli(),journal={n:cost(n) for n in (10,100,500,1000,1025)}),indent=2))
