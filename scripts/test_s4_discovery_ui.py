"""Synthetic core-status UI only; never a framework-discovery success demo.
PYTEST_DONT_REWRITE: synthetic credentials must not appear in assertion locals.
"""
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from scripts.test_s3_workspace_ui import workspace_ui
pytestmark=pytest.mark.integration


def open_status(page):
    from playwright.sync_api import expect
    from scripts.workspace_ui_support import view
    # Project selection/connection options precede completion of bootstrap. Wait
    # for its actual navigation before opening the mobile menu, which bootstrap
    # legitimately closes. No delay or timeout extension is needed.
    expect(page.locator('body')).to_have_attribute('data-workspace-view','overview')
    view(page,'agents')
    page.locator('#discovery-operations > summary').click()


def test_core_ui_is_explicitly_unavailable_not_zero_config(workspace_ui):
    from playwright.sync_api import expect
    page,*_=workspace_ui;open_status(page)
    expect(page.locator('#discovery-operations')).to_contain_text('runner --inspect-sources --discover-sources')
    page.locator('#discovery-refresh').click()
    expect(page.locator('#discovery-state')).to_contain_text('Kayıtlı keşif işlemi yok')
    assert page.locator('#discovery-operations [data-discovery-start]').count()==0


def test_static_request_requires_registered_source_and_explicit_action(workspace_ui):
    from playwright.sync_api import expect
    page,*_=workspace_ui;open_status(page)
    # Existing fixture is a manual connection, not a runner-registered source.
    page.locator('#discovery-analyze').click()
    expect(page.locator('#discovery-state')).to_contain_text('DISCOVERY_SOURCE_REGISTRATION_REQUIRED')


@pytest.mark.parametrize('viewport',[(1440,1000),(390,844)])
def test_real_static_producer_request_and_findings(workspace_ui,tmp_path,viewport):
    from playwright.sync_api import expect
    from test_s4_static_python import production_claim
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    page,*_=workspace_ui
    state=tmp_path/'static';state.mkdir();secure_fixture_directory(state)
    s,owner,project,runner,root,_,_=production_claim(state,queue=False)
    with running_server(s) as url:
        page.set_viewport_size(dict(width=viewport[0],height=viewport[1]))
        page.goto(url);page.locator('#token').fill(owner);page.locator('#login button').click()
        expect(page.locator('#projects')).to_have_value(project)
        open_status(page)
        page.locator('#discovery-analyze').click()
        expect(page.locator('#discovery-rows')).to_contain_text('Bekliyor')
        worker=PrivateRunner(Client(url,runner['runner_token']),source_root=root,cache_root=state/'cache',inspect_sources=True,discover_sources=True)
        worker.inspection_session='b'*32
        assert worker.run_once()['accepted'] is True
        page.locator('#discovery-refresh').click()
        page.get_by_role('button',name='Statik analiz bulgularını göster').click()
        expect(page.locator('#discovery-rows')).to_contain_text('python.construction')
        expect(page.locator('#discovery-rows')).to_contain_text('agentguard.static_python')
        expect(page.locator('#discovery-rows')).to_contain_text('runtime_behavior_unobserved')
        assert page.evaluate('localStorage.length+sessionStorage.length')==0
        assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
        screenshots=Path('artifacts/s4-02-screenshots');screenshots.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(screenshots/('static-desktop.png' if viewport[0]>600 else 'static-mobile.png')),full_page=True)


@pytest.mark.parametrize('viewport',[(1440,1000),(390,844)])
def test_status_states_are_text_only_and_do_not_authorize_release(workspace_ui,viewport):
    from playwright.sync_api import expect
    page,*_=workspace_ui;page.set_viewport_size(dict(width=viewport[0],height=viewport[1]))
    open_status(page)
    rows=[dict(state=state,validity='stale' if state=='completed' else 'unknown',authorizes_release=False,behavioral_evidence=False,coverage_complete=False) for state in ['queued','inspecting','completed','failed','cancelled','expired']]
    page.route('**/discoveries?limit=25',lambda route:route.fulfill(json=dict(items=rows,has_more=False)))
    page.locator('#discovery-refresh').click();expect(page.locator('#discovery-rows article')).to_have_count(6)
    expect(page.locator('#discovery-rows')).to_contain_text('Tarihsel / kaynak bağı eski')
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    target=Path('artifacts/s4-01-screenshots');target.mkdir(exist_ok=True)
    page.screenshot(path=str(target/('discovery-desktop.png' if viewport[0]>600 else 'discovery-mobile.png')),full_page=True)


