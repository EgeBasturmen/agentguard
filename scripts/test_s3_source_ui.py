"""Real Chromium and HTTP runner inspection on isolated, explicitly granted sources.
PYTEST_DONT_REWRITE
"""
import json
import os
from pathlib import Path
import sys
import threading
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
import pytest
from scripts.workspace_ui_support import connection, view
from test_phase7_workflow import setup_project
from test_phase7_queue import runner
from scripts.sprint1_verification_support import secure_fixture_directory

pytestmark=pytest.mark.integration


def test_new_connection_reloads_runner_choices_without_automatic_inspection(source_ui):
    from playwright.sync_api import expect
    page,s,o,p,w,source,done=source_ui
    page.locator('#source-inspect').click()
    expect(page.locator('#source-status')).to_contain_text('Kaynak incelemesi tamamlandı',timeout=30000)
    page.locator('#connection-save').click()
    expect(page.locator('#connection-new')).to_be_visible()
    requests=[]
    page.on('request',lambda request:requests.append((request.method,request.url)))
    page.locator('#connection-new').click()
    expect(page.locator('#source-runner')).to_have_value(w['id'])
    assert not any(method=='POST' and '/source-inspections' in url for method,url in requests)

def test_login_waits_for_client_bootstrap_before_accepting_credentials(tmp_path):
    from playwright.sync_api import sync_playwright, expect
    from agentguard.management.http import running_server
    secure_fixture_directory(tmp_path)
    service, owner, project = setup_project(tmp_path)
    with running_server(service) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            held, requests = [], []
            page.route('**/app.js', lambda route: held.append(route))
            page.on('request', lambda r: requests.append(r.url == url + '/api/projects'))
            with page.expect_request('**/app.js'):
                page.goto(url, wait_until='commit')
            page.locator('#login button').wait_for()
            assert len(held) == 1
            assert page.locator('#login button').is_disabled()
            assert page.locator('#token').is_disabled()
            held.pop().continue_()
            page.locator('#token').fill(owner)
            page.locator('#login button').click()
            expect(page.locator('#projects')).to_have_value(project)
            expect(page.locator('#workspace-overview')).to_be_visible()
            assert sum(requests) == 1
        finally:
            browser.close()


@pytest.fixture
def source_ui(tmp_path):
    from playwright.sync_api import sync_playwright,expect
    from agentguard.management.http import running_server
    from agentguard.management.runner import PrivateRunner
    from agentguard.management.client import Client
    secure_fixture_directory(tmp_path);service,owner,project=setup_project(tmp_path);worker=runner(service,owner,project)
    source=tmp_path/'selected-source';source.mkdir()
    marker=tmp_path/'AGENT_MUST_NOT_EXECUTE'
    (source/'agent.py').write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('executed')\nclass Agent: pass\n",encoding='utf-8')
    (source/'.env').write_text('PRIVATE_SOURCE_SENTINEL',encoding='utf-8')
    stop=threading.Event();done=threading.Event();errors=[]
    with running_server(service) as url,sync_playwright() as playwright:
        private=PrivateRunner(Client(url,worker['runner_token']),source_root=source,cache_root=tmp_path/'cache',inspect_sources=True)
        assert private.run_once() is None
        # Capabilities are registered. Wake the real runner for the committed
        # inspection only, without competing with browser startup for HTTP/SQLite.
        queued = threading.Event()
        def submitted(response):
            if (response.request.method == 'POST' and response.status == 200
                    and response.url == f'{url}/api/projects/{project}/source-inspections'):
                queued.set()

        def loop():
            queued.wait()
            if stop.is_set():
                return
            try:
                result = private.run_once()
                assert result['kind'] == 'source_inspection' and result['state'] == 'completed'
                done.set()
            except Exception as error:
                errors.append(type(error).__name__)
        browser=None
        thread=threading.Thread(target=loop,name='source-ui-runner')
        thread.start()
        try:
            browser=playwright.chromium.launch(headless=True)
            page = browser.new_page()
            page.on('response', submitted)
            page.goto(url)
            expect(page.locator('#login button')).to_be_enabled()
            page.locator('#token').fill(owner)
            with page.expect_response(url + '/api/projects', timeout=5000) as login:
                page.locator('#login button').click()
            assert login.value.status == 200 and login.value.request.method == 'GET'
            expect(page.locator('#projects')).to_have_value(project)
            expect(page.locator('#workspace-overview')).to_be_visible()
            connection(page)
            page.locator('#connection-name').fill('Inspected Python')
            page.locator('#wizard-next').click();page.locator('#allowed-tools').fill('file.write');page.locator('#wizard-next').click()
            expect(page.locator('#source-runner')).to_have_value(worker['id'])
            yield page,service,owner,project,worker,source,done
            assert not marker.exists() and not errors
            with service.db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
        finally:
            stop.set();queued.set();thread.join(timeout=40)
            if browser is not None:browser.close()
            assert not thread.is_alive()


