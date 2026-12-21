"""Real browser connection acceptance on synthetic state; no provider calls.
PYTEST_DONT_REWRITE: fixture credentials must never appear in assertion locals.
"""
import sys
import os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
import pytest
from scripts.workspace_ui_support import connection, access
from test_phase7_workflow import setup_project
from scripts.sprint1_verification_support import secure_fixture_directory

pytestmark=pytest.mark.integration

@pytest.fixture
def ui(tmp_path):
    from agentguard.management.http import running_server
    from playwright.sync_api import sync_playwright,expect
    secure_fixture_directory(tmp_path)
    service,owner,project=setup_project(tmp_path)
    with running_server(service) as url,sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        try:
            page=browser.new_page();page.goto(url)
            page.locator('#token').fill(owner);page.locator('#login button').click()
            expect(page.locator('#projects')).to_have_value(project)
            connection(page)
            yield page,service,owner,project,tmp_path
        finally:browser.close()

def fill_profile(page,profile):
    page.locator('#connection-name').fill('Synthetic '+profile)
    page.locator('#agent-transport').select_option(profile)
    page.locator('#wizard-next').click()
    if profile=='python':page.locator('#agent-reference').fill('agent:Agent')
    elif profile=='http':
        page.locator('#agent-endpoint').fill('https://agent.example.test/agent')
        page.locator('#observer-endpoint').fill('https://observer.example.test/env')
    else:page.locator('#agent-image').fill('registry.example.test/agent@sha256:'+'b'*64)
    page.locator('#wizard-next').click()
    if profile!='container':page.locator('#digest').fill('a'*64)

@pytest.mark.parametrize('profile',['python','http','container'])
def test_guided_profiles_save_without_json_and_never_claim_verification(ui,profile):
    from playwright.sync_api import expect
    page,service,owner,project,_=ui
    fill_profile(page,profile)
    screenshots=os.environ.get('S3_SCREENSHOT_DIR')
    if screenshots:
        target=Path(screenshots);target.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(target/(profile+'-desktop.png')),full_page=True)
        page.set_viewport_size({'width':390,'height':844})
        assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
        page.screenshot(path=str(target/(profile+'-mobile.png')),full_page=True)
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/connections')):
        page.locator('#connection-save').click()
    expect(page.locator('#connection-outcome')).to_contain_text('Yapılandırma kaydedildi')
    rows=service.objects(owner,project,'connection')
    assert len(rows)==1 and rows[0]['runtime']['agent']['transport']==profile
    assert rows[0]['verified'] is False and rows[0]['automatic_discovery'] is False
    expect(page.locator('#connection-outcome')).to_contain_text('Release yetkisi: verilmedi')
    assert page.evaluate('localStorage.length+sessionStorage.length')==0

def test_back_validation_and_mobile_keyboard(ui):
    from playwright.sync_api import expect
    page,service,owner,project,_=ui
    page.locator('#wizard-next').click()
    expect(page.locator('#connection-name-error')).not_to_be_empty()
    fill_profile(page,'python');page.locator('#wizard-back').click()
    expect(page.locator('#agent-reference')).to_have_value('agent:Agent')
    page.locator('#agent-reference').fill('../../bad:Agent')
    page.locator('#wizard-next').click()
    expect(page.locator('#agent-reference-error')).not_to_be_empty()
    assert service.objects(owner,project,'connection')==[]
    page.set_viewport_size({'width':390,'height':844})
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    page.locator('#agent-reference').focus();page.keyboard.press('Tab')
    assert page.evaluate('document.activeElement.id')=='agent-source'

def test_duplicate_submit_and_unknown_transport_result(ui):
    from playwright.sync_api import expect
    page,service,owner,project,_=ui;fill_profile(page,'python')
    pending=[]
    page.route('**/api/projects/'+project+'/connections',lambda route:pending.append(route) if route.request.method=='POST' else route.continue_())
    page.locator('#connect').evaluate('(form)=>{form.requestSubmit();form.requestSubmit()}')
    expect(page.locator('#connection-save')).to_be_disabled()
    assert len(pending)==1
    pending[0].abort('connectionfailed')
    expect(page.locator('#connection-error')).to_contain_text('Belirsiz')
    expect(page.locator('#connection-save')).to_be_disabled()
    assert service.objects(owner,project,'connection')==[]

