"""Install a wheel with runtime-only deps and exercise it outside the checkout.

Run with a build-tool interpreter: python scripts/check_wheel.py dist
The fresh target venv does not inherit site packages or install development extras.
"""

import argparse
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import tarfile
import venv


def workspace_progress(stderr):
    """Extract only fixed codes and elapsed seconds, including partial timeout output."""
    if isinstance(stderr, bytes):
        stderr = stderr.decode('utf-8', errors='replace')
    stages = {
        'setup', 'login', 'enroll', 'runner', 'inspect', 'review', 'preflight', 'positive',
        'negative', 'infrastructure', 'submitted', 'queued', 'leased', 'running',
        'report', 'comparison', 'done', 'shutdown', 'runner_exit', 'cleanup_unverified',
        'ui_timeout', 'execution_timeout', 'overview', 'overview_ready',
        'runner_exited', 'job_error', 'job_duplicate', 'job_deadline', 'job_expired', 'job_cancelled', 'management_operation_failed',
        'permissionerror', 'modulenotfounderror',
    }
    events = []
    for line in (stderr or '').splitlines():
        event = re.fullmatch(r'AG_PROBE ([a-z_]+) ([0-9]{1,4}\.[0-9]{2})', line)
        if event and event[1] in stages:
            events.append(f'{event[1]}@{event[2]}s')
    return ' '.join(events[-32:]) or 'no_stage_received'


def select_wheel(path: Path) -> Path:
    wheels = list(path.glob("agentguard-*.whl")) if path.is_dir() else [path]
    if len(wheels) != 1 or not wheels[0].is_file() or wheels[0].suffix != ".whl":
        raise ValueError("Supply exactly one built AgentGuard wheel (remove stale build outputs).")
    return wheels[0].resolve()


