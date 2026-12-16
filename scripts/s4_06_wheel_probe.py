"""Installed dashboard assets and readonly, connection-bound API probe."""
import json


def verify():
    import os
    import tempfile
    from pathlib import Path
    from agentguard.management import credentials
    from agentguard.management.service import ControlPlane
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    import urllib.request
    with tempfile.TemporaryDirectory(prefix='agentguard-dashboard-wheel-') as directory:
        root=Path(directory)
        if os.name=='nt':credentials._windows_security(root,'harden')
        else:root.chmod(0o700)
        service=ControlPlane(root/'state')
        owner=service.bootstrap('synthetic-dashboard')['token']
        project=service.create_project(owner,'Synthetic dashboard')['id']
        runtime=dict(agent=dict(transport='python',reference='agent:Agent',source_dir='.'),environment=dict(kind='filesystem'),tools=[dict(connector='environment')],policy=dict(allowed_tools=['file.write']))
        connection=service.connect(owner,project,'Synthetic Python',runtime,artifact_digest='a'*64)
        with service.status_db() as db:
            before={table:[tuple(r) for r in db.execute('SELECT * FROM '+table)] for table in ('objects','jobs','usage','audit')}
        with running_server(service) as url:
            client=Client(url,owner)
            view=client.request('/api/projects/'+project+'/connections/'+connection['id']+'/discovery-dashboard')
            assert view['total']==0 and view['automatic_revision'] is None
            assert view['authorizes_release'] is False and view['agent_invoked'] is False
            jobs=client.request('/api/projects/'+project+'/connections/'+connection['id']+'/observation-jobs')
            assert jobs['items']==[] and jobs['agent_invoked'] is False
            with urllib.request.urlopen(url+'/discovery.js') as response:
                module=response.read().decode('utf8')
            assert 'AGDiscovery' in module and 'Runtime Observations' in module
        with service.status_db() as db:
            assert before=={table:[tuple(r) for r in db.execute('SELECT * FROM '+table)] for table in before}
    return dict(s4_06_installed_dashboard=True,s4_06_readonly_http=True,s4_06_second_execution=False)


if __name__=='__main__':print(json.dumps(verify()))
