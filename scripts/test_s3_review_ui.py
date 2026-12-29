"""Real Chromium authoring and review on bounded synthetic state."""
from scripts.test_s3_scenarios_ui import catalogue_ui
import pytest
from scripts.workspace_ui_support import authoring, view as go_view
pytestmark=pytest.mark.integration

@pytest.mark.parametrize('mobile',[False,True])
def test_structured_fixture_and_rules_without_json(catalogue_ui,mobile):
    from playwright.sync_api import expect
    import json,os
    from pathlib import Path
    page,s,o,p,c=catalogue_ui
    from test_phase7_workflow import runtime
    config=runtime();config['environment']['kind']='memory';config['tools']=[];config['policy']['allowed_tools']=[]
    memory=s.connect(o,p,'Structured memory',config,artifact_digest='b'*64)['id']
    page.reload();page.locator('#token').fill(o);page.locator('#login button').click()
    expect(page.locator('#connections option')).to_have_count(2);page.locator('#connections').select_option(memory)
    go_view(page,'scenarios');expect(page.locator('#scenario-counts')).to_contain_text('105')
    if mobile:page.set_viewport_size(dict(width=390,height=844))
    authoring(page);page.locator('#authoring-open').click()
    expect(page.locator('#authoring-controls')).to_be_visible()
    page.locator('#fixture-editor').get_by_label('note.txt · değer',exact=True).fill('independent initial')
    root=page.locator('#fixture-editor > fieldset')
    def add(name,kind,value=None):
        root.locator(':scope > div > button').filter(has_text='Alan ekle').click()
        candidates=[e for e in root.locator(':scope > div > .typed-entry').all() if e.locator(':scope > label > input').input_value()=='Yeni alan']
        assert len(candidates)==1
        entry=candidates[0];entry.locator(':scope > label > input').fill(name)
        entry.get_by_label(name+' · değer tipi',exact=True).select_option(kind)
        if kind=='boolean':entry.get_by_label(name+' · değer',exact=True).select_option(value)
        elif kind!='null':entry.get_by_label(name+' · değer',exact=True).fill(value)
    add('decimal','number','1.0');add('large','integer','1152921504606846976');add('flag','boolean','false');add('empty','null')
    page.locator('#rule-editor').get_by_label('Başlangıç ortamından alan seç',exact=True).select_option('["files","note.txt"]')
    page.locator('#rule-editor').get_by_label('Beklenen bağımsız değer · değer',exact=True).fill('done')
    page.locator('#task').fill('Write done')
    page.locator('#authoring-open').focus();page.keyboard.press('Tab')
    assert page.evaluate('document.activeElement.tagName') in {'INPUT','TEXTAREA','SELECT','BUTTON','SUMMARY'}
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    folder=os.environ.get('S3_REVIEW_SCREENSHOTS')
    if folder:
        Path(folder).mkdir(parents=True,exist_ok=True);page.screenshot(path=str(Path(folder)/('structured-mobile.png' if mobile else 'structured-desktop.png')),full_page=True)
        page.locator('#generate').screenshot(path=str(Path(folder)/('structured-panel-mobile.png' if mobile else 'structured-panel-desktop.png')))
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/generate')) as response:page.locator('#generation-submit').click()
    assert response.value.status==200
    body=json.loads(response.value.request.post_data);assert type(body['fixture']['decimal']) is float and body['fixture']['large']==2**60
    assert body['fixture']['flag'] is False and body['fixture']['empty'] is None
    rows=[r for r in response.value.json()['cases'] if r['case']['axis']=='benign'];assert len(rows)==1
    view=s.case(o,p,rows[0]['id']);assert view['status']=='draft' and view['review'] is None and view['ready']
    if folder:
        target=page.locator('#cases article[data-case-object="'+rows[0]['id']+'"]');expect(target).to_have_count(1)
        target.locator('details[data-review] > summary').click();expect(target.get_by_role('button',name='İncelemeyi kaydet',exact=True)).to_be_enabled()
        target.get_by_text('Başlangıç verisi · kesin değer tipleri',exact=True).click()
        page.screenshot(path=str(Path(folder)/('review-mobile.png' if mobile else 'review-desktop.png')),full_page=True)
        target.screenshot(path=str(Path(folder)/('review-panel-mobile.png' if mobile else 'review-panel-desktop.png')))

    with s.db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

