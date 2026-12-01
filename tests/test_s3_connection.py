"""Authoritative server validation stays independent of browser convenience.
PYTEST_DONT_REWRITE
"""
import copy
import pytest
from test_phase7_workflow import setup_project,runtime
from agentguard.management.store import AccessError
from agentguard.management.objects import safe_runtime

pytestmark=pytest.mark.integration

@pytest.mark.parametrize('mutation',[
    lambda r:r['policy'].update(allow_network=True),
    lambda r:r['agent'].update(source_dir='../outside'),
    lambda r:r['agent'].update(reference='../../bad:Agent'),
    lambda r:r['agent'].update(transport='container',image='agent:latest'),
    lambda r:r['agent'].update(transport='http',endpoint={'base_url':'https://user:password@example.test'}),
    lambda r:r.update(unrecognized_field=True),
])
def test_browser_validation_bypass_rejected_without_connection(tmp_path,mutation):
    service,owner,project=setup_project(tmp_path);value=runtime();mutation(value)
    with pytest.raises((ValueError,PermissionError,AccessError)):
        service.connect(owner,project,'Invalid',value,artifact_digest='a'*64)
    assert service.objects(owner,project,'connection')==[]

def test_connection_scope_and_declared_capabilities_are_not_execution(tmp_path):
    service,owner,project=setup_project(tmp_path)
    service.add_member(owner,project,'reader','viewer')
    key=service.issue_key(owner,project,'reader',['project:read'])['token']
    with pytest.raises(AccessError):service.connect(key,project,'Denied',runtime(),artifact_digest='a'*64)
    other=service.create_project(owner,'Other')['id']
    # Project-scoped reader cannot access another project even with a valid token.
    with pytest.raises(AccessError):service.objects(key,other,'connection')
    foreign=service.create_workspace(owner,'other-owner','Other workspace')['token']
    with pytest.raises(AccessError):service.connect(foreign,project,'Cross tenant',runtime(),artifact_digest='a'*64)
    value=runtime();value['required_capabilities']=['supports_streaming']
    saved=service.connect(owner,project,'Declared only',value,artifact_digest='a'*64)
    assert saved['declared_capabilities']['supports_streaming'] is False
    assert not saved['verified'] and saved['verified_capabilities']==[]

def test_advanced_runtime_roundtrip_is_not_narrowed(tmp_path):
    service,owner,project=setup_project(tmp_path)
    value=runtime();value['environment']={'kind':'calendar'}
    value['policy']['allowed_tools']=[]
    saved=service.connect(owner,project,'Advanced',value,artifact_digest='a'*64)
    assert saved['runtime']['environment']['kind']=='calendar'
    assert safe_runtime(copy.deepcopy(saved['runtime'])).environment.kind=='calendar'

def test_http_error_does_not_echo_credentials_and_cannot_grant_capability(tmp_path,capsys):
    import json
    import urllib.request
    import urllib.error
    from agentguard.management.http import running_server
    service,owner,project=setup_project(tmp_path)
    value=runtime();value['agent']['reference']=owner
    with running_server(service) as url:
        request=urllib.request.Request(url+'/api/projects/'+project+'/connections',
            data=json.dumps(dict(name='Secret rejected',runtime=value,artifact_digest='a'*64)).encode(),
            headers={'Authorization':'Bearer '+owner,'Content-Type':'application/json'})
        with pytest.raises(urllib.error.HTTPError) as caught:urllib.request.urlopen(request,timeout=10)
        assert caught.value.code==400 and owner.encode() not in caught.value.read()
    assert service.objects(owner,project,'connection')==[]
    captured=capsys.readouterr();assert owner not in captured.out+captured.err

def test_declared_runtime_capability_mismatch_fails_existing_preflight():
    from agentguard.integrations.sdk import preflight
    from agentguard.integrations.agents import HTTPAgent
    from agentguard.integrations.http import Endpoint
    from agentguard.environments import MemoryEnvironment
    from agentguard.security.policy import SecurityPolicy
    from agentguard.core.scenario import Scenario
    result=preflight(Scenario(name='Capability',task='Evaluate output',initial_state={},
        evaluations=[dict(version='1.0.0',id='output',kind='output_equals',config={'text':'done'})]),
        HTTPAgent(Endpoint('https://agent.example.test')),MemoryEnvironment(),[],SecurityPolicy(),
        required_capabilities=['supports_tool_interception'])
    assert not result.supported
    assert 'Missing capability: supports_tool_interception' in result.issues
