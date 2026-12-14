"""Real isolated Docker worker: source is input, never a program to execute."""
import base64
import importlib.metadata
import io
import json
from pathlib import Path
import subprocess
import tarfile
import uuid
import pytest

pytestmark=pytest.mark.docker


def test_network_isolated_topology_worker_never_executes_source():
    source=Path(__file__).resolve().parents[1]/'src'
    files={p.relative_to(source).as_posix():base64.b64encode(p.read_bytes()).decode()
           for p in source.rglob('*.py')}
    code='''import base64,json,pathlib,sys
files=json.load(sys.stdin);root=pathlib.Path('/tmp/public-product');root.mkdir()
for name,value in files.items():
 p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(base64.b64decode(value,validate=True))
sys.path.insert(0,str(root))
from agentguard.discovery.worker import bounded_analyze
source=b'from agents import Agent\\na=Agent()\\nb=Agent(handoffs=[a])\\nraise RuntimeError("NEVER_EXECUTE_AGENT")'
result=bounded_analyze({'agent.py':source},reference='agent:main',topology=True)
assert len([f for f in result['findings'] if f['kind']=='topology_edge'])==1
assert 'NEVER_EXECUTE_AGENT' not in json.dumps(result)
canary=b'open("/tmp/AGENT_EXECUTED","w").write("secret")\\nimport socket\\nsocket.create_connection(("127.0.0.1",9))'
bounded_analyze({'agent.py':canary},reference='agent:main',topology=True)
assert not pathlib.Path('/tmp/AGENT_EXECUTED').exists()
print(json.dumps(dict(agent_invocations=0,tool_invocations=0,network_disabled=True,edges=1)))
'''
    # Build only public AgentGuard parser dependencies, never customer dependencies.
    # Do not rely on a workstation-only helper image being present in GitHub CI.
    image='agentguard-topology-test:'+uuid.uuid4().hex
    dockerfile=('FROM python:3.11-slim\nRUN pip install --no-cache-dir pydantic=='+importlib.metadata.version('pydantic')+'\nUSER 65534:65534\nWORKDIR /tmp\n').encode()
    stream=io.BytesIO()
    with tarfile.open(fileobj=stream,mode='w') as archive:
        entry=tarfile.TarInfo('Dockerfile');entry.size=len(dockerfile);archive.addfile(entry,io.BytesIO(dockerfile))
    try:
        build=subprocess.run(['docker','build','-q','-t',image,'-'],input=stream.getvalue(),capture_output=True,timeout=180)
        assert build.returncode==0,dict(stage='public_dependency_image',exit_code=build.returncode)
        result=subprocess.run(['docker','run','--rm','-i','--network','none','--cap-drop','ALL',
            '--security-opt','no-new-privileges','--pids-limit','64','--memory','768m',
            image,'python','-c',code],input=json.dumps(files),text=True,capture_output=True,timeout=60)
        assert result.returncode==0,dict(stage='isolated_parser',exit_code=result.returncode)
        assert json.loads(result.stdout)==dict(agent_invocations=0,tool_invocations=0,network_disabled=True,edges=1)
    finally:
        subprocess.run(['docker','image','rm',image],capture_output=True,timeout=30)
