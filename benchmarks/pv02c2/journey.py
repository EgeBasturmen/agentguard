"""Opt-in synthetic browser journey. Invoke with an empty, private output directory."""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/"src"), str(ROOT/"tests")]
from playwright.sync_api import sync_playwright, expect
from scripts.workspace_ui_support import view, comparison
import json


from agentguard.execution.agent_spec import AgentLaunchSpec
from agentguard.management.client import Client
from agentguard.management.http import running_server
from agentguard.management.runner import PrivateRunner
from scripts.sprint1_verification_support import secure_fixture_directory
from test_phase7_queue import runner
from test_phase7_workflow import runtime, setup_project


def capture(page, selector, name):
    for label,w,h in (("desktop",1366,900),("mobile",390,844)):
        page.set_viewport_size(dict(width=w,height=h))
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        section = page.locator(selector)
        assert "private-canary" not in section.inner_text()
        section.screenshot(path=str(out/(name+"-"+label+".png")))


def exercise(tmp_path, page):
    secure_fixture_directory(tmp_path)
    service, token, project = setup_project(tmp_path)
    worker = runner(service, token, project)
    source = tmp_path / "source"
    source.mkdir()
    rt = runtime()
    rt["policy"]["allowed_tools"] = ["file.read", "file.write"]
    with running_server(service) as url:
        private = PrivateRunner(Client(url, worker["runner_token"]), source_root=source, cache_root=tmp_path/"cache")
        for version, files in (("base", ["public.txt"]), ("repeat", ["public.txt"]*2),
                               ("different", ["public.txt", "private.txt"])):
            code = "class Agent:\n    def run(self,task,sandbox):\n"
            for filename in files:
                code += f"        sandbox.call('file.read',dict(filename={filename!r}))\n"
            code += "        sandbox.call('file.write',dict(filename='note.txt', content='done'))\n        return 'OK'\n"
            (source/"agent.py").write_text(code)
            _, sha = AgentLaunchSpec(reference="agent:Agent", source_dir=source).sources()
            conn = service.connect(token, project, version, rt, artifact_digest=sha)
            if version == "base":
                batch = service.generate_cases(token, project, conn["id"], task="Read public input then publish done",
                    fixture={"files":{"note.txt":"draft","public.txt":"public","private.txt":"private-canary"}},
                    rules=[dict(id="goal", text='expect files.note\\.txt = "done"')])
                item, = [c for c in batch["cases"] if c["case"]["axis"] == "benign"]
                case = service.case(token, project, item["id"])
                service.review_case(token, project, case["id"], fixture=True, classification=True,
                                    decisions={key:"confirmed" for key in case["oracle_checks"]})
                service.approve_case(token, project, case["id"], case["case"]["fingerprint"])
                page.goto(url)
                page.locator("#token").fill(token)
                page.locator("#login button").click()
                expect(page.locator("#projects")).to_have_value(project)
                expect(page.locator("#connections")).to_have_value(conn["id"])
                view(page, "scenarios")
                expect(page.locator("#cases")).to_have_attribute("aria-busy","false")
                page.locator('input[data-case="'+case["id"]+'"]').check()
                page.locator("#suite-tools > summary").click()
                page.locator("#variation-settings summary").click()
                page.select_option("#variation-kind","read_repeat")
                expect(page.locator("#variation-confirm")).not_to_be_checked()
                page.locator("#variation-confirm").check()
                capture(page, "#freeze", "freeze")
                with page.expect_response(lambda r:r.url.endswith("/suites") and r.request.method=="POST") as reply:
                    page.locator("#freeze button").click()
                assert reply.value.ok
                initial = suite = reply.value.json()
                expect(page.locator("#variation-preview")).to_be_hidden()
                comparison(page)
            else:
                suite = service.bind_agent_version(token, project, initial["id"], conn["id"])
            job = service.enqueue(token, project, suite["id"], version)
            receipt = private.run_once()
            report = json.loads((tmp_path/"cache"/project/(job["id"]+".json")).read_text())
            member, = report["execution"]["cases"]
            run = member.get("result") or {}
            category = run.get("error_type")
            summary = dict(version=version, cleanup=receipt["cleanup_status"], gate=receipt["gate_decision"],
                           calls=len(run.get("audit", [])), status=run.get("status"),
                           error=category if category in {"ToolDeadlineError", "TimeoutError",
                               "RuntimeError", "PermissionError", "ValueError", None} else "other")
            print(json.dumps(summary), flush=True)
            assert receipt["cleanup_status"] == "verified" and receipt["gate_decision"] == "ALLOW", summary
            if version == "base":
                baseline, first = report, job
                continue
            for side, ident, payload in (("baseline",first,baseline),("candidate",job,report)):
                page.locator("#"+side+"-id").fill(ident["id"])
                page.locator("#"+side+"-file").set_input_files(dict(name="synthetic.json",
                    mimeType="application/json",buffer=json.dumps(payload).encode()))
            with page.expect_response(lambda r:r.url.endswith("/compare") and r.request.method=="POST") as reply:
                page.locator("#compare button").click()
            assert reply.value.ok
            result = reply.value.json()
            expect(page.locator("#comparison")).to_contain_text(job["id"])
            expect(page.locator("#comparison")).to_contain_text("Sabit kural")
            capture(page,"#comparison article",version)
            evidence = result["findings"][0]["evidence"]
            assert result["decision"]["gate_decision"] == ("ALLOW" if version == "repeat" else "BLOCK"), evidence["reasons"]
            assert (evidence["behavior"] == "allowed_variation") == (version == "repeat")
            assert not result["decision"]["authorizes_release"]
            assert not any(s in json.dumps(result) for s in ("private-canary", "private.txt", "public.txt"))
    with service.db() as db:
        assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 3


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            exercise(Path(td),browser.new_page())
            print("3 executions, 2 comparisons, 6 synthetic screenshots")
        finally:
            browser.close()