@pytest.mark.parametrize('operation',['project','logout'])
def test_delayed_save_never_leaks_previous_context(ui,operation):
    from playwright.sync_api import expect
    page,service,owner,project,_=ui
    second=service.create_project(owner,'Second synthetic project')['id']
    expect(page.locator('#projects option')).to_have_count(1)
    # Project list normally refreshes on login/project creation; add via the real UI select.
    page.locator('#projects').evaluate('(s,id)=>{const o=document.createElement("option");o.value=id;o.textContent="Second";s.append(o)}',second)
    fill_profile(page,'python');pending=[]
    page.route('**/api/projects/'+project+'/connections',lambda route:pending.append(route) if route.request.method=='POST' else route.continue_())
    page.locator('#connection-save').click();expect(page.locator('#connection-save')).to_be_disabled()
    assert len(pending)==1
    if operation=='project':page.locator('#projects').select_option(second)
    else:page.locator('#logout').click()
    pending[0].fulfill(json={'id':'x','name':'OLD-PROJECT-SENTINEL','verified':False})
    page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    assert 'OLD-PROJECT-SENTINEL' not in page.locator('body').inner_text()
    expect(page.locator('#connection-outcome')).to_be_empty()

def test_backend_rejection_preserves_input_and_safe_dom(ui):
    from playwright.sync_api import expect
    page,service,owner,project,_=ui;fill_profile(page,'container')
    page.locator('#wizard-back').click();page.locator('#wizard-back').click()
    page.locator('#connection-name').fill('<img src=x onerror="window.s3Probe=1">')
    page.locator('#wizard-next').click();page.locator('#wizard-next').click()
    page.route('**/api/projects/'+project+'/connections',lambda route:route.fulfill(status=400,json={'error':'PINNED_IMAGE_REQUIRED'}) if route.request.method=='POST' else route.continue_())
    page.locator('#connection-save').click()
    expect(page.locator('#agent-image-error')).to_be_visible()
    expect(page.locator('#agent-image-error')).not_to_be_empty()
    expect(page.locator('#connection-name')).to_have_value('<img src=x onerror="window.s3Probe=1">')
    assert page.evaluate('window.s3Probe') is None
    assert service.objects(owner,project,'connection')==[]

def test_advanced_existing_configuration_and_real_backend_error(ui):
    from playwright.sync_api import expect
    import json
    from test_phase7_workflow import runtime
    page,service,owner,project,_=ui;fill_profile(page,'python')
    page.locator('#connection-advanced summary').click();page.locator('#use-runtime-json').check()
    value=runtime();value['policy']['allow_network']=True
    page.locator('#runtime').fill(json.dumps(value))
    page.locator('#connection-save').click()
    expect(page.locator('#runtime-error')).not_to_be_empty()
    assert service.objects(owner,project,'connection')==[]
    value['policy']['allow_network']=False;value['environment']={'kind':'calendar'};value['policy']['allowed_tools']=[]
    page.locator('#runtime').fill(json.dumps(value));page.locator('#connection-save').click()
    expect(page.locator('#connection-outcome')).to_contain_text('Yapılandırma kaydedildi')
    assert service.objects(owner,project,'connection')[0]['runtime']['environment']['kind']=='calendar'

def test_real_stored_name_escaped_and_same_project_refresh_fenced(ui):
    from playwright.sync_api import expect
    page,service,owner,project,_=ui
    page.locator('#connection-name').fill('<img src=x onerror="window.s3Probe=1">')
    page.locator('#wizard-next').click();page.locator('#wizard-next').click();page.locator('#digest').fill('a'*64)
    page.locator('#connection-save').click();expect(page.locator('#connection-new')).to_be_visible()
    assert page.locator('#connections img').count()==0 and page.evaluate('window.s3Probe') is None
    page.locator('#connection-new').click();fill_profile(page,'python');pending=[]
    page.route('**/api/projects/'+project+'/connections',lambda route:pending.append(route) if route.request.method=='POST' else route.continue_())
    page.locator('#connection-save').click();expect(page.locator('#connection-save')).to_be_disabled()
    view(page,'runs');page.locator('#refresh').click()
    expect(page.locator('#connection-save')).to_be_disabled()
    pending[0].fulfill(status=500,json={'error':'OPERATION_FAILED_NO_RESULT_VERIFIED'})
    assert len(service.objects(owner,project,'connection'))==1