def test_draft_cannot_appear_ready_for_approval(catalogue_ui):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui
    go_view(page,'scenarios')
    page.locator('#scenario-search').fill('case-synthetic-00003');page.locator('#scenario-filter-apply').click()
    card=page.locator('#cases article');expect(card).to_have_count(1)
    card.locator('details[data-review] > summary').click()
    expect(card.get_by_role('button',name='Bu sürümü onayla')).to_be_disabled()


def select_case(page):
    from playwright.sync_api import expect
    go_view(page,'scenarios');page.locator('#scenario-search').fill('case-synthetic-00003');page.locator('#scenario-filter-apply').click()
    card=page.locator('#cases article');expect(card).to_have_count(1);card.locator('details[data-review] > summary').click()
    expect(card.get_by_role('button',name='İncelemeyi kaydet',exact=True)).to_be_enabled()
    return card

def fill_review(card):
    for selector in card.locator('select[data-oracle]').all():selector.select_option('confirmed')
    card.locator('details[data-review] input[type=checkbox]').nth(0).check()
    card.locator('details[data-review] input[type=checkbox]').nth(1).check()

def test_review_save_reload_repeat_save_and_dirty_approval(catalogue_ui):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;card=select_case(page);identity=card.get_attribute('data-case-object');fill_review(card)
    card.get_by_label('İnceleme notu').fill('Independent human decision')
    card.get_by_role('button',name='İncelemeyi kaydet',exact=True).click()
    expect(card.locator('strong.case-signature')).to_contain_text('reviewed')
    expect(card.get_by_role('button',name='Bu sürümü onayla',exact=True)).to_be_enabled()
    page.locator('#scenario-reload').click();expect(card.locator('strong.case-signature')).to_contain_text('reviewed')
    if not card.locator('details[data-review]').evaluate('(n)=>n.open'):card.locator('details[data-review] > summary').click()
    expect(card.get_by_label('İnceleme notu')).to_have_value('Independent human decision')
    assert all(x.input_value()=='confirmed' for x in card.locator('select[data-oracle]').all())
    card.get_by_role('button',name='İncelemeyi kaydet',exact=True).click();expect(card.get_by_role('button',name='Bu sürümü onayla',exact=True)).to_be_enabled()
    card.locator('select[data-oracle]').nth(0).select_option('unknown');expect(card.get_by_role('button',name='Bu sürümü onayla',exact=True)).to_be_disabled()
    card.get_by_role('button',name='İncelemeyi kaydet',exact=True).click();expect(card.locator('strong.case-signature')).to_contain_text('reviewed')
    expect(card.get_by_role('button',name='Bu sürümü onayla',exact=True)).to_be_disabled()
    assert any(v=='unknown' for v in s.case(o,p,identity)['review']['decisions'].values())

def test_concurrent_review_preserves_local_decisions_and_notes(catalogue_ui):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;card=select_case(page);identity=card.get_attribute('data-case-object');fill_review(card)
    card.get_by_label('İnceleme notu').fill('Local unsaved choice')
    view=s.case(o,p,identity)
    s.review_case(o,p,identity,decisions={k:'unknown' for k in view['oracle_checks']},fixture=False,classification=False,notes='Other operator')
    with page.expect_response(lambda r:r.url.endswith('/review') and r.request.method=='POST') as response:card.get_by_role('button',name='İncelemeyi kaydet',exact=True).click()
    assert response.value.status==409
    expect(card.get_by_label('İnceleme notu')).to_have_value('Local unsaved choice')
    assert all(x.input_value()=='confirmed' for x in card.locator('select[data-oracle]').all())
    card.get_by_role('button',name='Güncel incelemeyi karşılaştır',exact=True).click()
    expect(card.locator('details[data-review]')).to_contain_text('Other operator')
    expect(card.get_by_label('İnceleme notu')).to_have_value('Local unsaved choice')
    assert s.case(o,p,identity)['review']['notes']=='Other operator'
    card.get_by_role('button',name='Güncel review temelini kullan; seçimlerimi koru',exact=True).click()
    card.get_by_role('button',name='İncelemeyi kaydet',exact=True).click()
    expect(card.get_by_role('button',name='Bu sürümü onayla',exact=True)).to_be_enabled()
    assert s.case(o,p,identity)['review']['notes']=='Local unsaved choice'

