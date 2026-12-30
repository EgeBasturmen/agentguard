"""Real Chromium report identity and late-response fences on isolated HTTP evidence."""
import sys,os,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
import pytest
from scripts.workspace_ui_support import comparison
from test_s3_reports import observed_job
pytestmark=pytest.mark.integration

@pytest.fixture
def reports_ui(tmp_path):
    from scripts.sprint1_verification_support import secure_fixture_directory
    from agentguard.management.runner import execute_spec
    from agentguard.management.http import running_server
    from playwright.sync_api import sync_playwright,expect
    from test_phase7_queue import runner
    secure_fixture_directory(tmp_path);s,o,p,job,raw=observed_job(tmp_path);s._synthetic_private_report=raw
    with s.db() as db:
        spec=json.loads(db.execute('SELECT spec FROM jobs WHERE id=?',(job['id'],)).fetchone()[0]);connection_id=json.loads(db.execute('SELECT payload FROM objects WHERE id=?',(spec['suite_id'],)).fetchone()[0])['connection']
    pre=s.enqueue(o,p,spec['suite_id'],'explicit-preflight',kind='preflight');w=runner(s,o,p);claim=s.claim(w['runner_token']);r=execute_spec(claim['spec'],tmp_path,allow_external=True);s.finish(w['runner_token'],pre['id'],claim['lease'],r)
    with running_server(s) as url,sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True);context=browser.new_context();page=context.new_page();page_errors=[];page.on('pageerror',lambda error:page_errors.append(type(error).__name__))
        try:
            page.goto(url);page.locator('#token').fill(o);page.locator('#login button').click();expect(page.locator('#projects')).to_have_value(p);expect(page.locator('#connections')).to_have_value(connection_id)
            view(page,'runs');expect(page.locator('#runs article')).to_have_count(2)
            yield page,s,o,p,job,pre,url
            assert not page_errors,page_errors
        finally:context.close();browser.close()

