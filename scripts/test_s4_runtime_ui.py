"""Real HTTP/Chromium metadata projection; no execution button or auto invocation.
PYTEST_DONT_REWRITE: credentials and canonical report remain private.
"""
import json,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from scripts.test_s3_workspace_ui import workspace_ui
from scripts.test_s4_discovery_ui import open_status
pytestmark=pytest.mark.integration

@pytest.mark.parametrize('viewport',[(1440,1000),(390,844)])
def test_existing_evidence_upload_and_runtime_view(workspace_ui,viewport):
    from playwright.sync_api import expect
    page,s,o,p,j,report,url=workspace_ui
    page.set_viewport_size(dict(width=viewport[0],height=viewport[1]));open_status(page);page.locator('#discovery-refresh').click()
    panel=page.locator('#runtime-observations');expect(panel).to_be_attached();panel.locator('summary').first.click()
    expect(page.locator('#runtime-job option[value="'+j['id']+'"]')).to_be_attached()
    page.locator('#runtime-job').select_option(j['id'])
    page.locator('#runtime-report').set_input_files(dict(name='synthetic-canonical.json',mimeType='application/json',buffer=json.dumps(report).encode()))
    page.locator('#runtime-disclosure').check()
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/runtime-observations')) as response:
        page.locator('#runtime-observation-form button').click()
    accepted=response.value
    assert accepted.ok,dict(stage='observation_upload',status=accepted.status,error=accepted.json().get('error'))
    output=page.locator('#runtime-observation-output');expect(output).to_contain_text('Runtime observation')
    expect(output).to_contain_text(j['id']);expect(output).to_contain_text('net_mutation')
    assert 'worker_output' not in output.inner_text() and 'arguments' not in output.inner_text()
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    assert page.evaluate('localStorage.length+sessionStorage.length')==0
    shots=Path('artifacts/s4-05-screenshots');shots.mkdir(parents=True,exist_ok=True)
    page.screenshot(path=str(shots/('runtime-desktop.png' if viewport[0]>600 else 'runtime-mobile.png')),full_page=True)
    with s.status_db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==1

def test_runtime_safe_dom_and_logout_clear(workspace_ui):
    from playwright.sync_api import expect
    page,*_=workspace_ui;open_status(page);page.locator('#discovery-refresh').click()
    expect(page.locator('#runtime-observations')).to_be_attached()
    page.evaluate('''()=>{const output=document.createElement('div');output.id='runtime-xss';document.body.append(output);renderRuntimeObservation(output,{id:'id',binding:{connection:'c',job:'<img src=x onerror=alert(1)>'},validity:'current',behavioral_evidence:false,authorizes_release:false,coverage_complete:false,cases:[],inventory:{coverage:[],findings:[]}},'c','id');}''')
    expect(page.locator('#runtime-xss')).to_contain_text('<img')
    assert page.locator('#runtime-xss img').count()==0
    page.locator('#runtime-xss').evaluate('(e)=>e.remove()');page.locator('#logout').click()
    expect(page.locator('#runtime-observations')).to_have_count(0)

def test_late_runtime_response_cannot_cross_logout(workspace_ui):
    from playwright.sync_api import expect
    page,*_=workspace_ui;open_status(page);page.locator('#discovery-refresh').click();expect(page.locator('#runtime-observation-form')).to_be_attached()
    held=[]
    def hold(route):held.append((route,route.fetch()));page.evaluate('()=>globalThis.runtimeHeld=true')
    page.route('**/runtime-observations?limit=20',hold)
    page.locator('#discovery-refresh').click();page.wait_for_function('()=>globalThis.runtimeHeld===true')
    page.locator('#logout').click()
    for route,response in held:route.fulfill(response=response)
    expect(page.locator('#runtime-observations')).to_have_count(0)
