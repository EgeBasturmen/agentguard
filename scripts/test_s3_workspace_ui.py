"""Real browser application-shell privacy, history and task boundaries.
PYTEST_DONT_REWRITE: synthetic enrollment values must not appear in assertion locals.
"""
import json,os,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from test_s3_reports import observed_job
from scripts.sprint1_verification_support import secure_fixture_directory
pytestmark=pytest.mark.integration

@pytest.fixture
def workspace_ui(tmp_path):
 from agentguard.management.http import running_server
 from playwright.sync_api import sync_playwright,expect
 secure_fixture_directory(tmp_path);s,o,p,j,raw=observed_job(tmp_path)
 with running_server(s) as url,sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True);page=browser.new_page(viewport=dict(width=1440,height=1000));errors=[];page.on('pageerror',lambda e:errors.append(type(e).__name__))
  try:
   page.goto(url);page.locator('#token').fill(o);page.locator('#login button').click();expect(page.locator('#projects')).to_have_value(p);expect(page.locator('#connections option')).to_have_count(1)
   # Options load before source-runner bootstrap and initial navigation finish.
   # Yield only after that navigation, so mobile-menu assertions exercise a ready
   # workspace rather than racing the legitimate bootstrap menu close.
   expect(page.locator('body')).to_have_attribute('data-workspace-view','overview')
   yield page,s,o,p,j,raw,url
   assert not errors,errors
  finally:page.close();browser.close()

def test_product_probe_distinguishes_terminal_state_from_display_text(workspace_ui):
    from playwright.sync_api import expect
    from scripts.check_s3_product_ui import wait_for_job
    page, service, owner, project, job, _, _ = workspace_ui
    # Keep a real completed row beside a different job whose label also says completed.
    catalogue = service.execution_catalogue(owner, project)
    other = 'a' * 32
    item = dict(catalogue['items'][0], id=other, stored_state='error',
                lifecycle={'status': 'error'}, connection={'name': 'completed'})
    catalogue['items'].append(item)
    page.route('**/execution-catalogue?*', lambda route: route.fulfill(json=catalogue))
    import subprocess
    page.locator('[data-workspace="runs"]').click()
    row = page.locator(f'#runs article[data-run="{other}"]')
    expect(row).to_contain_text('completed')  # the old predicate would succeed
    with subprocess.Popen([sys.executable, '-I', '-c', 'import sys; sys.stdin.read()'],
                          stdin=subprocess.PIPE) as runner:
        try:
            with pytest.raises(AssertionError, match='JOB_ERROR'):
                wait_for_job(page, other, runner)
            wait_for_job(page, job['id'], runner)
        finally:
            runner.stdin.close()


def test_product_probe_exits_on_runner_loss(workspace_ui):
    from scripts.check_s3_product_ui import wait_for_job
    import subprocess
    page, *_ = workspace_ui
    with subprocess.Popen([sys.executable, '-I', '-c', 'raise SystemExit(2)']) as runner:
        assert runner.wait(timeout=5) == 2
        with pytest.raises(AssertionError, match='RUNNER_EXITED'):
            wait_for_job(page, 'b' * 32, runner)


def test_task_views_history_and_reload_never_store_private_context(workspace_ui):
 from playwright.sync_api import expect
 page,s,o,p,j,raw,url=workspace_ui
 page.locator('[data-workspace="overview"]').click();expect(page.locator('#workspace-overview')).to_be_visible();expect(page.locator('[data-overview-metric="connections"]')).to_contain_text('1')
 page.locator('[data-workspace="runners"]').click();expect(page.locator('#enroll')).to_be_visible();expect(page.locator('#connect')).not_to_be_visible()
 page.locator('[data-workspace="agents"]').click();page.locator('#agent-connection-editor > summary').click();expect(page.locator('#connect')).to_be_visible();expect(page.locator('#enroll')).not_to_be_visible()
 page.locator('[data-workspace="regression"]').click();expect(page.locator('#compare')).to_be_visible();expect(page.locator('#runs')).not_to_be_visible()
 page.go_back();expect(page.locator('#connect')).to_be_visible();page.go_forward();expect(page.locator('#compare')).to_be_visible()
 assert page.url==url+'/#regression' and o not in page.url and p not in page.url
 assert page.evaluate('localStorage.length+sessionStorage.length')==0
 assert o not in page.evaluate('JSON.stringify(history.state)')
 page.reload();expect(page.locator('#login')).to_be_visible();expect(page.locator('#compare')).not_to_be_visible()