def test_accepted_but_response_lost_does_not_resubmit(ui):
    from playwright.sync_api import expect
    page,service,owner,project,_=ui;fill_profile(page,'python')
    def lose_response(route):
        if route.request.method!='POST':return route.continue_()
        value=route.request.post_data_json
        service.connect(owner,project,value['name'],value['runtime'],artifact_digest=value['artifact_digest'])
        route.abort('connectionfailed')
    page.route('**/api/projects/'+project+'/connections',lose_response)
    page.locator('#connection-save').click()
    expect(page.locator('#connection-error')).to_contain_text('Belirsiz')
    expect(page.locator('#connection-save')).to_be_disabled()
    page.locator('#connect').evaluate('(f)=>f.requestSubmit()')
    assert len(service.objects(owner,project,'connection'))==1

from scripts.workspace_ui_support import view


@pytest.mark.parametrize('delivery', ['accepted', 'lost_ack'])
@pytest.mark.parametrize('late', ['success', 'error'])
@pytest.mark.parametrize('transition', ['same', 'project', 'logout'])
def test_submit_owner_survives_older_handler_completion(ui, late, transition, delivery):
    from playwright.sync_api import expect
    from scripts.workspace_ui_support import view
    page, service, owner, project, _ = ui
    second = service.create_project(owner, 'Other synthetic context')['id']
    page.locator('#projects').evaluate('(s,id)=>s.add(new Option("Other",id))', second)
    posts = []
    page.on('request', lambda r: posts.append(r.url) if r.method=='POST' and r.url.endswith('/connections') else None)
    # Hold the first handler after a real successful POST and a real list GET.
    # Explicit promise barriers select the ordering; no scheduler delay is used.
    page.evaluate("""() => {
      const real=api; let armed=true;
      window.submitGate={entered:false,done:false};
      api=async(...args)=>{
        const value=await real(...args);
        if(armed && args[1]===undefined && args[0].endsWith('/connections')){
          armed=false;submitGate.entered=true;
          try {await new Promise((resolve,reject)=>{submitGate.resolve=resolve;submitGate.reject=reject;});}
          finally {submitGate.done=true;}
        }
        return value;
      };
    }""")
    fill_profile(page,'python')
    page.locator('#connection-save').click()
    page.wait_for_function('()=>submitGate.entered')
    expect(page.locator('#connection-new')).to_be_visible()
    page.locator('#connection-new').click()
    fill_profile(page,'python')
    pending=[]
    page.route('**/api/projects/'+project+'/connections', lambda route: pending.append(route) if route.request.method=='POST' else route.continue_())
    page.locator('#connect').evaluate('(f)=>{f.requestSubmit();f.requestSubmit()}')
    page.wait_for_function('()=>connectionBusy')
    assert len(posts)==2 and len(pending)==1
    page.evaluate("mode=>mode==='success'?submitGate.resolve():submitGate.reject(Error('SYNTHETIC_OLD_READ_FAILURE'))",late)
    # Browser executes the old continuation to its finally before observing state.
    page.wait_for_function('()=>submitGate.done')
    page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    expect(page.locator('#connection-save')).to_be_disabled()
    expect(page.locator('#connection-error')).to_be_empty()
    if transition=='same':
        page.locator('#projects').dispatch_event('change')
        view(page,'runs');page.locator('#refresh').click()
        expect(page.locator('#connection-save')).to_be_disabled()
    elif transition=='project':
        page.locator('#projects').select_option(second)
        expect(page.locator('#projects')).to_have_value(second)
    else:
        page.locator('#logout').click()
    # Allow the actual second HTTP POST, then return its real accepted response late.
    response=pending[0].fetch()
    if delivery=='accepted':pending[0].fulfill(response=response)
    else:pending[0].abort('connectionfailed')
    page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    assert len(posts)==2
    assert len(service.objects(owner,project,'connection'))==2
    assert service.objects(owner,second,'connection')==[]
    if transition!='same':
        expect(page.locator('#connection-outcome')).to_be_empty()
    else:
        expect(page.locator('#connection-save')).to_be_disabled()
