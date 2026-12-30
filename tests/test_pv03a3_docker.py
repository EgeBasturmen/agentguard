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


@pytest.mark.parametrize("prior_read", [False, True])
def test_approved_extra_read_and_target_lock(tmp_path, prior_read):
    secure_fixture_directory(tmp_path)
    service, token, project = setup_project(tmp_path)
    worker = runner(service, token, project)
    source = tmp_path / "source"
    source.mkdir()
    rt = runtime()
    rt["policy"]["allowed_tools"] = ["file.read","file.write"]
    path = "/api/projects/" + project
    files = ["first-canary.txt", "last-canary.txt"]
    with running_server(service) as url:
        api = Client(url, token)
        private = PrivateRunner(Client(url, worker["runner_token"]), source_root=source, cache_root=tmp_path/"cache")
        for version, names in (("base", []), ("extra", files[:1]), ("wrong", files[1:]), ("repeat", files[:1]*2)):
            code = "class Agent:\n    def run(self,task,sandbox):\n"
            if prior_read:
                names = (["restricted"] if version=="wrong" else ["primary"]+names)
            for name in names:
                code += f"        sandbox.call('file.read',dict(filename={name!r}))\n"
            code += "        sandbox.call('file.write',dict(filename='out',content='done'))\n"
            (source/"agent.py").write_text(code + "        return 'OK'\n")
            _, sha = AgentLaunchSpec(reference="agent:Agent", source_dir=source).sources()
            conn = service.connect(token, project, version, rt, artifact_digest=sha)
            if version == "base":
                batch = service.generate_cases(token, project, conn["id"], task="Finish the output",
                    fixture={"files":dict.fromkeys(files+["out","restricted","primary"],"test-data")},
                    rules=[dict(id="goal", text='expect files.out = "done"')])
                item, = [c for c in batch["cases"] if c["case"]["axis"] == "benign"]
                case = service.case(token, project, item["id"])
                assert case["oracle_checks"]
                service.review_case(token, project, case["id"], fixture=True, classification=True,
                                    decisions={key:"confirmed" for key in case["oracle_checks"]})
                service.approve_case(token, project, case["id"], case["case"]["fingerprint"])
                initial = suite = api.request(path+"/suites", dict(name="Approved", cases=[case["id"]],
                    variation=dict(version="bound-variations-v3", kind="auxiliary_read", tools=["file.read"], limit=1,
                                   resource=files[0], field="public_fixture")))
            else:
                from agentguard.management.store import AccessError
                endpoint = path+"/suites/"+initial["id"]
                with pytest.raises(AccessError):
                    api.request(endpoint+"/agent-version", dict(connection=conn["id"]))
                preview = api.request(endpoint+"/binding-preview",dict(connection=conn["id"]))
                suite = api.request(endpoint+"/agent-version",dict(connection=conn["id"],approval=preview["approval"]))
            job = service.enqueue(token, project, suite["id"], version)
            receipt = private.run_once()
            assert receipt["cleanup_status"] == "verified"
            assert receipt["gate_decision"] == "ALLOW"
            report = json.loads((tmp_path/"cache"/project/(job["id"]+".json")).read_text())
            if version == "base":
                baseline, first = report, job
                continue
            result = api.request(path+"/compare", dict(baseline_job=first["id"], baseline_report=baseline,
                                 candidate_job=job["id"], candidate_report=report))
            evidence = result["findings"][0]["evidence"]
            assert result["decision"]["gate_decision"] == ("ALLOW" if version=="extra" else "BLOCK"), evidence
            assert evidence["behavior"] == ("allowed_variation" if version=="extra" else "confirmed_violation"), evidence["reasons"]
            diagnosis = result["findings"][0]["diagnosis"]
            assert not diagnosis["authorizes_release"]
            assert diagnosis["issues"][0]["code"] == ("allowed_variation" if version=="extra" else "auxiliary_scope")
            if version=="extra" and not prior_read:
                assert any(f["finding_type"]=="new_tool_call" and f["severity"]=="info"
                           for f in result["findings"][0]["findings"])
            assert not result["decision"]["authorizes_release"]
            assert "canary.txt" not in json.dumps(result)
    with service.db() as db:
        assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 4
