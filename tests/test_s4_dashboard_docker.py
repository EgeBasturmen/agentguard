"""Dashboard choices over a real Docker run do not invoke another agent.
PYTEST_DONT_REWRITE: private credentials are never assertion locals.
"""
import pytest

pytestmark=pytest.mark.docker


@pytest.mark.parametrize('registered',[False,True])
def test_verified_job_and_revision_choices_do_not_execute(tmp_path,monkeypatch,registered):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.service import ControlPlane
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.discovery.producer import inspect_claim
    from test_s4_runtime_docker import test_existing_docker_run_has_exact_session_tool_and_mutation_binding
    secure_fixture_directory(tmp_path)
    original=ControlPlane.create_runtime_observation
    checks=[]

    def checked(service,token,project,**kw):
        with running_server(service) as url:
            client=Client(url,token)
            options=client.request('/api/projects/'+project+'/runs/'+kw['job_id']+'/observation-options')
            assert options['job']==kw['job_id'] and options['agent_invoked'] is False
            assert options['automatic_revision']==kw['static_revision']
            connection=options['connection']
            jobs=client.request('/api/projects/'+project+'/connections/'+connection+'/observation-jobs')
            assert {j['id'] for j in jobs['items'] if j['eligible']}=={kw['job_id']}
            assert jobs['authorizes_release'] is False
        if registered:
            with service.status_db() as db:
                revision,_=service._discovery_read_inventory(db,project,kw['static_revision'])
                operation=service._discovery_load(db,project,revision['operation'],'operation')
                runner=db.execute('SELECT * FROM runners WHERE id=?',(operation['binding']['runner_id'],)).fetchone()
                # Only test fixture obtains its own synthetic runner credential.
            # A second immutable revision is made through the existing runner
            # claim contract using the token captured by the fixture below.
            token_runner=runner_tokens[0]
            new=service.request_discovery(token,project,connection=connection,runner_id=runner['id'],request_key='9'*32)
            binding=operation['binding']
            claim=service.claim_discovery(token_runner,workspace_id=binding['workspace_id'],session=binding['session'])
            receipt=service.finish_discovery(token_runner,operation=new['id'],lease=claim['lease'],result=inspect_claim(tmp_path/'source',claim))
            ambiguous=service.runtime_observation_options(token,project,kw['job_id'])
            assert ambiguous['automatic_revision'] is None
            assert {r['id'] for r in ambiguous['candidates']}=={kw['static_revision'],receipt['revision']}
        checks.append(True)
        return original(service,token,project,**kw)

    runner_tokens=[]
    claim_original=ControlPlane.claim
    def capture(service,token,*args,**kwargs):
        runner_tokens.append(token)
        return claim_original(service,token,*args,**kwargs)
    monkeypatch.setattr(ControlPlane,'claim',capture)
    monkeypatch.setattr(ControlPlane,'create_runtime_observation',checked)
    # The reused fixture explicitly counts one execution, then forbids any more
    # before observation. Its existing mutation and evidence assertions remain.
    test_existing_docker_run_has_exact_session_tool_and_mutation_binding(tmp_path,monkeypatch,not registered)
    assert checks==[True]