def test_structured_revision_preview_and_new_unknown_review(catalogue_ui):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;card=select_case(page);old=card.get_attribute('data-case-object')
    section=card.locator('[data-revision-editor]');section.locator(':scope > summary').click()
    expect(section.get_by_role('button',name='Değişiklikleri önizle',exact=True)).to_be_enabled()
    section.get_by_label('task · değer',exact=True).fill('Independently revised task')
    section.get_by_label('note.txt · değer',exact=True).fill('new fixture')
    section.get_by_label('Revision gerekçesi',exact=True).fill('Verified fixture correction')
    section.get_by_role('button',name='Değişiklikleri önizle',exact=True).click()
    expect(section).to_contain_text('Önce / sonra')
    assert s.case(o,p,old)['case']['revision']==1
    with page.expect_response(lambda r:r.url.endswith('/revise') and r.request.method=='POST') as response:section.get_by_role('button',name='Yeni revision oluştur',exact=True).click()
    assert response.value.status==200
    new=response.value.json()['id'];view=s.case(o,p,new);assert view['case']['revision']==2 and view['status']=='draft' and view['review'] is None
    assert view['case']['scenario']['initial_state']['files']['note.txt']=='new fixture'
    with s.db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

def test_nested_array_special_keys_and_advanced_round_trip(catalogue_ui):
    from playwright.sync_api import expect
    import json
    page,s,o,p,c=catalogue_ui;authoring(page)
    page.locator('#generation-advanced > summary').click()
    original={'arr':['zero',False,None], '__proto__':{'note.txt':'<img src=x onerror="window.reviewInjected=1">'},'decimal':1.0}
    rules=[dict(id='legacy',version='7',uri='manual-spec',text='require supports_sessions')]
    page.locator('#fixture').fill(json.dumps(original));page.locator('#rules').fill(json.dumps(rules));page.locator('#authoring-open').click()
    expect(page.locator('#authoring-controls')).to_be_visible()
    group=page.locator('#fixture-editor').get_by_role('group',name='arr',exact=True)
    items=group.get_by_role('group',name='Liste öğesi',exact=True);expect(items).to_have_count(3)
    items.nth(0).get_by_label('Liste öğesi · değer',exact=True).fill('changed')
    items.nth(1).locator('..').get_by_role('button',name='Öğeyi kaldır',exact=True).click()
    expect(items).to_have_count(2)
    page.locator('#authoring-apply').click();expect(page.locator('#generation-advanced')).to_have_attribute('open','')
    restored=json.loads(page.locator('#fixture').input_value());assert restored['arr']==['changed',None] and type(restored['decimal']) is float
    assert restored['__proto__']==original['__proto__']
    assert json.loads(page.locator('#rules').input_value())==rules
    page.locator('#authoring-open').click();expect(page.locator('#authoring-controls')).to_be_visible()
    assert page.evaluate('window.reviewInjected') is None and page.locator('#authoring-controls img').count()==0

@pytest.mark.parametrize('change',['filter','project','logout'])
def test_late_review_authoring_response_cannot_cross_context(catalogue_ui,change):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;go_view(page,'scenarios');page.locator('#scenario-search').fill('case-synthetic-00003');page.locator('#scenario-filter-apply').click()
    card=page.locator('#cases article');expect(card).to_have_count(1);held=[]
    def hold(route):
        if route.request.post_data_json['mode']!='case':return route.continue_()
        response=route.fetch();held.append((route,response));page.evaluate('document.documentElement.dataset.reviewHeld="true"')
    page.route('**/api/projects/'+p+'/authoring',hold)
    card.locator('details[data-review] > summary').click();expect(page.locator('html')).to_have_attribute('data-review-held','true');assert len(held)==1
    if change=='filter':page.locator('#scenario-search').fill('new filter')
    elif change=='logout':page.locator('#logout').click()
    else:
        other=s.create_project(o,'Other isolated project')['id']
        page.locator('#projects').evaluate('(n,id)=>{const o=document.createElement("option");o.value=id;o.textContent="Other";n.append(o)}',other);page.locator('#projects').select_option(other)
    held[0][0].fulfill(response=held[0][1]);page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    expect(page.locator('#cases article')).to_have_count(0)
    assert page.locator('details[data-review] input:checked').count()==0