def test_mobile_shell_has_accessible_menu_and_truthful_overview(workspace_ui):
 from playwright.sync_api import expect
 page,s,o,p,j,raw,url=workspace_ui;page.set_viewport_size(dict(width=390,height=844))
 page.locator('#workspace-menu').click();expect(page.locator('#workspace-menu')).to_have_attribute('aria-expanded','true')
 page.locator('[data-workspace="overview"]').click();expect(page.locator('#workspace-menu')).to_have_attribute('aria-expanded','false');expect(page.locator('#workspace-overview')).to_be_visible()
 expect(page.locator('#overview-assurance')).to_contain_text('yayın')
 assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 assert page.locator('[data-security-score]').count()==0
 page.locator('#workspace-menu').focus();page.keyboard.press('Enter');expect(page.locator('#workspace-menu')).to_have_attribute('aria-expanded','true')


def test_runner_status_is_readable_without_exposing_internal_identity(workspace_ui):
 from playwright.sync_api import expect
 page,s,o,p,j,raw,url=workspace_ui
 page.locator('[data-workspace="runners"]').click()
 expect(page.locator('[data-readable-runner-status]')).to_be_visible()
 card=page.locator('#runner-status article')
 expect(card.locator('details')).not_to_have_attribute('open','')
 assert card.get_attribute('data-runner') not in card.locator(':scope > strong').inner_text()
 expect(card).to_contain_text('local_process: not_reported')


def test_enrollment_double_click_is_one_attempt_and_one_server_acceptance(workspace_ui):
 from playwright.sync_api import expect
 page,s,o,p,j,raw,url=workspace_ui;page.locator('[data-workspace="runners"]').click();held=[]
 with s.db() as db:before=db.execute('SELECT count(*) FROM enrollments WHERE project=?',(p,)).fetchone()[0]
 page.evaluate("""()=>{const actual=fetch;globalThis.enrollmentAttempts=0;window.fetch=(url,options)=>{if(String(url).endsWith('/runner-enrollment'))globalThis.enrollmentAttempts++;return actual(url,options);};}""")
 def hold(route):held.append((route,route.fetch()));page.evaluate('()=>{globalThis.enrollmentHeld=true;}')
 page.route('**/runner-enrollment',hold)
 try:
  page.locator('#enroll button').evaluate('(button)=>{button.click();button.click();}');page.wait_for_function('()=>globalThis.enrollmentHeld===true')
  assert page.evaluate('globalThis.enrollmentAttempts')==1
  with s.db() as db:assert db.execute('SELECT count(*) FROM enrollments WHERE project=?',(p,)).fetchone()[0]==before+1
 finally:
  for route,response in held:route.fulfill(response=response)
 expect(page.locator('#enrollment')).to_contain_text('ag7e_');page.locator('#hide-enrollment').click()


def test_late_enrollment_response_cannot_reappear_after_leaving_runner_view(workspace_ui):
 from playwright.sync_api import expect
 page,s,o,p,j,raw,url=workspace_ui;page.locator('[data-workspace="runners"]').click();held=[]
 def hold(route):held.append((route,route.fetch()));page.evaluate('()=>{globalThis.enrollmentHeld=true;}')
 page.route('**/runner-enrollment',hold);page.locator('#enroll button').click();page.wait_for_function('()=>globalThis.enrollmentHeld===true');page.locator('[data-workspace="agents"]').click()
 with page.expect_request_finished(lambda r:r.url.endswith('/runner-enrollment')):held[0][0].fulfill(response=held[0][1])
 page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(resolve))');assert page.locator('#enrollment').evaluate('(element)=>element.textContent.length===0'),'ENROLLMENT_TEXT_NOT_CLEARED'
 page.locator('[data-workspace="runners"]').click();assert page.locator('#enrollment').evaluate('(element)=>element.textContent.length===0'),'ENROLLMENT_TEXT_NOT_CLEARED'


