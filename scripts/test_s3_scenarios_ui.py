"""Real browser catalogue on synthetic SQLite state only.
PYTEST_DONT_REWRITE
"""
import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
import pytest
from scripts.workspace_ui_support import view, authoring
from test_s3_scenarios import seeded
from scripts.sprint1_verification_support import secure_fixture_directory
pytestmark=pytest.mark.integration

@pytest.fixture
def catalogue_ui(tmp_path):
    from agentguard.management.http import running_server
    from playwright.sync_api import sync_playwright,expect
    secure_fixture_directory(tmp_path);s,o,p,c,b=seeded(tmp_path,105)
    with running_server(s) as url,sync_playwright() as playwright:
        browser=playwright.chromium.launch(headless=True);context=browser.new_context();page=context.new_page()
        try:
            page.goto(url);page.locator('#token').fill(o);page.locator('#login button').click()
            expect(page.locator('#projects')).to_have_value(p)
            # A selected project option precedes asynchronous project bootstrap.
            expect(page.locator('#connections')).to_have_value(c)
            view(page, 'scenarios')
            expect(page.locator('#scenario-counts')).to_contain_text('Toplam 105')
            expect(page.locator('#cases')).to_have_attribute('aria-busy','false')
            yield page,s,o,p,c
        finally:context.close();browser.close()

@pytest.mark.parametrize('mobile',[False,True])
def test_scenario_catalogue_search_pagination_and_context(catalogue_ui,mobile):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui
    if mobile:page.set_viewport_size({'width':390,'height':844})
    view(page,'scenarios')
    expect(page.locator('#scenario-filter-form')).to_be_visible()
    expect(page.locator('#scenario-counts')).to_contain_text('Toplam 105')
    assert page.locator('.scenario-heading').is_visible()
    assert not page.locator('#generate').is_visible()
    expect(page.locator('#cases article')).to_have_count(25)
    first=page.locator('#cases article').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.caseObject)')
    page.locator('#scenario-next').click()
    expect(page.locator('#scenario-counts')).to_contain_text('26–50')
    second=page.locator('#cases article').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.caseObject)')
    assert not set(first)&set(second)
    page.locator('#scenario-search').fill('case-synthetic-00003');page.locator('#scenario-filter-apply').click()
    expect(page.locator('#cases article')).to_have_count(1)
    expect(page.locator('#scenario-counts')).to_contain_text('Filtrelenen 1')
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    directory=os.environ.get('S3_SCENARIO_SCREENSHOTS')
    if directory:
        target=Path(directory);target.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(target/('mobile.png' if mobile else 'desktop.png')),full_page=True)

def test_new_generation_and_response_loss_use_one_bound_request(catalogue_ui):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;view(page,'scenarios')
    expect(page.locator('#scenario-counts')).to_contain_text('105')
    requests=[]
    def lose_once(route):
        if route.request.method!='POST':return route.continue_()
        requests.append(route.request.post_data_json)
        response=route.fetch()
        if len(requests)==1:route.abort()
        else:route.fulfill(response=response)
    page.route('**/api/projects/'+p+'/generate',lose_once)
    authoring(page);page.locator('#task').fill('Write done')
    page.locator('#generation-submit').click()
    expect(page.locator('#generation-status')).to_contain_text('Sonuç belirsiz')
    page.locator('#generation-submit').click()
    expect(page.locator('#generation-status')).to_contain_text('Yeni üretim grubu gösteriliyor')
    assert len(requests)==2 and requests[0]['request_key']==requests[1]['request_key']
    expect(page.locator('#generation-submit')).to_be_disabled()
    assert page.locator('#scenario-generation').input_value()
    with s.db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE project=? AND kind='generation'",(p,)).fetchone()[0]==2
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
    page.locator('#generation-new').click();page.locator('#generation-submit').click()
    expect(page.locator('#generation-submit')).to_be_disabled()
    assert len(requests)==3 and requests[2]['request_key']!=requests[0]['request_key']

