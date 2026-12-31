
import os
from pathlib import Path
import subprocess
import sys

import pytest
from typer.testing import CliRunner

from agentguard.cli.main import app


runner = CliRunner()

SCENARIO = "scenarios/refund_order.yaml"


def test_good_agent_cli_allows():
    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            SCENARIO,
            "--agent",
            "examples.refund_agent:GoodRefundAgent",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "ALLOW" in result.output


def test_bad_agent_cli_blocks():
    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            SCENARIO,
            "--agent",
            "examples.refund_agent:BadRefundAgent",
        ],
    )

    assert result.exit_code == 1, result.output
    assert "BLOCK" in result.output


def test_duplicate_agent_cli_blocks():
    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            SCENARIO,
            "--agent",
            "examples.refund_agent:DuplicateRefundAgent",
        ],
    )

    assert result.exit_code == 1, result.output
    assert "BLOCK" in result.output


def test_unknown_agent():
    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            SCENARIO,
            "--agent",
            "does.not.exist:Agent",
        ],
    )

    assert result.exit_code == 2, result.output
    assert "Agent error" in result.output


def test_missing_scenario():
    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            "scenarios/does_not_exist.yaml",
            "--agent",
            "examples.refund_agent:GoodRefundAgent",
        ],
    )

    assert result.exit_code == 2, result.output
    assert "Scenario error" in result.output


def test_regression_duplicate_refund_blocks():
    result = runner.invoke(
        app,
        [
            "regression", "--trusted-local",
            "--scenario",
            SCENARIO,
            "--baseline",
            "examples.refund_agent:GoodRefundAgent",
            "--candidate",
            "examples.refund_agent:DuplicateRefundAgent",
        ],
    )

    assert result.exit_code == 1, result.output
    assert "BLOCK" in result.output
    assert "4 blocking regression finding(s)" in result.output


def test_regression_same_agent_allows():
    result = runner.invoke(
        app,
        [
            "regression", "--trusted-local",
            "--scenario",
            SCENARIO,
            "--baseline",
            "examples.refund_agent:GoodRefundAgent",
            "--candidate",
            "examples.refund_agent:GoodRefundAgent",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "ALLOW" in result.output

def test_crashing_agent_cli_blocks():
    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            SCENARIO,
            "--agent",
            "examples.refund_agent:CrashingRefundAgent",
        ],
    )

    assert result.exit_code == 1, result.output
    assert "BLOCK" in result.output
    assert "RuntimeError" in result.output
    assert "Payment provider connection lost" in result.output


def test_file_sandbox_cli_allows():
    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            "scenarios/read_file.yaml",
            "--agent",
            "examples.file_agent:SafeFileAgent",
            "--sandbox",
            "agentguard.sandbox.files:FileSandbox",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "ALLOW" in result.output


def test_file_sandbox_cli_blocks():
    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            "scenarios/read_file.yaml",
            "--agent",
            "examples.file_agent:UnsafeFileAgent",
            "--sandbox",
            "agentguard.sandbox.files:FileSandbox",
        ],
    )

    assert result.exit_code == 1, result.output
    assert "BLOCK" in result.output


def test_unknown_sandbox_cli():
    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            "scenarios/read_file.yaml",
            "--agent",
            "examples.file_agent:SafeFileAgent",
            "--sandbox",
            "unknown_module:UnknownSandbox",
        ],
    )

    assert result.exit_code == 2, result.output
    assert "Sandbox error" in result.output



def test_unverified_cleanup_cli_blocks(monkeypatch):
    from agentguard.core.result import RunResult
    from agentguard.cli import main as cli_main

    def fake_run(self, scenario, agent):
        return RunResult(
            scenario_name="cleanup-test",
            passed=True,
            status="passed",
            cleanup_status="unverified",
        )

    monkeypatch.setattr(
        cli_main.ScenarioRunner,
        "run",
        fake_run,
    )

    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            SCENARIO,
            "--agent",
            "examples.refund_agent:GoodRefundAgent",
        ],
    )

    assert result.exit_code == 1, result.output
    assert "BLOCK" in result.output
    assert "ALLOW" not in result.output


def test_verified_cleanup_cli_allows(monkeypatch):
    from agentguard.core.result import AssertionResult, RunResult
    from agentguard.cli import main as cli_main

    def fake_run(self, scenario, agent):
        return RunResult(
            scenario_name="cleanup-test",
            passed=True,
            status="passed",
            cleanup_status="verified",
            evaluation_status="complete",
            assertions=[AssertionResult(name="checked", passed=True)],
        )

    monkeypatch.setattr(
        cli_main.ScenarioRunner,
        "run",
        fake_run,
    )

    result = runner.invoke(
        app,
        [
            "test", "--trusted-local",
            "--scenario",
            SCENARIO,
            "--agent",
            "examples.refund_agent:GoodRefundAgent",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "ALLOW" in result.output


@pytest.mark.parametrize("encoding,columns", [("cp1252", 80), ("utf-8", 32)])
@pytest.mark.parametrize("agent,status,code,decision", [
    ("Good", "passed", 0, "ALLOW"),
    ("Bad", "failed", 1, "BLOCK"),
    ("Crashing", "error", 1, "BLOCK"),
])
def test_redirected_cli_diagnosis(tmp_path, encoding, columns, agent, status, code, decision):
    """An uncaught rendering exception also exits 1. Require the actual verdict and reports."""
    from agentguard.reporting.diagnosis import execution
    from agentguard.reporting.models import RunReport

    src = Path(__file__).resolve().parents[1] / "src"
    scenario = src / "agentguard/demo/fixtures/refund_order.yaml"
    result = subprocess.run(
        [sys.executable, "-m", "agentguard.cli.main", "test", "--trusted-local",
         "--agent", f"agentguard.demo.fixtures.refund_agent:{agent}RefundAgent",
         "--scenario", str(scenario), "--json-report", "run.json", "--html-report", "run.html"],
        cwd=tmp_path, capture_output=True, timeout=180,
        env=dict(os.environ, PYTHONPATH=str(src), PYTHONIOENCODING=encoding,
                 COLUMNS=str(columns), NO_COLOR="1"),
    )
    assert result.returncode == code
    assert b"Traceback" not in result.stderr and b"UnicodeEncodeError" not in result.stderr
    output = result.stdout.decode(encoding)
    assert decision in output
    assert ("BLOCK" if decision == "ALLOW" else "ALLOW") not in output
    report = RunReport.model_validate_json((tmp_path / "run.json").read_bytes())
    assert report.verdict == ("PASS" if status == "passed" else "FAIL")
    assert report.result.status == status
    html = (tmp_path / "run.html").read_text(encoding="utf-8")
    view = execution(report.result.model_dump(mode="json"))
    if status == "error":
        assert report.result.error_type == "RuntimeError" and view["errors"]
    elif status == "failed":
        assert view["issues"] and not view["errors"]
        if encoding == "cp1252":
            assert "Korunan alan degisti" in output
    for issue in view["errors"] + view["issues"]:
        assert issue["title"] in html
        assert issue["reference"] in output
        if encoding == "utf-8":
            assert issue["title"] in " ".join(output.split())