def test_source_fixture_stops_runner_if_browser_launch_fails(tmp_path,monkeypatch):
    from playwright.sync_api import BrowserType

    class LaunchFailure(Exception):
        pass

    observed=[]
    def fail_launch(*args,**kwargs):
        observed.extend(t for t in threading.enumerate() if t.name=='source-ui-runner')
        raise LaunchFailure()

    monkeypatch.setattr(BrowserType,'launch',fail_launch)
    with pytest.raises(LaunchFailure):
        next(source_ui.__wrapped__(tmp_path))
    assert len(observed)==1 and not observed[0].is_alive()

@pytest.mark.parametrize('mobile',[False,True])
def test_real_guided_python_registration_without_hash_copy(source_ui,mobile):
    from playwright.sync_api import expect
    page,s,o,p,w,source,done=source_ui
    if mobile:page.set_viewport_size({'width':390,'height':844})
    expect(page.locator('#digest')).to_be_hidden()
    assert page.locator('#digest').input_value()==''
    page.locator('#source-inspect').click()
    expect(page.locator('#source-status')).to_contain_text('Kaynak incelemesi tamamlandı',timeout=30000)
    assert done.wait(20) and page.locator('#digest').input_value()==''
    shots=os.environ.get('S3_SOURCE_SCREENSHOT_DIR')
    if shots:
        target=Path(shots);target.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(target/('mobile.png' if mobile else 'desktop.png')),full_page=True)
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/connections')) as response:
        page.locator('#connection-save').click()
    body=response.value.request.post_data_json
    assert 'artifact_digest' not in body and body['source_inspection']
    expect(page.locator('#connection-outcome')).to_contain_text('Kaynak kimliği: kaydedildi')
    expect(page.locator('#connection-outcome')).to_contain_text('Release yetkisi: verilmedi')
    saved=s.objects(o,p,'connection');assert len(saved)==1 and not saved[0]['verified']
    assert saved[0]['source_registration']['runner_id']==w['id']
    assert str(source) not in page.locator('body').inner_text() and 'PRIVATE_SOURCE_SENTINEL' not in page.content()
    assert page.evaluate('localStorage.length+sessionStorage.length')==0

@pytest.mark.parametrize('change',['runtime','project','logout'])
def test_late_inspection_result_cannot_cross_configuration_context(source_ui,change):
    from playwright.sync_api import expect
    page,s,o,p,w,source,done=source_ui;held=[]
    def hold(route):
        if route.request.method!='GET':return route.continue_()
        held.append(route)
        page.evaluate('document.documentElement.dataset.inspectionHeld="true"')
    page.route('**/api/projects/'+p+'/source-inspections/*',hold)
    with page.expect_request(lambda request:request.method=='GET' and '/source-inspections/' in request.url):page.locator('#source-inspect').click()
    expect(page.locator('html')).to_have_attribute('data-inspection-held','true')
    assert done.wait(20)
    assert len(held)==1
    inspection_id=held[0].request.url.rsplit('/',1)[1];result=s.source_inspection(o,p,inspection_id)
    assert result['state']=='completed',{'state':result['state'],'error_code':result.get('error_code')}
    if change=='runtime':
        page.locator('#wizard-back').click();page.locator('#allowed-tools').fill('file.read');page.locator('#allowed-tools').press('Tab')
    elif change=='project':
        other=s.create_project(o,'Other project')['id']
        page.locator('#projects').evaluate('(select,id)=>{const option=document.createElement("option");option.value=id;option.textContent="Other";select.append(option)}',other)
        page.locator('#projects').select_option(other)
    else:page.locator('#logout').click()
    held[0].fulfill(json=result)
    page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    assert 'Kaynak incelemesi tamamlandı' not in page.locator('#source-status').inner_text()
    assert s.objects(o,p,'connection')==[]

def test_setup_commands_have_no_tokens_and_are_user_initiated(source_ui):
    from playwright.sync_api import expect
    page,s,o,p,w,source,done=source_ui
    view(page,'runners');page.locator('details:has(> #runner-os) > summary').click()
    for platform in ['windows','posix']:
        page.locator('#runner-os').select_option(platform)
        commands=page.locator('#runner-setup-commands').text_content()
        assert o not in commands and w['runner_token'] not in commands and str(source) not in commands
        assert '--inspect-sources' in commands and '--credential-file' in commands
        assert ('Read-Host' in commands if platform=='windows' else 'umask 077' in commands)
    page.context.grant_permissions(['clipboard-read','clipboard-write'])
    page.locator('#copy-runner-commands').click()
    expect(page.locator('#runner-copy-status')).to_contain_text('Komut şablonu kopyalandı')
    copied=page.evaluate('navigator.clipboard.readText()');expected=page.locator('#runner-setup-commands').text_content()
    assert copied.replace('\r\n','\n')==expected.replace('\r\n','\n')
    assert not done.is_set()
    view(page,'agents');page.locator('#source-manual').check();expect(page.locator('#digest')).to_be_visible()

from scripts.workspace_ui_support import view
