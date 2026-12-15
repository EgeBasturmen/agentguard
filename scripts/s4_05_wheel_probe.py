"""Installed runtime projector, privacy contract and real HTTP custody fixture."""
import json

def verify():
    import os,tempfile
    from pathlib import Path
    from agentguard.discovery.runtime import project_run
    from agentguard.management import credentials
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.service import ControlPlane
    # Check that the packaged API surface exists; the real execution path is
    # exercised by Docker acceptance, not by inventing a signed test job here.
    assert callable(ControlPlane.create_runtime_observation)
    observed=project_run(dict(audit=[dict(sequence=1,tool_name='file.write',status='denied',effect_status='none',arguments=dict(secret='PRIVATE'),reason='TOOL_NOT_ALLOWED',mutations=[])],mutations=[]),case_id='a'*32,profile='python',instance=None)
    assert observed['counts']['denied']==1 and not observed['authorizes_release']
    assert 'PRIVATE' not in json.dumps(observed) and observed['lifecycle']['agent_invocation_verified'] is None
    with tempfile.TemporaryDirectory(prefix='agentguard-observation-wheel-') as directory:
        root=Path(directory)
        if os.name=='nt':credentials._windows_security(root,'harden')
        else:root.chmod(0o700)
        s=ControlPlane(root/'state');owner=s.bootstrap('synthetic-observation')['token'];project=s.create_project(owner,'Synthetic observation')['id']
        with running_server(s) as url:
            value=Client(url,owner).request('/api/projects/'+project+'/runtime-observations?limit=1')
            assert value['items']==[] and not value['has_more'] and not value['authorizes_release']
        with s.status_db() as db:
            assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    return dict(s4_05_installed_runtime_projector=True,s4_05_real_http_read=True,s4_05_second_execution=False,s4_05_release_authorization=False)

if __name__=='__main__':print(json.dumps(verify()))