@pytest.mark.parametrize('mode',['legacy','invalid','denied'])
def test_unverified_response_never_becomes_success(workspace_ui,mode):
    from playwright.sync_api import expect
    page,*_=workspace_ui;open_status(page)
    def respond(route):
        if mode=='legacy':route.fulfill(status=404,json={'error':'NOT_FOUND'})
        elif mode=='denied':route.fulfill(status=403,json={'error':'DENIED'})
        else:route.fulfill(json={'items':[{'state':'<img src=x onerror=alert(1)>'}],'has_more':False})
    page.route('**/discoveries?limit=25',respond);page.locator('#discovery-refresh').click()
    expect(page.locator('#discovery-state')).to_contain_text('desteklemiyor' if mode=='legacy' else 'doğrulanamadı')
    assert page.locator('#discovery-rows img').count()==0


def test_late_discovery_response_cannot_survive_logout(workspace_ui):
    from playwright.sync_api import expect
    page,*_=workspace_ui;open_status(page);held=[]
    def hold(route):held.append(route);page.evaluate('globalThis.discoveryHeld=true')
    page.route('**/discoveries?limit=25',hold);page.locator('#discovery-refresh').click()
    page.wait_for_function('globalThis.discoveryHeld===true');page.locator('#logout').click()
    held[0].fulfill(json={'items':[dict(state='completed',validity='current',authorizes_release=False,behavioral_evidence=False,coverage_complete=False)],'has_more':False})
    expect(page.locator('#discovery-rows article')).to_have_count(0)
    assert page.evaluate('localStorage.length+sessionStorage.length')==0


@pytest.mark.parametrize('viewport',[(1440,1000),(390,844)])
def test_real_tool_inventory_and_potential_effects_are_not_runtime_proof(workspace_ui,tmp_path,viewport):
    from playwright.sync_api import expect
    from test_s4_tools import tool_claim
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.discovery.producer import inspect_claim
    from agentguard.management.http import running_server
    page,*_=workspace_ui
    root=tmp_path/'tools';root.mkdir();secure_fixture_directory(root)
    s,owner,project,runner,source,operation,claim=tool_claim(root)
    result=inspect_claim(source,claim)
    receipt=s.finish_discovery(runner['runner_token'],operation=operation['id'],lease=claim['lease'],result=result)
    with running_server(s) as url:
        page.set_viewport_size(dict(width=viewport[0],height=viewport[1]))
        page.goto(url);page.locator('#token').fill(owner);page.locator('#login button').click()
        expect(page.locator('#projects')).to_have_value(project);open_status(page)
        with page.expect_response(lambda response:response.request.method=='GET' and '/projects/'+project+'/' in response.url and response.url.endswith('/discoveries?limit=25')) as refreshed:
            page.locator('#discovery-refresh').click()
        listing=refreshed.value.json()
        assert refreshed.value.ok and {row['id'] for row in listing['items']}=={operation['id']}
        selected=next(row for row in listing['items'] if row['id']==operation['id'])
        assert selected['state']=='completed' and selected['revision']==receipt['revision']
        # Runtime upload adds another button inside discovery-rows. Wait until
        # both tasks exist, then target the bound static action by exact name.
        expect(page.locator('#runtime-observation-form')).to_be_attached()
        expect(page.locator('#discovery-rows > article')).to_have_count(1)
        page.get_by_role('button',exact=True,name='Statik analiz bulgularını göster').click()
        expect(page.locator('#discovery-rows')).to_contain_text('Tool envanteri')
        expect(page.locator('#discovery-rows')).to_contain_text('filesystem.delete')
        expect(page.locator('#discovery-rows')).to_contain_text('runtime gozlemi')
        assert 'SECRET_CANARY' not in page.locator('#discovery-rows').inner_text()
        assert 'PRIVATE_SOURCE_PATH' not in page.locator('#discovery-rows').inner_text()
        assert page.evaluate('localStorage.length+sessionStorage.length')==0
        assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
        images=Path('artifacts/s4-03-screenshots');images.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(images/('tools-desktop.png' if viewport[0]>600 else 'tools-mobile.png')),full_page=True)
