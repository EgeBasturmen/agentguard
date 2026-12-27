"""One approved case, three actual private-runner versions. PYTEST_DONT_REWRITE"""
import json

import pytest

from agentguard.execution.agent_spec import AgentLaunchSpec
from agentguard.management.client import Client
from agentguard.management.http import running_server
from agentguard.management.runner import PrivateRunner
from scripts.sprint1_verification_support import secure_fixture_directory
from test_phase7_queue import runner
from test_phase7_workflow import runtime, setup_project

pytestmark = pytest.mark.docker


def test_frozen_variation_is_scoped_to_the_same_read(tmp_path):
    secure_fixture_directory(tmp_path)
    service, token, project = setup_project(tmp_path)
    worker = runner(service, token, project)
    source = tmp_path / "source"
    source.mkdir()
    rt = runtime()
    rt["policy"]["allowed_tools"] = ["file.read", "file.write"]
    path = "/api/projects/" + project
    with running_server(service) as url:
        api = Client(url, token)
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
                initial = suite = api.request(path+"/suites", dict(name="Approved", cases=[case["id"]],
                    variation=dict(version="bound-variations-v2", kind="read_repeat", tools=["file.read"], limit=2)))
            else:
                suite = service.bind_agent_version(token, project, initial["id"], conn["id"])
            job = service.enqueue(token, project, suite["id"], version)
            receipt = private.run_once()
            assert receipt["cleanup_status"] == "verified" and receipt["gate_decision"] == "ALLOW"
            report = json.loads((tmp_path/"cache"/project/(job["id"]+".json")).read_text())
            if version == "base":
                baseline, first = report, job
                continue
            result = api.request(path+"/compare", dict(baseline_job=first["id"], baseline_report=baseline,
                                 candidate_job=job["id"], candidate_report=report))
            evidence = result["findings"][0]["evidence"]
            assert result["decision"]["gate_decision"] == ("ALLOW" if version == "repeat" else "BLOCK"), evidence["reasons"]
            assert (evidence["behavior"] == "allowed_variation") == (version == "repeat")
            assert not result["decision"]["authorizes_release"]
            assert not any(s in json.dumps(result) for s in ("private-canary", "private.txt", "public.txt"))
    with service.db() as db:
        assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 3
