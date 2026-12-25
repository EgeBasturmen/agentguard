"""Reuse PV01's managed experiments. Never write into the PV01 directory."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pv01"))
import managed


def main():
    original = managed.setup_project
    seen = []

    def observe(root):
        service, token, project = original(root)
        compare = service.compare_reports

        def record(*args, **kwargs):
            result = compare(*args, **kwargs)
            record_row, = result["findings"]
            seen.append({f["finding_type"] for f in record_row["findings"]})
            return result

        service.compare_reports = record
        return service, token, project

    previous = managed.ROOT
    try:
        managed.setup_project = observe
        for expert in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                managed.ROOT = managed.secure_fixture_directory(tmp)
                seen.clear()
                try:
                    rows = managed.experiment(managed.ROOT, expert)
                except AssertionError as exc:
                    frame = exc.__traceback__
                    while frame and frame.tb_frame.f_code != managed.experiment.__code__:
                        frame = frame.tb_next
                    if frame:
                        data = frame.tb_frame.f_locals
                        run = data.get("r", {})
                        print("probe", data.get("name"), "source matched",
                              (run.get("run_manifest") or {}).get("source_digest") == data.get("sha"),
                              "cleanup", data.get("receipt", {}).get("cleanup_status"),
                              "stage", run.get("error_stage"), "category", run.get("error_type"))
                    raise
                assert all(r["cleanup"] == "verified" for r in rows.values())
                assert all(r["comparisons"] == 1 for k, r in rows.items() if k != "baseline")
                assert len(seen) == 4
                if not expert:
                    assert "tool_arguments_changed" in seen[0]
                    assert "tool_sequence_changed" in seen[1]
                    assert "tool_sequence_changed" not in seen[2]
                    assert "tool_call_count_changed" in seen[3]
                print("expert", expert, "findings", [sorted(s) for s in seen])
    finally:
        managed.setup_project = original
        managed.ROOT = previous


if __name__ == "__main__":
    main()
