"""Installed-runtime status and private cache inspection, synthetic data only."""
import json
import os
from pathlib import Path
import tempfile


def verify():
    from agentguard.management.service import ControlPlane
    from agentguard.management import credentials as secure
    from agentguard.management.cache import EvidenceCache
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    with tempfile.TemporaryDirectory(prefix='agentguard-status-wheel-') as directory:
        root=Path(directory)
        if os.name=='nt':secure._windows_security(root,'harden')
        else:root.chmod(0o700)
        service=ControlPlane(root/'state');owner=service.bootstrap('synthetic-operator')
        project=service.create_project(owner['token'],'Status fixture')['id']
        invite=service.enroll_runner(owner['token'],project,'Status runner')
        worker=service.exchange_enrollment(invite['enrollment_token'])
        with running_server(service) as url:
            client=Client(url,worker['runner_token'])
            assert client.request('/api/runner/status')['status']['connection']=='unverified'
            assert client.request('/api/runner/ping',{})['status']['execution']=='idle'
            cache=EvidenceCache(root/'cache',server=url,credential=client.token)
            before=sorted(p.name for p in cache.root.iterdir())
            result=EvidenceCache.inspect(cache.root,server=url,credential=client.token)
            assert result==dict(state='clear',records=[],recovery_required=False)
            assert sorted(p.name for p in cache.root.iterdir())==before
            assert not client.request('/api/runner/status')['status']['authorizes_release']
        with service.status_db() as db:
            assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
    return dict(s2_06_status=True,s2_06_private_inspection=True,live_api_calls=0)


if __name__=='__main__':print(json.dumps(verify()))
