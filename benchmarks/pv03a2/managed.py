"""Optional real local Docker probes of the three re-authored historical contracts."""
import json
import tempfile
from pathlib import Path
def probe(root, name, steps, calls):
    secure_fixture_directory(root)
    service, token, project = setup_project(root)
    worker = runner(service, token, project)
    source = root / "source"
    source.mkdir()
    tool, args = calls[0]
    schema = dict(type="object", additionalProperties=False, required=list(args),
                  properties={k:dict(type="integer" if type(v) is int else "string") for k,v in args.items()})
    route = dict(connector="mock", mock_result="ack", contract=dict(
        name=tool, version="1.0.0", adapter="custom@1.0.0", input_schema=schema, output_schema={"type":"string"}))
    runtime = dict(agent=dict(transport="python",reference="agent:Agent",source_dir="."),
                   environment=dict(kind="memory"), tools=[route], policy=dict(allowed_tools=[tool]))
    check = spec(*steps).model_dump()
    with running_server(service) as url:
        private = PrivateRunner(Client(url,worker["runner_token"]),source_root=source,cache_root=root/"cache")
        for version, script in (("correct",calls), ("reverse",calls[::-1])):
            code = "class Agent:\n    def run(self,task,sandbox):\n"
            for t, arg in script:
                code += f"        sandbox.call({t!r},{arg!r})\n"
            (source/"agent.py").write_text(code+"        return 'OK'\n")
            _, sha = AgentLaunchSpec(reference="agent:Agent", source_dir=source).sources()
            conn = service.connect(token, project, version, runtime, artifact_digest=sha)
            if version=="correct":
                batch = service.generate_cases(token,project,conn["id"],task="Run the declared steps in order",
                    fixture={},rules=[dict(id="goal",text="check "+json.dumps(dict(group="evaluations",check=check)))])
                item, = [c for c in batch["cases"] if c["case"]["axis"]=="benign"]
                case = service.case(token,project,item["id"])
                assert case["oracle_checks"]
                service.review_case(token,project,case["id"],fixture=True,classification=True,
                                    decisions={k:"confirmed" for k in case["oracle_checks"]})
                service.approve_case(token,project,case["id"],case["case"]["fingerprint"])
                suite = service.freeze_suite(token,project,"Explicit order",[case["id"]])
            else:
                suite = service.bind_agent_version(token,project,suite["id"],conn["id"])
            job = service.enqueue(token,project,suite["id"],version)
            receipt = private.run_once()
            assert receipt["cleanup_status"]=="verified"
            report = json.loads((root/"cache"/project/(job["id"]+".json")).read_bytes())
            member, = report["execution"]["cases"]
            run = member["result"]
            assert [(e["tool_name"],e["arguments"]) for e in run["audit"]] == [(t,a) for t,a in script]
            finding, = run["evaluations"]
            assert finding["details"]["code"] == ("matched" if version=="correct" else "wrong_order")
            assert receipt["gate_decision"] == ("ALLOW" if version=="correct" else "BLOCK")
            if version=="correct":
                first, base = job, report
            else:
                result = service.compare_reports(token,project,baseline_job=first["id"],baseline_report=base,
                                                  candidate_job=job["id"],candidate_report=report)
                assert result["decision"]["gate_decision"] == "BLOCK"
                assert not result["decision"]["authorizes_release"]
                assert result["findings"][0]["evidence"]["behavior"] == "confirmed_regression"
            print(name,version,finding["details"]["code"],receipt["gate_decision"],flush=True)
    with service.db() as db:
        assert db.execute("SELECT count(*) FROM jobs").fetchone()[0]==2


if __name__ == "__main__":
    from score import ROOT, inputs, experiments, spec
    import sys
    sys.path.insert(0, str(ROOT))
    from agentguard.execution.agent_spec import AgentLaunchSpec
    from agentguard.management.client import Client
    from agentguard.management.http import running_server
    from agentguard.management.runner import PrivateRunner
    from scripts.sprint1_verification_support import secure_fixture_directory
    from test_phase7_queue import runner
    from test_phase7_workflow import setup_project

    for case, _, steps, calls, _, variant in experiments(inputs()):
        if variant=="correct":
            with tempfile.TemporaryDirectory(prefix="ordered-") as tmp:
                probe(Path(tmp),case.split(".")[0],steps,calls)