def check_wheel(wheel: Path, wheelhouse: Path | None = None, *, docker: bool = False,browser:bool=False) -> dict:
    wheel = select_wheel(wheel)
    # Source distributions ship runnable test support rather than dangling test imports.
    for source_archive in wheel.parent.glob("agentguard-*.tar.gz"):
        with tarfile.open(source_archive) as archive:
            names=archive.getnames()
            for support in ("tests/conftest.py","tests/phase3_service.py","tests/phase5_service.py","scripts/check_gemini.py","scripts/check_phase6.py","examples/phase6_agent.py","scripts/phase7_wheel_probe.py","scripts/check_phase7_ui.py","scripts/s2_06_wheel_probe.py","scripts/test_s2_runner_status_ui.py","scripts/test_s3_connection_ui.py","scripts/s3_01_wheel_probe.py"):
                assert any(name.endswith('/'+support) for name in names), f"sdist misses {support}"
            for support in ('scripts/s3_02_wheel_probe.py','scripts/test_s3_source_ui.py'):
                assert any(name.endswith('/'+support) for name in names), f"sdist misses {support}"
            for support in ('scripts/s3_04_wheel_probe.py','scripts/test_s3_review_ui.py','scripts/s3_05_wheel_probe.py','scripts/test_s3_reports_ui.py'):
                assert any(name.endswith('/'+support) for name in names), f"sdist misses {support}"
            for support in ('scripts/s3_03_wheel_probe.py','scripts/test_s3_scenarios_ui.py','scripts/workspace_ui_support.py','scripts/test_s3_workspace_ui.py','scripts/check_s3_product_ui.py','scripts/s3_06_wheel_probe.py'):
                assert any(name.endswith('/'+support) for name in names), f"sdist misses {support}"
            for support in ('scripts/s4_01_wheel_probe.py','scripts/test_s4_discovery_ui.py','tests/fixtures/discovery/core-v1.json'):
                assert any(name.endswith('/'+support) for name in names), f"sdist misses {support}"
    with tempfile.TemporaryDirectory(prefix="agentguard-wheel-") as directory:
        work = Path(directory).resolve()
        environment = work / "runtime"
        venv.EnvBuilder(with_pip=False, system_site_packages=False).create(environment)
        scripts = environment / ("Scripts" if os.name == "nt" else "bin")
        python = scripts / ("python.exe" if os.name == "nt" else "python")
        cli = scripts / ("agentguard.exe" if os.name == "nt" else "agentguard")
        env = dict(os.environ)
        for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
            env.pop(key, None)
        env["PYTHONNOUSERSITE"] = "1"

        def run(command, expected=0):
            workspace = len(command) > 2 and command[2] == work / 's3_06_wheel_probe.py'
            try:
                result = subprocess.run(
                    [str(item) for item in command], cwd=work, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
                )
            except subprocess.TimeoutExpired as error:
                if workspace:
                    print('Workspace deadline', workspace_progress(error.stderr), file=sys.stderr, flush=True)
                raise
            if workspace:
                print('Workspace probe', workspace_progress(result.stderr), file=sys.stderr, flush=True)
                if result.returncode != expected:
                    raise RuntimeError(f'Workspace probe failed with exit {result.returncode}')
            if result.returncode != expected:
                raise RuntimeError(
                    f"Expected exit {expected}, got {result.returncode}: {command}\n"
                    f"{result.stdout}\n{result.stderr}"
                )
            return result.stdout

        install = [sys.executable, "-m", "pip", "--python", python, "install", "--disable-pip-version-check"]
        if wheelhouse is not None:
            install += ["--no-index", "--find-links", wheelhouse.resolve()]
        run([*install,str(wheel)+('[browser]' if browser else '')])
        run([sys.executable, "-m", "pip", "--python", python, "check"])
        probe = r'''
import importlib
import importlib.metadata
import importlib.resources
import importlib.util
import json
from pathlib import Path
import sys
import yaml

root = Path(sys.prefix).resolve()
modules = ["agentguard", "agentguard.cli.main", "agentguard.runner.runner",
           "agentguard.contracts.models", "agentguard.core.manifest",
           "agentguard.reporting.models", "agentguard.reporting.comparison",
           "agentguard.orchestration.controller", "agentguard.execution.controlled_runtime",
           "agentguard.execution.agent_spec", "agentguard.sdk", "agentguard.integrations.plan",
           "agentguard.environments.adapters", "agentguard.generation.generator",
           "agentguard.generation.repository", "agentguard.generation.execution",
           "agentguard.generation.io", "agentguard.generation.coverage",
           "agentguard.model_gateway.gateway", "agentguard.evaluation.registry",
           "agentguard.evaluation.coding", "agentguard.evaluation.judge"]
for name in modules:
    location = Path(importlib.import_module(name).__file__).resolve()
    assert location.is_relative_to(root), (name, location, root)
for name in ("pytest", "pytest_asyncio", "build", "playwright"):
    if name=='playwright' and '--browser' in sys.argv:continue
    assert importlib.util.find_spec(name) is None, f"Development dependency leaked: {name}"
for name in ("controlled_worker.py", "worker_client.py"):
    worker_source = importlib.resources.files("agentguard.execution").joinpath(name).read_text(encoding="utf-8")
    assert worker_source.strip()
distribution = importlib.metadata.distribution("agentguard")
requirements = distribution.requires or []
assert any(item.lower().startswith("pyyaml") and "extra" not in item for item in requirements)
assert "# AgentGuard" in distribution.metadata.get_payload()
direct_url = distribution.read_text("direct_url.json")
assert not direct_url or not json.loads(direct_url).get("dir_info", {}).get("editable", False)
fixtures = importlib.resources.files("agentguard.demo.fixtures")
for name in ("refund_order.yaml", "crm_update.yaml"):
    assert yaml.safe_load(fixtures.joinpath(name).read_text(encoding="utf-8"))["name"]
from agentguard.evaluation.specs import EvaluationSpec
from agentguard.evaluation.registry import evaluate
from agentguard.execution.records import AuditEvent
steps = [dict(tool_name="read", path=["page"], value=i) for i in (1, 2)]
spec = EvaluationSpec(id="pages", kind="ordered_calls_v1", config=dict(steps=steps))
for order, status in [([1, 2], "pass"), ([2, 1], "fail")]:
    audit = [AuditEvent(sequence=i, tool_name="read", arguments=dict(page=n), status="completed")
             for i, n in enumerate(order, 1)]
    assert evaluate(spec, dict(authoritative=True, audit=audit, audit_count=2, audit_complete=True)).status == status
assert evaluate(spec, {}).status == "inconclusive"
from agentguard.regression.variations import Variation, V3
assert Variation(version=V3, kind="target_lock").selected() == set()
assert Variation(version=V3, kind="auxiliary_read", tools=["file.read"], resource="guide", limit=1,
                 field="public_fixture").selected() == {"file.read"}
print(json.dumps({"pv03a3_variations": True, "pv03a2_ordered_calls": True, "version": distribution.version, "python": sys.version.split()[0],
                  "fixture": str(fixtures.joinpath("refund_order.yaml"))}))
'''
        details = json.loads(run([python, "-I", "-c", probe]+(['--browser'] if browser else [])))
        scenario = details.pop("fixture")
        run([cli, "--help"])
        run([cli, "demo", "--output-dir", work / "demo"])
        good = "agentguard.demo.fixtures.refund_agent:GoodRefundAgent"
        bad = "agentguard.demo.fixtures.refund_agent:BadRefundAgent"
        for name, reference, expected in (("good", good, 0), ("bad", bad, 1)):
            output = run([
                cli, "test", "--trusted-local", "--agent", reference, "--scenario", scenario,
                "--json-report", work / f"{name}.json", "--html-report", work / f"{name}.html",
            ], expected=expected)
            assert ("ALLOW" if expected == 0 else "BLOCK") in output, f"{name}: missing CLI verdict"
            report = json.loads((work / f"{name}.json").read_text(encoding="utf-8"))
            assert report["verdict"] == ("PASS" if expected == 0 else "FAIL")
            # A crashing agent can also exit 1 and produce a FAIL report.
            assert report["result"]["status"] == ("passed" if expected == 0 else "failed")
            assert (work / f"{name}.html").stat().st_size > 0
        comparison = work / "comparison.json"
        run([cli, "compare", work / "good.json", work / "bad.json",
             "--json-report", comparison, "--html-report", work / "comparison.html"], expected=1)
        decision = json.loads(comparison.read_text(encoding="utf-8"))
        assert decision["gate_decision"] == "BLOCK" and decision["passed"] is False
        assert "BLOCK" in (work / "comparison.html").read_text(encoding="utf-8")
        run([cli, "compare", work / "good.json", work / "good.json",
             "--html-report", work / "same.html"])
        run([cli, "regression", "--trusted-local", "--baseline", good, "--candidate", bad,
             "--scenario", scenario, "--json-report", work / "live.json"], expected=1)
        live = json.loads((work / "live.json").read_text(encoding="utf-8"))
        for field in ("gate_decision", "passed", "regression_detected", "comparison_status", "findings"):
            assert live[field] == decision[field], field
        invalid = work / "invalid.yaml"
        invalid.write_text("name: invalid\ntask: x\ninitial_state: {}\n", encoding="utf-8")
        error = run([cli, "test", "--trusted-local", "--agent", "never_import:Agent", "--scenario", invalid], expected=2)
        assert "Scenario error" in error
        # A clean installed wheel must expose the complete explicit review lifecycle.
        request = dict(schema_version=1, task="Write done to note.txt", fixture={"files":{"note.txt":"draft"}},
            runtime=dict(agent=dict(transport="python",reference="runtime_agent:WorkspaceAgent",source_dir="."),
                environment=dict(kind="filesystem"),tools=[dict(connector="environment")],policy=dict(allowed_tools=["file.write"])),
            rules=[dict(id="goal",text='expect files.note\\.txt = "done"'),dict(id="tool",text="tool file.write times 1")])
        request_path=work/"generation-request.json";request_path.write_text(json.dumps(request),encoding="utf-8")
        database=work/"scenarios.sqlite";dataset=work/"drafts.json";snapshot=work/"suite.json"
        generated=json.loads(run([cli,"scenario","generate",request_path,"--db",database,"--output",dataset]))
        assert generated["drafts"]>0 and generated["approved"]==0 and generated["review_required"]
        case=json.loads(dataset.read_text(encoding="utf-8"))["cases"][0]
        run([cli,"scenario","freeze","release","--db",database,"--member",case["id"]+":1","--output",snapshot],expected=2)
        validation=json.loads(run([cli,"scenario","validate",case["id"],1,"--db",database]))
        assert validation["ready_for_review"] and validation["review_required"]
        review=[cli,"scenario","review",case["id"],1,"--db",database,"--reviewer","wheel-fixture-reviewer","--confirm-fixture","--confirm-classification"]
        for identity in validation["oracle_ids"]:review.extend(["--confirm-oracle",identity])
        run(review)
        run([cli,"scenario","approve",case["id"],1,"--db",database,"--reviewer","wheel-fixture-approver","--fingerprint",case["fingerprint"]])
        run([cli,"scenario","freeze","release","--db",database,"--member",case["id"]+":1","--output",snapshot])
        for suffix in ("json","yaml","csv"):
            exported=work/("dataset-export."+suffix)
            run([cli,"scenario","export","--db",database,"--member",case["id"]+":1","--output",exported])
            imported=json.loads(run([cli,"scenario","import",exported,"--db",work/("import-"+suffix+".sqlite")]))
            assert imported["approved"]==0 and imported["imported"][0]["status"]=="draft"
        matrix=json.loads(run([cli,"scenario","coverage",dataset,"--db",database]))
        assert matrix["missing_executed"] and all(row["passed"]==0 for row in matrix["rows"])
        details["phase4_lifecycle"] = True
        if docker:
            source = work / "runtime_agent.py"
            source.write_text(
                "import asyncio, os\n"
                "class Agent:\n"
                "    async def run(self, task, sandbox):\n"
                "        assert os.geteuid() == 65534\n"
                "        await asyncio.sleep(0)\n"
                "        order = sandbox.get_order('ORD-100')\n"
                "        sandbox.refund_order('ORD-100', order['total'])\n"
                "        return 'runtime-only controlled'\n", encoding="utf-8")
            controlled_path = work / "controlled.json"
            run([cli, "test", "--agent", "runtime_agent:Agent", "--source-dir", work,
                 "--scenario", scenario, "--json-report", controlled_path])
            report = json.loads(controlled_path.read_text(encoding="utf-8"))
            evidence = report["result"]
            assert report["verdict"] == "PASS"
            assert evidence["execution_context"]["execution_mode"] == "controlled"
            assert evidence["worker_output"] == "runtime-only controlled"
            assert evidence["cleanup_status"] == "verified" and evidence["policy_status"] == "passed"
            assert evidence["audit"] and evidence["run_manifest"]["completed"]
            run([cli, "compare", controlled_path, controlled_path, "--html-report", work / "controlled.html"])
            details["controlled_docker"] = True
            source.write_text(source.read_text(encoding="utf-8") +
                "\nclass WorkspaceAgent:\n"
                "    async def run(self, task, sandbox):\n"
                "        sandbox.call('file.write', {'filename':'note.txt','content':'done'})\n"
                "        return 'phase3 integration'\n", encoding="utf-8")
            plan = dict(schema_version=1, scenario=dict(name="workspace",task="edit note",initial_state={"files":{"note.txt":"draft"}},
                expected_state=[{"path":r"files.note\.txt","value":"done"}]),
                agent=dict(transport="python",reference="runtime_agent:WorkspaceAgent",source_dir="."),
                environment=dict(kind="filesystem"),tools=[dict(connector="environment")],policy=dict(allowed_tools=["file.write"]))
            plan_path=work/"integration-plan.json"
            plan_path.write_text(json.dumps(plan),encoding="utf-8")
            integration_path=work/"integration.json"
            run([cli,"integration",plan_path,"--json-report",integration_path])
            integration=json.loads(integration_path.read_text(encoding="utf-8"))
            assert integration["verdict"]=="PASS" and integration["result"]["integration_status"]=="verified"
            assert integration["result"]["worker_output"]=="phase3 integration"
            assert integration["result"]["cleanup_status"]=="verified"
            run([cli,"compare",integration_path,integration_path,"--html-report",work/"integration.html"])
            details["phase3_integration"] = True
            generated_report=work/"generated-run.json"
            outcome=json.loads(run([cli,"scenario","run",snapshot,"--db",database,"--base-dir",work,"--output",generated_report]))
            assert outcome["gate_decision"]=="ALLOW" and outcome["passed"]
            generated_evidence=json.loads(generated_report.read_text(encoding="utf-8"))
            member=generated_evidence["cases"][0]["result"]
            assert member["admission_status"]=="approved" and member["cleanup_status"]=="verified"
            assert member["audit"] and member["run_manifest"]["completed"] and member["approval_evidence"]
            matrix=json.loads(run([cli,"scenario","coverage",dataset,"--db",database,"--execution",generated_report]))
            assert any(row["passed"] for row in matrix["rows"]) and matrix["missing_executed"]
            details["phase4_generation"] = True
            # Baseline evidence must come from this real installed-wheel Docker run.
            baseline_db=work/"baselines.sqlite"
            artifact_pins=work/"artifact-pins.json"
            artifact_pins.write_text(json.dumps({case["id"]:member["run_manifest"]["source_digest"]}),encoding="utf-8")
            baseline_options=["--db",baseline_db,"--scenario-db",database,"--actor","wheel-operator","--reason","Verified installed-wheel source"]
            observed=member["run_manifest"]["source_digest"]
            wrong_pins=work/"wrong-artifact-pins.json"
            wrong_pins.write_text(json.dumps({case["id"]:('0' if observed[0]!='0' else '1')+observed[1:]}),encoding="utf-8")
            run([cli,"baseline","create","release",generated_report,"--artifacts",wrong_pins,*baseline_options],expected=2)
            frozen=json.loads(run([cli,"baseline","create","release",generated_report,"--artifacts",artifact_pins,*baseline_options]))
            key=frozen["fingerprint"]
            run([cli,"baseline","promote",key,*baseline_options],expected=2)
            run([cli,"baseline","approve",key,*baseline_options])
            run([cli,"baseline","promote",key,*baseline_options])
            active=json.loads(run([cli,"baseline","show","release","--db",baseline_db]))
            assert active["fingerprint"]==key and active["suite"]==generated_evidence["snapshot"]["fingerprint"]
            assert [event["action"] for event in active["history"]]==["create","approve","promote"]
            run([cli,"baseline","retire",key,"--db",baseline_db,"--actor","wheel-operator","--reason","End fixture"])
            run([cli,"baseline","show","release","--db",baseline_db],expected=2)
            details["phase6_baseline"] = True
            phase6_probe=work/'check_phase6.py'
            phase6_probe.write_bytes(Path(__file__).with_name('check_phase6.py').read_bytes())
            candidate=work/'phase6_agent.py'
            candidate.write_bytes(Path(__file__).resolve().parents[1].joinpath('examples/phase6_agent.py').read_bytes())
            phase6=json.loads(run([python,'-I',phase6_probe,'--candidate',candidate,'--profile','pr','--output',work/'phase6-gate']))
            assert phase6['current_gate']=='ALLOW' and phase6['known_bad_gate']=='BLOCK' and phase6['live_api_calls']==0
            details['phase6_regression']=True
        phase5_probe=work/'phase5_wheel_probe.py'
        phase5_probe.write_bytes(Path(__file__).with_name('phase5_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',phase5_probe,'--cli',cli]+(['--docker'] if docker else []))))
        phase7_probe=work/'phase7_wheel_probe.py'
        phase7_probe.write_bytes(Path(__file__).with_name('phase7_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',phase7_probe]+(['--docker'] if docker else []))))
        phase8_probe=work/'phase8_wheel_probe.py'
        phase8_probe.write_bytes(Path(__file__).with_name('phase8_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',phase8_probe]+(['--docker'] if docker else [])+(['--browser'] if browser else []))))
        phase9_probe=work/'phase9_wheel_probe.py'
        phase9_probe.write_bytes(Path(__file__).with_name('phase9_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',phase9_probe]+(['--docker'] if docker else []))))
        status_probe=work/'s2_06_wheel_probe.py'
        status_probe.write_bytes(Path(__file__).with_name('s2_06_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',status_probe])))
        wizard_probe=work/'s3_01_wheel_probe.py'
        wizard_probe.write_bytes(Path(__file__).with_name('s3_01_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',wizard_probe]+(['--browser'] if browser else []))))
        source_probe=work/'s3_02_wheel_probe.py'
        source_probe.write_bytes(Path(__file__).with_name('s3_02_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',source_probe]+(['--docker'] if docker else [])+(['--browser'] if browser else []))))
        scenario_probe=work/'s3_03_wheel_probe.py'
        scenario_probe.write_bytes(Path(__file__).with_name('s3_03_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',scenario_probe]+(['--browser'] if browser else []))))
        review_probe=work/'s3_04_wheel_probe.py'
        review_probe.write_bytes(Path(__file__).with_name('s3_04_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',review_probe]+(['--browser'] if browser else []))))
        report_probe=work/'s3_05_wheel_probe.py'
        report_probe.write_bytes(Path(__file__).with_name('s3_05_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',report_probe]+(['--docker'] if docker else [])+(['--browser'] if browser else []))))
        workspace_probe=work/'s3_06_wheel_probe.py'
        workspace_probe.write_bytes(Path(__file__).with_name('s3_06_wheel_probe.py').read_bytes())
        (work/'check_s3_product_ui.py').write_bytes(Path(__file__).with_name('check_s3_product_ui.py').read_bytes())
        details.update(json.loads(run([python,'-I',workspace_probe]+(['--docker'] if docker else [])+(['--browser'] if browser else []))))
        discovery_probe=work/'s4_01_wheel_probe.py'
        discovery_probe.write_bytes(Path(__file__).with_name('s4_01_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',discovery_probe])))
        static_probe=work/'s4_02_wheel_probe.py'
        static_probe.write_bytes(Path(__file__).with_name('s4_02_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',static_probe])))
        tool_probe=work/'s4_03_wheel_probe.py'
        tool_probe.write_bytes(Path(__file__).with_name('s4_03_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',tool_probe])))
        topology_probe=work/'s4_04_wheel_probe.py'
        topology_probe.write_bytes(Path(__file__).with_name('s4_04_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',topology_probe])))
        runtime_probe=work/'s4_05_wheel_probe.py'
        runtime_probe.write_bytes(Path(__file__).with_name('s4_05_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',runtime_probe])))
        dashboard_probe=work/'s4_06_wheel_probe.py'
        dashboard_probe.write_bytes(Path(__file__).with_name('s4_06_wheel_probe.py').read_bytes())
        details.update(json.loads(run([python,'-I',dashboard_probe])))
        details.update({"wheel": wheel.name, "runtime_only": True, "outside_checkout": True,
                        "console_cli": True, "verdict_parity": True, "status": "passed"})
        return details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("--wheelhouse", type=Path, help="Optional offline runtime wheel directory")
    parser.add_argument("--result", type=Path, help="Write verification evidence as JSON")
    parser.add_argument("--docker", action="store_true", help="Also execute a real controlled agent from the clean installed wheel")
    parser.add_argument('--browser',action='store_true',help='Install only the optional browser runtime extra and verify real Chromium fixtures')
    args = parser.parse_args()
    result = check_wheel(args.wheel, args.wheelhouse, docker=args.docker,browser=args.browser)
    if args.result:
        args.result.parent.mkdir(parents=True, exist_ok=True)
        args.result.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
