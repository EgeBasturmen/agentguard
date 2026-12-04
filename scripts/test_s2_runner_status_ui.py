"""Real Chromium status snapshots; synthetic state only.
PYTEST_DONT_REWRITE: never render fixture credentials on assertion failure.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
import pytest
from scripts.workspace_ui_support import view
from test_phase7_workflow import setup_project
from test_phase7_queue import runner
from scripts.sprint1_verification_support import secure_fixture_directory

pytestmark=pytest.mark.integration


@pytest.mark.parametrize('legacy',[False,True])
def test_real_chromium_runner_status_readonly_and_legacy(tmp_path,legacy):
    from playwright.sync_api import sync_playwright,expect
    from agentguard.management.http import running_server
    secure_fixture_directory(tmp_path)
    service,owner,project=setup_project(tmp_path);now=service.clock();service.clock=lambda:now
    worker=runner(service,owner,project)
    if legacy:
        original=service.runners
        service.runners=lambda *args:[{k:v for k,v in row.items() if k!='status'} for row in original(*args)]
    requests=[]
    with running_server(service) as url,sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        try:
            page=browser.new_page();page.on('request',lambda r:requests.append((r.method,r.url)))
            page.goto(url);page.locator('#token').fill(owner);page.locator('#login button').click();view(page,'runners')
            card=page.locator('[data-runner="'+worker['id']+'"]')
            expect(card).to_contain_text('Legacy server' if legacy else 'connection: unverified')
            requests.clear()
            with page.expect_response(lambda r:r.url.endswith('/runners')):
                page.locator('#refresh-runners').click()
            assert not any(method=='POST' for method,path in requests)
            if not legacy:
                service.runner_ping(worker['runner_token'])
                page.locator('#refresh-runners').click();expect(card).to_contain_text('execution: idle')
                service.clock=lambda:now+31
                page.locator('#refresh-runners').click();expect(card).to_contain_text('connection: disconnected')
                service.revoke_runner(owner,project,worker['id'])
                page.locator('#refresh-runners').click();expect(card).to_contain_text('authorization: revoked')
            assert worker['runner_token'] not in page.locator('body').inner_text()
            page.locator('#logout').click();expect(page.locator('#runner-status')).to_be_empty()
        finally:browser.close()


def test_project_switch_discards_delayed_runner_response_and_escapes_dom(tmp_path):
    from playwright.sync_api import sync_playwright,expect
    from agentguard.management.http import running_server
    secure_fixture_directory(tmp_path)
    service,owner,first=setup_project(tmp_path)
    second=service.create_project(owner,'Second isolated project')['id']
    invite=service.enroll_runner(owner,first,'<img src=x onerror="window.s2Probe=1">')
    a=service.exchange_enrollment(invite['enrollment_token']);b=runner(service,owner,second)
    delayed=[]
    with running_server(service) as url,sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        try:
            page=browser.new_page();page.goto(url)
            page.locator('#token').fill(owner);page.locator('#login button').click();view(page,'runners')
            page.locator('#projects').select_option(first)
            expect(page.locator('[data-runner="'+a['id']+'"]')).to_be_visible()
            assert page.locator('#runner-status img').count()==0
            assert page.evaluate('window.s2Probe') is None
            old=service.runners(owner,first)
            page.route('**/api/projects/'+first+'/runners',lambda route:delayed.append(route))
            with page.expect_request(lambda r:r.url.endswith('/'+first+'/runners')):
                page.locator('#refresh-runners').click()
            page.locator('#projects').select_option(second)
            expect(page.locator('[data-runner="'+b['id']+'"]')).to_be_visible()
            assert len(delayed)==1
            with page.expect_response(lambda r:r.url.endswith('/'+first+'/runners')):
                delayed[0].fulfill(json=old)
            # Drain the response JSON and promise continuations without a sleep.
            page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
            expect(page.locator('[data-runner="'+a['id']+'"]')).to_have_count(0)
            expect(page.locator('[data-runner="'+b['id']+'"]')).to_be_visible()
            page.locator('#logout').click();expect(page.locator('#runner-status')).to_be_empty()
        finally:browser.close()
