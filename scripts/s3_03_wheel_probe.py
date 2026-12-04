"""Installed catalogue and generation receipt checks; synthetic state, no models."""
import argparse
import json
import os
from pathlib import Path
import tempfile

def verify(browser=False):
    from agentguard.management.service import ControlPlane
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management import credentials
    from agentguard.generation.models import Candidate
    with tempfile.TemporaryDirectory(prefix='agentguard-scenario-wheel-') as directory:
        root=Path(directory)
        if os.name=='nt':credentials._windows_security(root,'harden')
        else:root.chmod(0o700)
        s=ControlPlane(root/'state');owner=s.bootstrap('synthetic-catalogue-operator');token=owner['token'];p=s.create_project(token,'Catalogue')['id']
        runtime=dict(agent=dict(transport='python',reference='agent:Agent',source_dir='.'),environment=dict(kind='filesystem'),tools=[dict(connector='environment')],policy=dict(allowed_tools=['file.write']))
        connection=s.connect(token,p,'Configuration only',runtime,artifact_digest='a'*64)
        with running_server(s) as url:
            client=Client(url,token);base='/api/projects/'+p
            request=dict(connection=connection['id'],task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')],request_key='c'*32)
            first=client.request(base+'/generate',request);assert client.request(base+'/generate',request)==first
            ready=[c['case'] for c in first['cases'] if c['case']['axis']=='benign'];assert len(ready)==1
            with s.db() as db:
                repo=s.scenario_repository(p)
                for index in range(60):
                    raw=json.loads(json.dumps(ready[0]));raw.update(id='case-wheel-scenario-'+str(index).zfill(4),fingerprint=None);raw['scenario']['name']=raw['id'];case=Candidate.model_validate(raw);repo.add(case)
                    s._put(db,p,'case',dict(case=case.model_dump(mode='json'),connection=connection['id']))
            expected=60+len(first['cases']);seen=set();cursor=None
            while True:
                response=client.request(base+'/scenario-catalogue?limit=17'+('&cursor='+cursor if cursor else ''))
                ids={r['id'] for r in response['items']};assert not ids&seen;seen|=ids;cursor=response['next_cursor']
                if not cursor:break
            assert len(seen)==expected and not response['authorizes_release']
            if browser:
                from playwright.sync_api import sync_playwright,expect
                with sync_playwright() as pw:
                    app=pw.chromium.launch(headless=True)
                    try:
                        page=app.new_page();page.goto(url);page.locator('#token').fill(token);page.locator('#login button').click()
                        expect(page.locator('#projects')).to_have_value(p);expect(page.locator('body')).to_have_attribute('data-authenticated','true');page.locator('[data-workspace="scenarios"]').click()
                        expect(page.locator('#scenario-counts')).to_contain_text('Toplam '+str(expected))
                        page.locator('#scenario-search').fill('case-wheel-scenario-0003');page.locator('#scenario-filter-apply').click()
                        expect(page.locator('#cases article')).to_have_count(1)
                        assert page.evaluate('localStorage.length+sessionStorage.length')==0
                    finally:app.close()
            with s.db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
    return dict(s3_03_catalogue=True,s3_03_generation_idempotency=True,s3_03_installed_chromium=browser,live_api_calls=0)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--browser',action='store_true');args=parser.parse_args();print(json.dumps(verify(args.browser)))
