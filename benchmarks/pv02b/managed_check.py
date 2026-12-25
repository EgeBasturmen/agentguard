"""Inspect actual management output. No changes to PV01 or the broker."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pv01"))
import managed
from agentguard.management import runner
from agentguard.execution.tool_broker import ToolBroker


def main():
    original, root = managed.setup_project, managed.ROOT
    seen = {}
    counts = [0, 0]
    execute, invoke = runner.execute_spec, ToolBroker._execute_controlled

    def count_run(*args, **kwargs):
        counts[0] += 1
        return execute(*args, **kwargs)

    def count_tool(*args, **kwargs):
        counts[1] += 1
        return invoke(*args, **kwargs)


    def setup(work):
        service, token, project = original(work)
        compare = service.compare_reports

        def observe(*args, **kwargs):
            jobs = (kwargs["baseline_job"], kwargs["candidate_job"])
            assert jobs not in seen
            prior = counts.copy()
            result = compare(*args, **kwargs)
            assert counts == prior
            item, = result["findings"]
            detail = item["operations"]
            assert not result["decision"]["authorizes_release"]
            assert detail["candidate"]["external_commit"] == "unknown"
            assert detail["candidate"]["rollback"] == "unknown"
            assert not any(x in str(detail) for x in ("private.txt", "note.txt", "guard.txt", "filename"))
            seen[jobs] = {s["kind"] for s in detail["signals"]}
            return result

        service.compare_reports = observe
        return service, token, project

    try:
        runner.execute_spec, ToolBroker._execute_controlled = count_run, count_tool
        managed.setup_project = setup
        for expert in (False, True):
            seen.clear()
            with tempfile.TemporaryDirectory() as tmp:
                managed.ROOT = managed.secure_fixture_directory(tmp)
                rows = managed.experiment(managed.ROOT, expert)
                assert len(rows) == 5 and len(seen) == 4
                assert all(row["cleanup"] == "verified" for row in rows.values())
                assert len({job for pair in seen for job in pair}) == 5
                # Identify by signal, without relying on catalogue order.
                assert sum("transient" in labels for labels in seen.values()) == 1
                assert sum("forbidden_intermediate" in s for s in seen.values()) == int(expert)
                assert any("repeat_call" in s and "repeat_local_effect" not in s for s in seen.values())
                assert rows["duplicate"]["comparison"] == "BLOCK"
                assert rows["temporary"]["comparison"] == ("BLOCK" if expert else "ALLOW")
                print("expert", expert, "signals", [sorted(s) for s in seen.values()])
        print("execution/controlled calls", counts)
        assert counts == [10, 42]
    finally:
        runner.execute_spec, ToolBroker._execute_controlled = execute, invoke
        managed.setup_project, managed.ROOT = original, root


if __name__ == "__main__":
    main()
