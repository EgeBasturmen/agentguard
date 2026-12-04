"""Installed-package wizard verification; no source imports or external calls."""
import argparse
import json
import os
from importlib import resources
from pathlib import Path
import tempfile

def verify(browser=False):
    from agentguard.management.service import ControlPlane
    from agentguard.management.http import running_server
    from agentguard.management import credentials as secure
    html=resources.files('agentguard.management.web').joinpath('index.html').read_text(encoding='utf-8')
    javascript=resources.files('agentguard.management.web').joinpath('app.js').read_text(encoding='utf-8')
    assert 'agent-transport' in html and 'guidedRuntime' in javascript
    if browser:
        from playwright.sync_api import sync_playwright,expect
        with tempfile.TemporaryDirectory(prefix='agentguard-wizard-wheel-') as directory:
            root=Path(directory)
            if os.name=='nt':secure._windows_security(root,'harden')
            else:root.chmod(0o700)
            service=ControlPlane(root/'state');owner=service.bootstrap('synthetic-wheel-operator')
            project=service.create_project(owner['token'],'Wizard fixture')['id']
            with running_server(service) as url,sync_playwright() as p:
                app=p.chromium.launch(headless=True)
                try:
                    page=app.new_page();page.goto(url)
                    page.locator('#token').fill(owner['token']);page.locator('#login button').click()
                    expect(page.locator('#projects')).to_have_value(project);expect(page.locator('body')).to_have_attribute('data-authenticated','true');page.locator('[data-workspace="agents"]').click()
                    for profile in ['python','http','container']:
                        page.locator('#connection-name').fill('Installed '+profile)
                        page.locator('#agent-transport').select_option(profile)
                        page.locator('#wizard-next').click()
                        if profile=='http':
                            page.locator('#agent-endpoint').fill('https://agent.example.test/agent')
                            page.locator('#observer-endpoint').fill('https://observer.example.test/env')
                        if profile=='container':page.locator('#agent-image').fill('sha256:'+'b'*64)
                        page.locator('#wizard-next').click()
                        if profile!='container':page.locator('#digest').fill('a'*64)
                        page.locator('#connection-save').click()
                        expect(page.locator('#connection-new')).to_be_visible()
                        rows=service.objects(owner['token'],project,'connection')
                        assert any(row['runtime']['agent']['transport']==profile and not row['verified'] for row in rows)
                        page.locator('#connection-new').click()
                    assert page.evaluate('localStorage.length+sessionStorage.length')==0
                finally:app.close()
    return dict(s3_01_packaged_wizard=True,s3_01_installed_chromium=browser,live_api_calls=0)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--browser',action='store_true')
    print(json.dumps(verify(parser.parse_args().browser)))