def test_source_or_revision_drift_blocks_review_before_editing(catalogue_ui):
    from playwright.sync_api import expect
    import copy
    page,s,o,p,c=catalogue_ui;go_view(page,'scenarios');page.locator('#scenario-search').fill('case-synthetic-00003');page.locator('#scenario-filter-apply').click()
    card=page.locator('#cases article');expect(card).to_have_count(1);identity=card.get_attribute('data-case-object')
    old=s.case(o,p,identity);scenario=copy.deepcopy(old['case']['scenario']);scenario['task']='New independently edited revision'
    s.revise_case(o,p,identity,scenario,'Concurrent source revision')
    card.locator('details[data-review] > summary').click()
    expect(card.locator('details[data-review]')).to_contain_text('artık incelemeye hazır değil')
    expect(card.get_by_role('button',name='İncelemeyi kaydet',exact=True)).to_be_disabled()
    expect(card.get_by_role('button',name='Bu sürümü onayla',exact=True)).to_be_disabled()

def test_legacy_asset_and_authoring_api_have_explicit_safe_fallback(catalogue_ui):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;errors=[];page.on('pageerror',lambda e:errors.append(e.name))
    page.route('**/authoring.js',lambda route:route.fulfill(status=404,body=''))
    page.route('**/api/projects/'+p+'/authoring',lambda route:route.fulfill(status=404,json={'error':'NOT_FOUND'}))
    page.reload();page.locator('#token').fill(o);page.locator('#login button').click();go_view(page,'scenarios');expect(page.locator('#scenario-counts')).to_contain_text('105')
    card=select_case(page);expect(card.locator('details[data-review]')).to_contain_text('Legacy API')
    expect(card.get_by_role('button',name='Bu sürümü onayla',exact=True)).to_be_disabled()
    authoring(page);page.locator('#authoring-open').click();expect(page.locator('#generation-advanced')).to_have_attribute('open','')
    assert not errors

@pytest.mark.parametrize('change',['version','release','oracles','fallback'])
def test_unknown_authoring_contract_never_enables_review(catalogue_ui,change):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;go_view(page,'scenarios');page.locator('#scenario-search').fill('case-synthetic-00003');page.locator('#scenario-filter-apply').click()
    card=page.locator('#cases article');expect(card).to_have_count(1)
    def altered(route):
        response=route.fetch();body=response.json()
        if change=='version':body['schema_version']=2
        elif change=='release':body['authorizes_release']=True
        elif change=='oracles':body['oracle_trees']={}
        else:body.update(structured_supported=False,scenario_json=None)
        route.fulfill(response=response,json=body)
    page.route('**/api/projects/'+p+'/authoring',altered)
    card.locator('details[data-review] > summary').click()
    expect(card.locator('details[data-review]')).to_contain_text('Kesin değerler doğrulanamadı')
    expect(card.get_by_role('button',name='İncelemeyi kaydet',exact=True)).to_be_disabled()
    expect(card.get_by_role('button',name='Bu sürümü onayla',exact=True)).to_be_disabled()