def test_project_create_double_click_does_not_duplicate_server_records(workspace_ui):
 page,s,o,p,j,raw,url=workspace_ui;page.locator('#project-actions > summary').click();page.locator('#project-name').fill('Repeated synthetic project');held=[]
 page.evaluate("""()=>{const actual=fetch;globalThis.projectAttempts=0;window.fetch=(url,options)=>{if(String(url)==='/api/projects'&&options?.method==='POST')globalThis.projectAttempts++;return actual(url,options);};}""")
 def hold(route):
  if route.request.method=='POST':held.append((route,route.fetch()));page.evaluate('()=>{globalThis.projectHeld=true;}')
  else:route.continue_()
 page.route('**/api/projects',hold)
 try:
  page.locator('#project-create button').evaluate('(button)=>{button.click();button.click();}');page.wait_for_function('()=>globalThis.projectHeld===true');assert page.evaluate('globalThis.projectAttempts')==1
  with s.db() as db:assert db.execute('SELECT count(*) FROM projects WHERE name=?',('Repeated synthetic project',)).fetchone()[0]==1
 finally:
  for route,response in held:route.fulfill(response=response)


def test_project_bootstrap_cannot_override_later_user_navigation(workspace_ui):
 from playwright.sync_api import expect
 from scripts.workspace_ui_support import view
 page,s,o,p,j,raw,url=workspace_ui;held=[]
 def hold(route):
  if not held and '/'+p+'/' not in route.request.url:
   held.append((route,route.fetch()));page.evaluate('globalThis.projectBootstrapHeld=true')
  else:route.continue_()
 page.route('**/source-runners',hold)
 page.locator('#project-actions > summary').click();page.locator('#project-name').fill('Navigation race fixture');page.locator('#project-create button').click()
 page.wait_for_function('()=>globalThis.projectBootstrapHeld===true')
 view(page,'runners')
 with page.expect_request_finished(lambda request:request.url==held[0][0].request.url):held[0][0].fulfill(response=held[0][1])
 page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
 expect(page.locator('body')).to_have_attribute('data-workspace-view','runners')
 expect(page.locator('#enroll')).to_be_visible()


def test_execution_launch_is_separate_from_scenario_catalogue(workspace_ui):
 from playwright.sync_api import expect
 page,s,o,p,j,raw,url=workspace_ui;page.locator('[data-workspace="scenarios"]').click();expect(page.locator('#scenario-library')).to_be_visible();expect(page.locator('#preflight')).not_to_be_visible()
 page.locator('[data-workspace="runs"]').click();expect(page.locator('#execution-launch')).to_be_visible();expect(page.locator('#preflight')).to_be_visible();expect(page.locator('#freeze')).not_to_be_visible()


@pytest.mark.parametrize('transition',['logout','project'])
def test_late_overview_never_rehydrates_previous_project(workspace_ui,transition):
 from playwright.sync_api import expect
 page,s,o,p,j,raw,url=workspace_ui;held=[]
 def hold(route):
  held.append((route,route.fetch()));page.evaluate('globalThis.overviewHeld=true')
 page.route('**/projects/'+p+'/workspace-overview',hold)
 page.locator('#overview-refresh').click();page.wait_for_function('()=>globalThis.overviewHeld===true')
 if transition=='logout':page.locator('#logout').click()
 else:
  other=s.create_project(o,'Separate empty project')['id']
  page.locator('#projects').evaluate('(select,id)=>{select.add(new Option("Separate empty project",id));select.value=id;select.dispatchEvent(new Event("change",{bubbles:true}));}',other)
  expect(page.locator('#connections option')).to_have_count(0)
 held[0][0].fulfill(response=held[0][1]);page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(resolve))')
 assert j['id'] not in page.locator('#workspace-overview').inner_text()
 assert 'HTTP observed' not in page.locator('#agent-catalogue').inner_text()


def test_unknown_overview_clears_old_metrics_without_claiming_success(workspace_ui):
 from playwright.sync_api import expect
 page,s,o,p,j,raw,url=workspace_ui
 page.route('**/workspace-overview',lambda route:route.fulfill(status=200,json={'schema_version':99,'authorizes_release':True}))
 page.locator('#overview-refresh').click()
 expect(page.locator('#workspace-overview')).to_contain_text('doğrulanamadı')
 assert page.locator('[data-overview-metric]').count()==0