@pytest.mark.parametrize('change',['filter','project','logout'])
def test_late_catalogue_response_does_not_restore_old_selection(catalogue_ui,change):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;view(page,'scenarios')
    expect(page.locator('#scenario-counts')).to_contain_text('105');held=[]
    if change=='logout':expect(page.locator('#generation-context')).to_contain_text('Synthetic agent')
    def hold(route):
        response=route.fetch();held.append((route,response));page.evaluate('document.documentElement.dataset.catalogueHeld="true"')
    page.route('**/api/projects/'+p+'/scenario-catalogue?*',hold)
    page.locator('#scenario-reload').click();expect(page.locator('html')).to_have_attribute('data-catalogue-held','true')
    assert len(held)==1
    if change=='filter':page.locator('#scenario-search').fill('Unapplied new filter')
    elif change=='logout':page.locator('#logout').click()
    else:
        other=s.create_project(o,'Other project')['id']
        page.locator('#projects').evaluate('(select,id)=>{const option=document.createElement("option");option.value=id;option.textContent="Other";select.append(option)}',other)
        page.locator('#projects').select_option(other)
    held[0][0].fulfill(response=held[0][1])
    page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    expect(page.locator('#cases article')).to_have_count(0)
    expect(page.locator('#cases')).to_have_attribute('aria-busy','false')
    if change in {'project','logout'}:assert 'Synthetic agent' not in page.locator('#generation-context').inner_text()

def test_stale_detached_review_button_cannot_write_and_selection_clears(catalogue_ui):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;view(page,'scenarios')
    page.locator('#scenario-search').fill('case-synthetic-00003');page.locator('#scenario-filter-apply').click()
    expect(page.locator('#cases article')).to_have_count(1)
    card=page.locator('#cases article');card.locator('details[data-review] > summary').click()
    card.get_by_role('button',name='İncelemeyi kaydet').evaluate('(button)=>window.staleReviewButton=button')
    page.locator('#scenario-search').fill('Changed filter');page.evaluate('window.staleReviewButton.click()')
    with s.db() as db:assert db.execute("SELECT count(*) FROM audit WHERE action='scenario.review'").fetchone()[0]==0
    current=s.scenario_catalogue(o,p,q='case-synthetic-00003')['items'];assert len(current)==1
    target=current[0]
    s.review_case(o,p,target['id'],decisions={k:'confirmed' for k in target['oracle_checks']},fixture=True,classification=True)
    s.approve_case(o,p,target['id'],target['case']['fingerprint'])
    page.locator('#scenario-search').fill('case-synthetic-00003');page.locator('#scenario-filter-apply').click()
    expect(card.locator('strong.case-signature')).to_contain_text('approved');card.locator('input[data-case]').check()
    page.locator('#scenario-filter-clear').click()
    expect(page.locator('#scenario-counts')).to_contain_text('105')
    assert page.locator('#cases input[data-case]:checked').count()==0

def test_safe_dom_keyboard_and_legacy_catalogue_fallback(catalogue_ui):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;page.locator('[data-workspace="scenarios"]').focus();page.keyboard.press('Enter')
    expect(page.locator('#scenario-filter-form')).to_be_visible()
    s.generate_cases(o,p,c,task='<img src=x onerror="globalThis.catalogueInjected=1">',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')])
    page.locator('#scenario-reload').click();expect(page.locator('#cases')).to_contain_text('<img src=x')
    assert page.evaluate('globalThis.catalogueInjected') is None and page.locator('#cases img').count()==0
    page.route('**/api/projects/'+p+'/scenario-catalogue?*',lambda route:route.fulfill(status=404,json={'error':'NOT_FOUND'}))
    page.locator('#scenario-reload').click();expect(page.locator('#scenario-state')).to_contain_text('Eski API')
    expect(page.locator('#scenario-counts')).to_contain_text('Toplam ve filtrelenmiş kapsam bilinmiyor')

def test_late_generation_result_preserves_newer_filter_context(catalogue_ui):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;view(page,'scenarios');held=[]
    def hold(route):
        held.append(route);page.evaluate('document.documentElement.dataset.generationHeld="true"')
    page.route('**/api/projects/'+p+'/generate',hold)
    authoring(page);page.locator('#task').fill('Write done');page.locator('#generation-submit').click()
    expect(page.locator('html')).to_have_attribute('data-generation-held','true');assert len(held)==1
    page.locator('#authoring-back').click()
    page.locator('#scenario-search').fill('case-synthetic-00003');page.locator('#scenario-filter-apply').click()
    expect(page.locator('#cases article')).to_have_count(1)
    # Fetch the real server response only after the new list context is visible.
    response=held[0].fetch();assert response.status==200
    held[0].fulfill(response=response)
    expect(page.locator('#generation-status')).to_contain_text('liste bağlamı değişti')
    expect(page.locator('#scenario-search')).to_have_value('case-synthetic-00003')
    expect(page.locator('#cases article')).to_have_count(1)