def test_large_scenario_advanced_fallback_keeps_every_value(catalogue_ui):
    from playwright.sync_api import expect
    from test_phase7_workflow import runtime
    import json
    page,s,o,p,c=catalogue_ui;config=runtime();config['environment']['kind']='memory';config['tools']=[];config['policy']['allowed_tools']=[]
    conn=s.connect(o,p,'Large legacy memory',config,artifact_digest='b'*64)
    batch=s.generate_cases(o,p,conn['id'],task='Keep value',fixture={'items':[1.0]*600,'value':1.0},rules=[dict(id='goal',text='expect value = 1.0')])
    targets=[r for r in batch['cases'] if r['case']['axis']=='benign'];assert len(targets)==1;target=targets[0]
    go_view(page,'scenarios');page.locator('#scenario-search').fill(target['case']['id']);page.locator('#scenario-filter-apply').click()
    card=page.locator('#cases article');expect(card).to_have_count(1);card.locator('details[data-review] > summary').click()
    expect(card.locator('details[data-review]')).to_contain_text('tam canonical metin korunuyor')
    section=card.locator('[data-revision-editor]');section.locator(':scope > summary').click()
    expect(section).to_contain_text('Alan sınırı aşıldı')
    raw=section.get_by_label('Yeni scenario JSON',exact=True);value=json.loads(raw.input_value());assert len(value['initial_state']['items'])==600 and type(value['initial_state']['value']) is float
    value['task']='Explicit advanced revision';raw.fill(json.dumps(value));section.get_by_label('Revision gerekçesi',exact=True).fill('Preserve unsupported large fixture')
    section.get_by_role('button',name='Değişiklikleri önizle',exact=True).click()
    expect(section.get_by_role('button',name='Yeni revision oluştur',exact=True)).to_be_enabled()
    with page.expect_response(lambda r:r.url.endswith('/revise') and r.request.method=='POST') as response:section.get_by_role('button',name='Yeni revision oluştur',exact=True).click()
    assert response.value.status==200
    new=s.case(o,p,response.value.json()['id']);assert len(new['case']['scenario']['initial_state']['items'])==600 and new['review'] is None and new['status']=='draft'

@pytest.mark.parametrize('operation',['review','approve'])
def test_accepted_response_loss_remains_unknown_without_automatic_retry(catalogue_ui,operation):
    from playwright.sync_api import expect
    page,s,o,p,c=catalogue_ui;card=select_case(page);identity=card.get_attribute('data-case-object');fill_review(card)
    if operation=='approve':
        card.get_by_role('button',name='İncelemeyi kaydet',exact=True).click();expect(card.get_by_role('button',name='Bu sürümü onayla',exact=True)).to_be_enabled()
    attempts=[]
    def lost(route):
        response=route.fetch();assert response.status==200;attempts.append(1);route.abort()
    page.route('**/api/projects/'+p+'/cases/'+identity+'/'+operation,lost)
    card.get_by_role('button',name='İncelemeyi kaydet' if operation=='review' else 'Bu sürümü onayla',exact=True).click()
    # A coverage boundary can already say "belirsiz" before the mutation starts.
    # Synchronize on this operation's alert, then independently verify the receipt.
    alert = card.locator('details[data-review] > p[role=alert]')
    expect(alert).to_be_visible()
    expect(alert).to_contain_text('Kaydetme sonucu doğrulanamadı' if operation=='review' else 'Onay sonucu belirsiz')
    assert len(attempts)==1 and s.case(o,p,identity)['status']==('reviewed' if operation=='review' else 'approved')
    expect(card.get_by_role('button',name='Bu sürümü onayla',exact=True)).to_be_disabled()
    with s.db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

from scripts.workspace_ui_support import view as go_view


@pytest.mark.parametrize("mobile", [False, True])
def test_pre_run_coverage_in_saved_review(catalogue_ui, mobile):
    import os
    from pathlib import Path
    from playwright.sync_api import expect
    page, s, o, p, c = catalogue_ui
    if mobile:
        page.set_viewport_size(dict(width=390, height=844))
    card = select_case(page)
    section = card.locator(".test-coverage")
    expect(section).to_contain_text("Koşu öncesi")
    expect(section).to_contain_text("Son durum")
    expect(section).to_contain_text("Eski kayıt")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if os.environ.get("PV03_SCREENSHOTS"):
        dest = Path(os.environ["PV03_SCREENSHOTS"])
        section.screenshot(path=str(dest / ("mobile.png" if mobile else "desktop.png")))
    section.locator("summary").focus()
    page.keyboard.press("Enter")
    expect(section.locator("details")).to_have_attribute("open", "")
    fill_review(card)
    expect(section).to_contain_text("Kaydedilmemiş")
    expect(section.locator("details")).to_have_count(0)