def test_overview_reentry_refreshes_counts_and_inventory_from_server(workspace_ui):
 from playwright.sync_api import expect
 page,s,o,p,j,raw,url=workspace_ui
 with s.db() as db:
  old=json.loads(db.execute("SELECT payload FROM objects WHERE project=? AND kind='connection'",(p,)).fetchone()[0])
 s.connect(o,p,'Newly saved version',old['runtime'],artifact_digest='b'*64)
 page.locator('[data-workspace="agents"]').click();page.locator('[data-workspace="overview"]').click()
 expect(page.locator('[data-overview-metric="connections"] > strong')).to_have_text('2')
 expect(page.locator('#agent-catalogue')).to_contain_text('Newly saved version')


def test_legacy_overview_absence_does_not_invalidate_accepted_configuration(workspace_ui):
 from playwright.sync_api import expect
 from scripts.workspace_ui_support import connection
 from scripts.test_s3_connection_ui import fill_profile
 page,s,o,p,j,raw,url=workspace_ui
 page.route('**/workspace-overview',lambda route:route.fulfill(status=404,json={'error':'NOT_FOUND'}))
 page.reload();page.locator('#token').fill(o);page.locator('#login button').click();connection(page)
 fill_profile(page,'python');page.locator('#connection-save').click()
 expect(page.locator('#connection-new')).to_be_visible()
 expect(page.locator('#connect')).to_have_attribute('aria-busy','false')
 expect(page.locator('#connection-outcome')).to_contain_text('Yapılandırma kaydedildi')
 expect(page.locator('#connection-error')).to_have_text('')
 assert len(s.objects(o,p,'connection'))==2


def test_withdrawn_private_upload_disclosure_fences_pending_file_read(workspace_ui):
 from playwright.sync_api import expect
 from scripts.workspace_ui_support import comparison
 page,s,o,p,j,raw,url=workspace_ui;comparison(page)
 page.locator('#baseline-id').fill(j['id']);page.locator('#candidate-id').fill(j['id'])
 data=dict(name='synthetic-canonical.json',mimeType='application/json',buffer=json.dumps(raw).encode())
 for identity in ['baseline-file','candidate-file']:page.locator('#'+identity).set_input_files(data)
 uploads=[];page.route('**/compare',lambda route:(uploads.append(1),route.continue_()))
 page.evaluate("""()=>{const actual=File.prototype.text;let first=true;File.prototype.text=function(){if(!first)return actual.call(this);first=false;return new Promise(resolve=>{globalThis.releasePrivateDisclosure=()=>actual.call(this).then(resolve);});};}""")
 page.locator('#compare button').click();page.wait_for_function('()=>typeof globalThis.releasePrivateDisclosure==="function"')
 page.locator('#comparison-disclosure').uncheck()
 page.evaluate('async()=>{await globalThis.releasePrivateDisclosure();await new Promise(resolve=>requestAnimationFrame(resolve));}')
 assert not uploads
 expect(page.locator('#comparison')).to_have_text('')


def test_bind_existing_approved_oracles_to_another_version_never_executes(workspace_ui):
 from playwright.sync_api import expect
 page,s,o,p,j,raw,url=workspace_ui
 with s.db() as db:
  old=json.loads(db.execute('SELECT payload FROM objects WHERE project=? AND kind=?',(p,'connection')).fetchone()[0]);before=db.execute('SELECT count(*) FROM jobs WHERE project=?',(p,)).fetchone()[0]
 candidate=s.connect(o,p,'Candidate version',old['runtime'],artifact_digest='b'*64)
 page.locator('#workspace-menu').get_attribute('aria-expanded')
 page.locator('[data-workspace="overview"]').click();page.locator('#overview-refresh').click()
 page.reload();page.locator('#token').fill(o);page.locator('#login button').click();expect(page.locator('#connections option')).to_have_count(2);page.locator('#connections').select_option(candidate['id'])
 page.locator('[data-workspace="runs"]').click();expect(page.locator('#version-binding')).to_be_visible();page.locator('#version-binding > summary').click();expect(page.locator('#suite-bind-version')).to_be_visible();original=page.locator('#suites').input_value()
 with page.expect_response(lambda r:r.request.method=='POST' and '/agent-version' in r.url) as response:page.locator('#suite-bind-version').click()
 assert response.value.status==200;bound=response.value.json();expect(page.locator('#suites')).to_have_value(bound['id'])
 assert s.suite_spec(o,p,bound['id'])['snapshot']==s.suite_spec(o,p,original)['snapshot']
 with s.db() as db:assert db.execute('SELECT count(*) FROM jobs WHERE project=?',(p,)).fetchone()[0]==before
