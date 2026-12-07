"""Synthetic core-status UI only; never a framework-discovery success demo."""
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
    expect(page.locator('#discovery-operations')).to_contain_text('otomatik framework analiz üreticisi yoktur')
    page.locator('#discovery-refresh').click()
    expect(page.locator('#discovery-state')).to_contain_text('Kayıtlı keşif işlemi yok')
    assert page.locator('#discovery-operations [data-discovery-start]').count()==0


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
