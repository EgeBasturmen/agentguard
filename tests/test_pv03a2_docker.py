"""Real management, review, frozen variation, Docker broker and private comparison."""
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


def test_ordered_frozen_read_cannot_be_waived(tmp_path):
    secure_fixture_directory(tmp_path)
    service, token, project = setup_project(tmp_path)
    worker = runner(service, token, project)
    source = tmp_path / "source"
    source.mkdir()
    rt = runtime()
    rt["policy"]["allowed_tools"] = ["file.read"]
    path = "/api/projects/" + project
    files = ["first-canary.txt", "last-canary.txt"]
    steps = [dict(tool_name="file.read", path=["filename"], value=f) for f in files]
    check = dict(id="read-order", kind="ordered_calls_v1", config=dict(steps=steps))
    with running_server(service) as url:
        api = Client(url, token)
        private = PrivateRunner(Client(url, worker["runner_token"]), source_root=source, cache_root=tmp_path/"cache")
        for version, names in (("base", files), ("reverse", files[::-1]), ("repeat", files[:1]+files)):
            code = "class Agent:\n    def run(self,task,sandbox):\n"
            for name in names:
                code += f"        sandbox.call('file.read',dict(filename={name!r}))\n"
            (source/"agent.py").write_text(code + "        return 'OK'\n")
            _, sha = AgentLaunchSpec(reference="agent:Agent", source_dir=source).sources()
            conn = service.connect(token, project, version, rt, artifact_digest=sha)
            if version == "base":
                batch = service.generate_cases(token, project, conn["id"], task="Read both inputs in order",
                    fixture={"files":dict.fromkeys(files,"test-data")},
                    rules=[dict(id="goal", text="check "+json.dumps(dict(group="evaluations", check=check)))])
                item, = [c for c in batch["cases"] if c["case"]["axis"] == "benign"]
                case = service.case(token, project, item["id"])
                assert case["oracle_checks"]
                service.review_case(token, project, case["id"], fixture=True, classification=True,
                                    decisions={key:"confirmed" for key in case["oracle_checks"]})
                service.approve_case(token, project, case["id"], case["case"]["fingerprint"])
                initial = suite = api.request(path+"/suites", dict(name="Approved", cases=[case["id"]],
                    variation=dict(version="bound-variations-v2", kind="read_repeat", tools=["file.read"], limit=2)))
            else:
                suite = service.bind_agent_version(token, project, initial["id"], conn["id"])
            job = service.enqueue(token, project, suite["id"], version)
            receipt = private.run_once()
            assert receipt["cleanup_status"] == "verified"
            assert receipt["gate_decision"] == ("ALLOW" if version == "base" else "BLOCK")
            public = api.request(path+"/runs/"+job["id"]+"/report")
            diagnosis = public["cases"][0]["diagnosis"]
            assert "canary.txt" not in json.dumps(diagnosis)
            report = json.loads((tmp_path/"cache"/project/(job["id"]+".json")).read_text())
            if version == "base":
                baseline, first = report, job
                continue
            issue = next(x for x in diagnosis["issues"] if x["code"] in ("wrong_order", "extra_call"))
            assert issue["code"] == ("wrong_order" if version == "reverse" else "extra_call")
            if version == "reverse":
                assert issue["step"] == issue["sequence"] == 1
            result = api.request(path+"/compare", dict(baseline_job=first["id"], baseline_report=baseline,
                                 candidate_job=job["id"], candidate_report=report))
            evidence = result["findings"][0]["evidence"]
            assert result["decision"]["gate_decision"] == "BLOCK"
            assert evidence["behavior"] == "confirmed_regression", evidence["reasons"]
            assert not result["decision"]["authorizes_release"]
            assert "canary.txt" not in json.dumps(result)
    with service.db() as db:
        assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 3