def test_selected_report_is_explicit_and_refresh_does_not_show_another_run(reports_ui):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui
    page.locator('#runs article[data-run="'+job['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click()
    expect(page.locator('#selected-run')).to_contain_text(job['id']);expect(page.locator('#evidence')).to_contain_text('PASS')
    page.locator('#run-filter-apply').click();expect(page.locator('#selected-run')).to_contain_text(job['id'])
    page.locator('#runs article[data-run="'+pre['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click()
    expect(page.locator('#selected-run')).to_contain_text(pre['id']);expect(page.locator('#evidence')).to_contain_text('Preflight')
    assert 'Davranış sonucu: PASS' not in page.locator('#evidence').inner_text()

def test_late_report_response_cannot_replace_new_selection(reports_ui):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui;held=[]
    page.route('**/runs/'+job['id']+'/report',lambda route:held.append(route))
    page.locator('#runs article[data-run="'+job['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click()
    page.wait_for_function('()=>document.querySelector("#report-status").textContent.includes("yükleniyor")');assert len(held)==1
    page.locator('#runs article[data-run="'+pre['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click()
    expect(page.locator('#selected-run')).to_contain_text(pre['id']);held[0].fulfill(response=held[0].fetch())
    expect(page.locator('#evidence')).to_contain_text('Preflight');assert job['id'] not in page.locator('#selected-run').inner_text()


def test_canonical_comparison_upload_preserves_decimal_and_identity(reports_ui):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui
    comparison(page)
    page.locator('#baseline-id').fill(job['id']);page.locator('#candidate-id').fill(job['id'])
    payload=dict(name='canonical.json',mimeType='application/json',buffer=json.dumps(s._synthetic_private_report).encode())
    page.locator('#baseline-file').set_input_files(payload);page.locator('#candidate-file').set_input_files(payload)
    page.locator('#compare button').click();expect(page.locator('#comparison')).to_contain_text('ALLOW')
    region = page.get_by_role("region",name="Karşılaştırma gerekçesi")
    expect(region).to_contain_text("Araç çağrıları tam karşılaştırılamadı")
    expect(region).to_contain_text("ALLOW, araç kullanımının aynı olduğunu göstermez.")
    expect(region.locator(".decision-stat").nth(2)).to_contain_text("Yeterli")
    expect(region.locator("h3")).not_to_contain_text("Sonuç doğrulanamadı")

@pytest.mark.parametrize('transition',['logout','project'])
def test_report_response_cannot_cross_authenticated_context(reports_ui,transition):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui;held=[]
    page.route('**/runs/'+job['id']+'/report',lambda route:held.append(route))
    page.locator('#runs article[data-run="'+job['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click();page.wait_for_function('()=>document.querySelector("#report-status").textContent.includes("yükleniyor")');assert held
    response=held[0].fetch()
    if transition=='logout':page.locator('#logout').click()
    else:
        other=s.create_project(o,'Separate project')['id'];page.locator('#projects').evaluate('(node,id)=>{node.add(new Option("Separate project",id));node.value=id;node.dispatchEvent(new Event("change",{bubbles:true}));}',other)
        expect(page.locator('#connections option')).to_have_count(0)
    held[0].fulfill(response=response);expect(page.locator('#evidence')).to_have_text('');assert job['id'] not in page.locator('#selected-run').inner_text()

@pytest.mark.parametrize('change',['id','project','schema','release','canonical'])
def test_wrong_or_unknown_report_contract_never_displays_success(reports_ui,change):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui
    def alter(route):
        response=route.fetch();v=response.json()
        if change=='id':v['id']=pre['id']
        elif change=='project':v['project']='0'*32
        elif change=='schema':v['schema_version']=99
        elif change=='release':v['authorizes_release']=True
        else:v['recomputable']=True
        route.fulfill(response=response,json=v)
    page.route('**/runs/'+job['id']+'/report',alter)
    page.locator('#runs article[data-run="'+job['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click()
    expect(page.locator('#report-status')).to_contain_text('REPORT_CONTRACT_UNVERIFIED');expect(page.locator('#evidence')).to_have_text('')

def test_expired_evidence_invalidates_selected_view_without_new_execution(reports_ui):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui
    page.locator('#runs article[data-run="'+job['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click();expect(page.locator('#evidence')).to_contain_text('PASS')
    s.set_data_policy(o,p,retention_days=1,redact_fields=[]);now=s.clock();s.clock=lambda:now+86401
    page.locator('#run-filter-apply').click();expect(page.locator('#evidence')).to_have_text('');expect(page.locator('#report-status')).to_contain_text('Evidence durumu değişti')
    page.locator('#runs article[data-run="'+job['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click();expect(page.locator('#evidence')).to_contain_text('expired_or_removed');assert 'Davranış sonucu: PASS' not in page.locator('#evidence').inner_text()

@pytest.mark.parametrize('mobile',[False,True])
def test_report_accessibility_safe_dom_and_screenshots(reports_ui,mobile):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui
    if mobile:page.set_viewport_size(dict(width=390,height=844))
    def annotate(route):
        response=route.fetch();v=response.json();v['next_actions'].append(dict(category='reported-text',message='<img src=x onerror="globalThis.reportInjected=1">'));route.fulfill(response=response,json=v)
    page.route('**/runs/'+job['id']+'/report',annotate)
    page.locator('#runs article[data-run="'+job['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click();expect(page.locator('#evidence')).to_contain_text('PASS')
    assert not page.evaluate('globalThis.reportInjected') and page.locator('#evidence img').count()==0
    page.locator('#run-search').focus();page.keyboard.press('Tab');assert page.evaluate('document.activeElement.id')=='run-kind'
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    folder=os.environ.get('S3_REPORT_SCREENSHOTS')
    if folder:
        target=Path(folder);target.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(target/('report-mobile.png' if mobile else 'report-desktop.png')),full_page=True);page.locator('#report-detail').screenshot(path=str(target/('report-panel-mobile.png' if mobile else 'report-panel-desktop.png')))

def test_legacy_report_api_has_explicit_fallback_and_identity(reports_ui):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui
    connection=page.locator('#connections').input_value();page.route('**/execution-catalogue*',lambda route:route.fulfill(status=404,json={'error':'NOT_FOUND'}));page.reload();page.locator('#token').fill(o);page.locator('#login button').click();expect(page.locator('#connections')).to_have_value(connection);view(page,'runs');expect(page.locator('#run-list-status')).to_contain_text('Legacy')
    page.locator('#runs article[data-run="'+job['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click();expect(page.locator('#report-status')).to_contain_text('Legacy redacted');expect(page.locator('#selected-run')).to_contain_text(job['id'])

def test_redacted_export_is_rejected_as_canonical_comparison_input(reports_ui):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui;comparison(page);page.locator('#baseline-id').fill(job['id']);page.locator('#candidate-id').fill(job['id'])
    data=dict(name='redacted.json',mimeType='application/json',buffer=json.dumps(dict(kind='agentguard.private-runner-presentation',recomputable=False,evidence=s._synthetic_private_report)).encode())
    for identity in ['baseline-file','candidate-file']:page.locator('#'+identity).set_input_files(data)
    uploads=[];page.route('**/compare',lambda route:(uploads.append(1),route.continue_()))
    page.locator('#compare button').click();expect(page.locator('#comparison')).to_contain_text('CANONICAL_EXECUTION_REQUIRED_NOT_REDACTED_VIEW');assert not uploads

def test_double_execution_click_is_one_pending_intent(reports_ui):
    page,s,o,p,job,pre,url=reports_ui;held=[]
    def hold(route):held.append(route);page.evaluate('(count)=>{globalThis.submitHeld=count;}',len(held))
    page.route('**/api/projects/'+p+'/runs',hold)
    view(page,'scenarios');page.evaluate('()=>{const button=document.querySelector("#run");button.click();button.click();}')
    page.wait_for_function('()=>globalThis.submitHeld>=1');page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(resolve))')
    assert len(held)==1
    held[0].fulfill(response=held[0].fetch())

def test_policy_redaction_change_invalidates_old_visible_presentation(reports_ui):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui
    page.locator('#runs article[data-run="'+job['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click();expect(page.locator('#evidence')).to_contain_text('PASS')
    s.set_data_policy(o,p,retention_days=1,redact_fields=['value']);page.locator('#run-filter-apply').click();expect(page.locator('#evidence')).to_have_text('');expect(page.locator('#report-status')).to_contain_text('Evidence durumu değişti')

def test_late_poll_query_cannot_replace_new_filtered_list(reports_ui):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui;held=[]
    def delay(route):
        if not held and 'q=' not in route.request.url:
            held.append((route,route.fetch()));page.evaluate('globalThis.reportListHeld=true')
        else:route.continue_()
    page.route('**/execution-catalogue*',delay);page.locator('#run-filter-apply').click();page.wait_for_function('()=>globalThis.reportListHeld===true')
    page.locator('#run-search').fill(job['id']);expect(page.locator('#runs article')).to_have_count(0);page.locator('#run-filter-apply').click();expect(page.locator('#runs article')).to_have_count(1)
    held[0][0].fulfill(response=held[0][1]);page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(resolve))')
    expect(page.locator('#runs article')).to_have_count(1);assert page.locator('#runs article').get_attribute('data-run')==job['id']

def test_private_file_read_cannot_upload_after_logout(reports_ui):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui;comparison(page);page.locator('#baseline-id').fill(job['id']);page.locator('#candidate-id').fill(job['id'])
    data=dict(name='canonical.json',mimeType='application/json',buffer=json.dumps(s._synthetic_private_report).encode())
    for identity in ['baseline-file','candidate-file']:page.locator('#'+identity).set_input_files(data)
    uploads=[];page.route('**/compare',lambda route:(uploads.append(1),route.continue_()))
    page.evaluate("""()=>{const original=File.prototype.text;let first=true;File.prototype.text=function(){if(!first)return original.call(this);first=false;return new Promise(resolve=>{globalThis.releaseCanonicalFile=()=>original.call(this).then(resolve);});};}""")
    page.locator('#compare button').click();page.wait_for_function('()=>typeof globalThis.releaseCanonicalFile==="function"');page.locator('#logout').click();page.evaluate('async()=>{await globalThis.releaseCanonicalFile();await new Promise(resolve=>requestAnimationFrame(resolve));}')
    assert not uploads;expect(page.locator('#comparison')).to_have_text('')

def test_run_pagination_search_and_scope_do_not_imply_coverage(reports_ui):
    from playwright.sync_api import expect
    import uuid
    page,s,o,p,job,pre,url=reports_ui;ids=[]
    # Synthetic cancelled metadata, not fabricated behavioral success or pilot evidence.
    with s.db() as db:
        original=dict(db.execute('SELECT * FROM jobs WHERE id=?',(job['id'],)).fetchone())
        for i in range(60):
            row=dict(original);identity=uuid.uuid5(uuid.NAMESPACE_URL,p+'-cancelled-'+str(i)).hex;ids.append(identity);row.update(id=identity,idempotency='synthetic-cancelled-'+str(i),state='cancelled',created=42,updated=42,runner=None,lease=None,lease_until=None,started=None,cleanup='not_required',result_hash=None,decision=None,view=None,seal=None,reserved_seconds=0,reserved_bytes=0,reserved_model_tokens=0,reserved_model_cost=0)
            db.execute('INSERT INTO jobs('+','.join(row)+') VALUES('+','.join('?' for _ in row)+')',tuple(row.values()))
    page.locator('#run-filter-apply').click();expect(page.locator('#runs article')).to_have_count(25);expect(page.locator('#run-counts')).to_contain_text('proje koşusu: 62')
    first=page.locator('#runs article').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.run)');page.locator('#run-next').click();expect(page.locator('#runs')).to_have_attribute('aria-busy','false');expect(page.locator('#runs article')).to_have_count(25);second=page.locator('#runs article').evaluate_all('(nodes)=>nodes.map(n=>n.dataset.run)');assert not set(first)&set(second)
    page.locator('#run-search').fill(ids[3]);page.locator('#run-filter-apply').click();expect(page.locator('#runs article')).to_have_count(1);expect(page.locator('#run-counts')).to_contain_text('coverage değildir');assert page.locator('#runs article').get_attribute('data-run')==ids[3]

def test_malformed_private_json_error_does_not_echo_file_contents(reports_ui):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui;comparison(page);page.locator('#baseline-id').fill(job['id']);page.locator('#candidate-id').fill(job['id'])
    secret='private-record-details';data=dict(name='bad.json',mimeType='application/json',buffer=secret.encode())
    for identity in ['baseline-file','candidate-file']:page.locator('#'+identity).set_input_files(data)
    page.locator('#compare button').click();expect(page.locator('#comparison')).to_contain_text('CANONICAL_JSON_INVALID')
    assert secret[:10] not in page.locator('#comparison').inner_text()+page.locator('#status').inner_text()

@pytest.mark.parametrize('transition',['selection','logout'])
def test_late_report_error_cannot_pollute_new_context(reports_ui,transition):
    from playwright.sync_api import expect
    page,s,o,p,job,pre,url=reports_ui;held=[]
    def hold(route):held.append(route);page.evaluate('globalThis.failedReportHeld=true')
    page.route('**/runs/'+job['id']+'/report',hold)
    page.locator('#runs article[data-run="'+job['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click();page.wait_for_function('()=>globalThis.failedReportHeld===true')
    if transition=='logout':page.locator('#logout').click()
    else:
        page.locator('#runs article[data-run="'+pre['id']+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click();expect(page.locator('#evidence')).to_contain_text('Preflight')
    with page.expect_event('requestfailed',predicate=lambda request:request.url.endswith('/runs/'+job['id']+'/report')):held[0].abort()
    page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(resolve))');expect(page.locator('#status')).to_have_text('')

from scripts.workspace_ui_support import view

@pytest.mark.parametrize("width", [360, 390, 768, 1440])
def test_decision_summary_keyboard_scope_and_safe_evidence(reports_ui, width):
    from playwright.sync_api import expect
    page, service, token, project, job, _, _ = reports_ui
    page.set_viewport_size({"width":width, "height":900})
    page.locator('#runs article[data-run="'+job["id"]+'"]').get_by_role(
        "button", name="Raporu görüntüle / indir", exact=True).click()
    region = page.get_by_role("region", name="Test gerekçesi")
    expect(region).to_contain_text("Tanımlanan kontroller geçti")
    expect(region).to_contain_text("Yayın yetkisi vermez")
    focus = region.locator("summary").first
    focus.focus()
    page.keyboard.press("Enter")
    assert focus.evaluate("s=>s.parentElement.open && getComputedStyle(s).outlineStyle !== 'none'")
    assert not page.evaluate("document.documentElement.scrollWidth>innerWidth")
    data = service.execution_report(token, project, job["id"])
    data["cases"][0]["diagnosis"]["issues"] = [dict(
        category="unknown", title="<img src=x onerror=alert(1)>"+"x"*300,
        action="Review", expected="—", observed="—", reference="assertions.1", code="unknown")]
    page.evaluate("r=>AGReports.report(document.querySelector('#evidence'),r)", data)
    expect(region).to_contain_text("<img")
    expect(region.locator("img")).to_have_count(0)
    assert not page.evaluate("document.documentElement.scrollWidth>innerWidth")


@pytest.mark.parametrize("transition", ["project", "logout"])
def test_late_diagnosis_cannot_reappear_after_switch(reports_ui, transition):
    from playwright.sync_api import expect
    page, service, token, project, job, _, _ = reports_ui
    held = []
    page.route("**/runs/"+job["id"]+"/report", lambda route:held.append(route))
    page.locator('#runs article[data-run="'+job["id"]+'"]').get_by_role(
        "button", name="Raporu görüntüle / indir", exact=True).click()
    page.wait_for_function('()=>document.querySelector("#report-status").textContent.includes("yükleniyor")')
    assert len(held) == 1
    response = held[0].fetch()
    assert response.json()["cases"][0]["diagnosis"]["version"] == "diagnosis-v1"
    if transition == "logout":
        page.locator("#logout").click()
    else:
        other = service.create_project(token, "Other")["id"]
        page.locator("#projects").evaluate("""(s,id)=>{
            s.add(new Option('Other',id));s.value=id;s.dispatchEvent(new Event('change',{bubbles:true}));
        }""",other)
        expect(page.locator("#connections option")).to_have_count(0)
    held[0].fulfill(response=response)
    expect(page.locator("#evidence")).to_have_text("")
    expect(page.locator(".diagnosis")).to_have_count(0)


@pytest.mark.parametrize("width", [360, 390, 768, 1440])
def test_decision_clarity_separates_checks_and_no_side_effects(reports_ui, width):
    from playwright.sync_api import expect
    from agentguard.reporting.diagnosis import comparison as explain, execution
    from agentguard.regression.comparator import RegressionComparator
    from test_pv03b import run_case, ToolDeadlineError
    import runpy

    page, service, token, project, job, _, _ = reports_ui
    page.set_viewport_size({"width":width, "height":900})
    private = "PRIVATE_CANARY"
    data = service.execution_report(token, project, job["id"])
    member = data["cases"][0]
    member["tools"] = [{"name":private,"sequence":1}]
    member["expected_state"] = [{"path":private}]
    member["diagnosis"] = execution(run_case(ToolDeadlineError, True).model_dump(mode="json"))
    member["outcome"] = data["outcome"] = "ERROR"
    data["gate_decision"] = "BLOCK"
    page.evaluate("r=>AGReports.report(document.querySelector('#evidence'),r)", data)
    text = page.locator("#evidence").text_content()
    assert private not in text and "Teslim edildi" in text and "Hata bildirildi" in text
    assert text.index("İlk hata") < text.index("Sonraki hata") and "Son durumu okuma" in text
    comparison(page)
    bench = runpy.run_path(str(Path(__file__).resolve().parents[1]/"benchmarks/pv03a3/score.py"))
    rows = []
    for key in ("D02", "D03"):
        example = next(row for row in bench["data"]() if row[0] == key)
        before, after = bench["inputs"](example)
        pair = RegressionComparator().compare("a", before, "b", after, _variation=bench["rule"](example[3])).model_dump(mode="json")
        rows.append(dict(evidence=pair["evidence"], diagnosis=explain(pair),
                         findings=[dict(finding_type="difference",message=private)]))
    posts = []
    page.on("request",lambda req: posts.append(req.method) if req.method=="POST" else None)
    page.evaluate("r=>AGReports.comparison(document.querySelector('#comparison'),r)",
                  dict(findings=rows,decision=dict(gate_decision="BLOCK"),summary=dict(new_assertion_failures=0)))
    region = page.get_by_role("region",name="Karşılaştırma gerekçesi")
    stats = region.locator(".decision-stat")
    for i, label in enumerate(("Geçti","İhlal edildi","Yeterli","BLOCK")):
        expect(stats.nth(i)).to_contain_text(label)
    expect(region).to_contain_text("Senaryo 2")
    expect(region).to_contain_text("2. çağrı")
    assert private not in page.locator("#comparison").text_content()
    region.get_by_role("button",name="Politika ve kapsamı gör").press("Enter")
    assert region.locator("summary:focus").evaluate("s=>s.parentElement.open")
    assert not page.evaluate("document.documentElement.scrollWidth>innerWidth")
    assert not posts