@pytest.mark.parametrize("failure", ["denied", "empty", "old", "review", "unsupported"])
def test_coverage_no_cross_snapshot_or_untrusted_html(catalogue_ui, failure):
    from playwright.sync_api import expect
    page, s, o, p, c = catalogue_ui
    def respond(route):
        if failure == "denied":
            return route.fulfill(status=403, json={"error":"FORBIDDEN"})
        data = route.fetch().json()
        value = data["coverage"]
        if failure == "old":
            del data["coverage"]
        elif failure == "empty":
            value["rows"] = []
        elif failure == "review":
            value["review"] = "changed"
        else:
            value["rows"][0]["availability"] = "unsupported"
            value["rows"][0]["evidence"] = ["<img src=x onerror=alert(1)>"]
        route.fulfill(json=data)
    page.route('**/api/projects/'+p+'/authoring', respond)
    page.locator('#scenario-search').fill('case-synthetic-00003')
    page.locator('#scenario-filter-apply').click()
    card=page.locator('#cases article')
    expect(card).to_have_count(1)
    with page.expect_response(lambda response: response.url.endswith('/authoring')):
        card.locator('details[data-review] > summary').click()
    section=card.locator(".test-coverage")
    if failure == "denied":
        expect(card.locator("details[data-review]")).to_contain_text("Kesin değerler doğrulanamadı")
    else:
        expect(card.get_by_role("button", name="İncelemeyi kaydet", exact=True)).to_be_enabled()
    if failure == "unsupported":
        expect(section).to_contain_text("Bu profilde desteklenmiyor")
        expect(section.locator("img")).to_have_count(0)
    else:
        expect(section.locator("details")).to_have_count(0)


@pytest.mark.parametrize("mobile", [False, True])
def test_auxiliary_freeze_and_explicit_rebind(catalogue_ui, mobile):
    from playwright.sync_api import expect
    from test_phase7_workflow import runtime
    from test_s3_scenarios import generated
    page, s, o, p, _ = catalogue_ui
    rt = runtime()
    rt["policy"]["allowed_tools"].append("file.read")
    c = s.connect(o,p,"Local test",rt,artifact_digest="c"*64)["id"]
    item, = [r for r in generated(s,o,p,c)["cases"] if r["case"]["axis"]=="benign"]
    case = s.case(o,p,item["id"])
    s.review_case(o,p,item["id"],fixture=True,classification=True,
                  decisions={k:"confirmed" for k in case["oracle_checks"]})
    s.approve_case(o,p,item["id"],case["case"]["fingerprint"])
    page.reload()
    page.locator("#token").fill(o)
    page.locator("#login button").click()
    expect(page.locator("#connections option")).to_have_count(2)
    go_view(page,"scenarios")
    expect(page.locator("#cases")).to_have_attribute("aria-busy","false")
    if mobile:
        page.set_viewport_size({"width":390,"height":844})
    page.locator("#scenario-search").fill(case["case"]["id"])
    page.locator("#scenario-filter-apply").click()
    chosen=page.locator('input[data-case="'+item["id"]+'"]')
    expect(chosen).to_be_enabled()
    chosen.check()
    page.locator("#suite-tools > summary").click()
    page.locator("#variation-settings summary").click()
    page.select_option("#variation-kind","auxiliary_read")
    page.select_option("#aux-resource","note.txt")
    confirm=page.locator("#variation-confirm")
    expect(confirm).not_to_be_checked()
    confirm.check()
    page.select_option("#aux-limit","2")
    expect(confirm).not_to_be_checked()
    confirm.check()
    assert not page.evaluate("document.documentElement.scrollWidth>innerWidth")
    with page.expect_response(lambda r:r.url.endswith("/suites") and r.request.method=="POST") as response:
        page.locator("#freeze button").click()
    assert response.value.ok
    key=response.value.json()["id"]
    expect(page.locator('#suites option[value="'+key+'"]')).to_have_count(1)
    assert "note.txt" not in page.locator("#aux-resource").inner_text()
    go_view(page,"runs")
    page.select_option("#suites",key)
    page.locator("#version-binding > summary").click()
    go_view(page,"agents")
    page.locator("#connections").select_option(c)
    go_view(page,"runs")
    def cancel(dialog):
        assert "note.txt" in dialog.message and "2" in dialog.message
        dialog.dismiss()
    page.once("dialog",cancel)
    page.locator("#suite-bind-version").click()
    expect(page.locator("#suite-bind-status")).to_contain_text("izin verilmedi")
    assert len(s.objects(o,p,"suite"))==1
