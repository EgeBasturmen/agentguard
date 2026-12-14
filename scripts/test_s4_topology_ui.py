"""Real private-runner source, HTTP lifecycle and text-only topology UI."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from scripts.test_s3_workspace_ui import workspace_ui
from scripts.test_s4_discovery_ui import open_status
pytestmark=pytest.mark.integration

@pytest.mark.parametrize('viewport',[(1440,1000),(390,844)])
def test_real_topology_view_is_potential_and_has_no_private_literals(workspace_ui,tmp_path,viewport):
    from playwright.sync_api import expect
    from test_s4_topology import topology_claim
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.http import running_server
    from agentguard.management.runner import PrivateRunner
    from agentguard.management.client import Client
    page,*_=workspace_ui;state=tmp_path/'topology';state.mkdir();secure_fixture_directory(state)
    s,o,p,w,root,_,_=topology_claim(state,queue=False)
    with running_server(s) as url:
        page.set_viewport_size(dict(width=viewport[0],height=viewport[1]));page.goto(url)
        page.locator('#token').fill(o);page.locator('#login button').click();expect(page.locator('#projects')).to_have_value(p)
        open_status(page);page.locator('#discovery-analyze').click();expect(page.locator('#discovery-rows')).to_contain_text('Bekliyor')
        worker=PrivateRunner(Client(url,w['runner_token']),source_root=root,cache_root=state/'cache',inspect_sources=True,discover_sources=True,discover_topology=True)
        worker.inspection_session='b'*32;assert worker.run_once()['accepted']
        page.locator('#discovery-refresh').click();page.get_by_role('button',name='Statik analiz bulgularını göster').click()
        panel=page.locator('.discovery-topology');expect(panel).to_contain_text('handoff');expect(panel).to_contain_text('filesystem.delete')
        expect(panel).to_contain_text('Bağlı tool');expect(panel).to_contain_text('gerçek etki veya aktarım gözlenmedi')
        assert 'PRIVATE_PATH' not in panel.inner_text() and 'SOURCE_MUST_NOT_EXECUTE' not in panel.inner_text()
        assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
        assert page.evaluate('localStorage.length+sessionStorage.length')==0
        shots=Path('artifacts/s4-04-screenshots');shots.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(shots/('topology-desktop.png' if viewport[0]>600 else 'topology-mobile.png')),full_page=True)

def test_topology_metadata_uses_safe_dom_and_context_is_cleared(workspace_ui):
    from playwright.sync_api import expect
    page,*_=workspace_ui;open_status(page)
    page.evaluate('''()=>{const output=document.createElement('div');document.body.append(output);renderTopology(output,{adapters:[{id:'agentguard.python_topology',version:'1.0.0'}],agents:[{id:'a',kind:'definition',evidence:[]}],edges:[],capabilities:[],findings:[{kind:'python.topology_node',subject:'a',value:{framework:'<img src=x onerror=alert(1)>'}}]});output.id='topology-xss-test';}''')
    expect(page.locator('#topology-xss-test')).to_contain_text('<img')
    assert page.locator('#topology-xss-test img').count()==0
    page.locator('#topology-xss-test').evaluate('(n)=>n.remove()')
    page.locator('#logout').click();expect(page.locator('#discovery-rows')).to_be_empty()
