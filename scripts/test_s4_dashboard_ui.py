"""Real HTTP/Chromium unified discovery acceptance with synthetic state.
PYTEST_DONT_REWRITE: credentials, private reports and source stay out of locals.
"""
import json
import re
import sys
from pathlib import Path
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from scripts.test_s3_workspace_ui import workspace_ui
pytestmark=pytest.mark.integration


def dashboard(page):
    from playwright.sync_api import expect
    expect(page.locator('body')).to_have_attribute('data-authenticated','true')
    if page.viewport_size['width']<=760:
        expect(page.locator('#workspace-menu')).to_be_visible()
        if page.locator('body').get_attribute('data-menu-open')!='true':
            page.locator('#workspace-menu').click()
    page.locator('[data-workspace="agents"]').click()
    expect(page.locator('#discovery-dashboard')).to_be_visible()
    expect(page.locator('#discovery-revision-picker')).to_be_attached()


@pytest.fixture
def populated(workspace_ui,tmp_path):
    from agentguard.management.http import running_server
    from agentguard.discovery.producer import inspect_claim
    from scripts.sprint1_verification_support import secure_fixture_directory
    from test_s4_topology import topology_claim
    from playwright.sync_api import expect
    page,*_=workspace_ui
    state=tmp_path/'dashboard';state.mkdir();secure_fixture_directory(state)
    s,o,p,w,root,operation,claim=topology_claim(state)
    result=inspect_claim(root,claim)
    receipt=s.finish_discovery(w['runner_token'],operation=operation['id'],lease=claim['lease'],result=result)
    with running_server(s) as url:
        page.goto(url);page.locator('#token').fill(o);page.locator('#login button').click()
        expect(page.locator('#projects')).to_have_value(p)
        expect(page.locator('body')).to_have_attribute('data-workspace-view','overview')
        yield page,s,o,p,claim['binding']['connection'],receipt,result


@pytest.mark.parametrize('viewport',[(1440,1000),(390,844)])
def test_unified_static_graph_filters_evidence_and_history(populated,viewport):
    from playwright.sync_api import expect
    page,s,o,p,c,receipt,result=populated
    page.set_viewport_size(dict(width=viewport[0],height=viewport[1]));dashboard(page)
    expect(page.locator('#discovery-revision-picker')).to_have_value(receipt['revision'])
    expect(page.locator('#discovery-panel-overview')).to_contain_text('Oluşturma noktaları')
    page.get_by_role('tab',name='Agent Architecture',exact=True).click()
    graph=page.locator('.discovery-graph');expect(graph).to_be_visible()
    expected=len(result['inventory']['agents']);expect(graph.locator('g')).to_have_count(min(40,expected))
    node=next(a for a in result['inventory']['agents'] if a['kind']=='construction')
    position=next(i for i,a in enumerate(result['inventory']['agents']) if a['id']==node['id'])
    label='Oluşturma noktası '+str(position+1)
    graph.get_by_role('button',name=label,exact=True).focus();page.keyboard.press('Enter')
    expect(page.locator('.discovery-selection')).to_contain_text(label)
    evidence_index=next(i for i,e in enumerate(result['inventory']['evidence']) if e['id'] in node['evidence'])
    page.locator('.discovery-selection').get_by_role('button',name='Kanıt '+str(evidence_index+1),exact=True).click()
    expect(page.get_by_role('tab',name='Evidence & Coverage')).to_have_attribute('aria-selected','true')
    expect(page.locator('[data-evidence-detail]')).to_contain_text('customer_reported')
    page.get_by_role('tab',name='Tools & Capabilities',exact=True).click()
    expect(page.locator('#discovery-panel-tools')).to_contain_text('filesystem.delete')
    page.get_by_label('Capability kategorisi',exact=True).select_option('filesystem.delete')
    expect(page.locator('#discovery-panel-tools')).to_contain_text('Potansiyel')
    page.get_by_role('tab',name='Discovery History',exact=True).click()
    expect(page.locator('#discovery-panel-history')).to_contain_text('completed')
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    assert page.evaluate('localStorage.length+sessionStorage.length')==0
    assert 'PRIVATE_PATH' not in page.locator('#discovery-dashboard').inner_text()
    assert 'SOURCE_MUST_NOT_EXECUTE' not in page.locator('#discovery-dashboard').inner_text()
    shots=Path('artifacts/s4-06-screenshots');shots.mkdir(parents=True,exist_ok=True)
    for tab,key in [('Discovery Overview','overview'),('Agent Architecture','architecture'),('Tools & Capabilities','tools'),('Evidence & Coverage','evidence'),('Discovery History','history')]:
        page.get_by_role('tab',name=tab,exact=True).click()
        page.evaluate('scrollTo(0,0)')
        page.screenshot(path=str(shots/(key+('-desktop.png' if viewport[0]>600 else '-mobile.png'))),full_page=True)
    with s.status_db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0


@pytest.mark.parametrize('viewport',[(1440,1000),(390,844)])
def test_existing_run_disclosure_and_runtime_timeline(workspace_ui,viewport):
    from playwright.sync_api import expect
    page,s,o,p,job,report,url=workspace_ui
    page.set_viewport_size(dict(width=viewport[0],height=viewport[1]));dashboard(page)
    page.get_by_role('tab',name='Runtime Observations',exact=True).click()
    panel=page.locator('#runtime-observations');expect(panel).to_be_attached();panel.locator(':scope > summary').click()
    page.locator('#runtime-job').select_option(job['id'])
    expect(page.locator('#runtime-static-revision')).to_have_value('__none__')
    assert not page.locator('#runtime-disclosure').is_checked()
    page.locator('#runtime-report').set_input_files(dict(name='synthetic-private.json',mimeType='application/json',buffer=json.dumps(report).encode()))
    posted=[];page.on('request',lambda r:posted.append(True) if r.method=='POST' and r.url.endswith('/runtime-observations') else None)
    page.locator('#runtime-observation-form button').click();assert not posted
    page.locator('#runtime-disclosure').check()
    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/runtime-observations')) as received:
        page.locator('#runtime-observation-form button').click()
    assert received.value.ok
    record=received.value.json();assert record['agent_invoked'] is False
    page.locator('#discovery-dashboard').get_by_role('button',name='Keşfi yenile',exact=True).click()
    page.get_by_role('button',name=re.compile(r'^Gözlem 1 ·')).click()
    expect(page.locator('#discovery-panel-runtime')).to_contain_text('Net state farkı')
    expect(page.locator('#discovery-panel-runtime')).to_contain_text('Agent.run invocation: bilinmiyor')
    assert 'worker_output' not in page.locator('#discovery-dashboard').inner_text()
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    with s.status_db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==1
    target=Path('artifacts/s4-06-screenshots');target.mkdir(parents=True,exist_ok=True)
    page.evaluate('scrollTo(0,0)')
    page.screenshot(path=str(target/('runtime-desktop.png' if viewport[0]>600 else 'runtime-mobile.png')),full_page=True)


def test_tabs_keyboard_and_logout_clear_private_context(populated):
    from playwright.sync_api import expect
    page,*_=populated;dashboard(page)
    tab=page.get_by_role('tab',name='Discovery Overview',exact=True);tab.focus();page.keyboard.press('ArrowRight')
    expect(page.get_by_role('tab',name='Agent Architecture',exact=True)).to_have_attribute('aria-selected','true')
    page.locator('#logout').click()
    expect(page.locator('#discovery-revision-picker')).to_have_count(0)
    expect(page.locator('.discovery-graph')).to_have_count(0)


@pytest.mark.parametrize('mode',['unsupported','denied','invalid'])
def test_unverified_index_never_becomes_zero_or_success(workspace_ui,mode):
    from playwright.sync_api import expect
    page,*_=workspace_ui
    page.route('**/discovery-dashboard?*',lambda route:route.fulfill(status=404 if mode=='unsupported' else 403 if mode=='denied' else 200,json={'error':'NOT_FOUND'} if mode=='unsupported' else {'error':'DENIED'} if mode=='denied' else {'schema_version':True,'authorizes_release':True}))
    from scripts.workspace_ui_support import view
    view(page,'agents')
    expect(page.locator('#discovery-dashboard-status')).to_contain_text('desteklemiyor' if mode=='unsupported' else 'doğrulanamadı')
    expect(page.locator('.discovery-metrics')).to_have_count(0)


def test_late_index_response_is_fenced_after_logout(workspace_ui):
    from playwright.sync_api import expect
    page,*_=workspace_ui;dashboard(page);held=[]
    def hold(route):
        held.append((route,route.fetch()));page.evaluate('()=>window.dashboardHeld=true')
    page.route('**/discovery-dashboard?*',hold)
    page.locator('#discovery-dashboard').get_by_role('button',name='Keşfi yenile',exact=True).click()
    page.wait_for_function('()=>window.dashboardHeld===true');page.locator('#logout').click()
    with page.expect_response(lambda r:'/discovery-dashboard?' in r.url):
        for route,response in held:route.fulfill(response=response)
    expect(page.locator('#discovery-revision-picker')).to_have_count(0)


def test_invalid_inventory_and_unknown_metrics_are_fail_closed(workspace_ui):
    page,*_=workspace_ui
    assert page.evaluate('()=>AGDiscovery.metrics(null,null).events') is None
    assert page.evaluate('()=>{try{AGDiscovery.inventory({schema_version:true,source_fingerprint:"a".repeat(64)});return false}catch{return true}}')
    assert page.evaluate('()=>{const i={schema_version:1,source_fingerprint:"a".repeat(64),agents:[],edges:[],capabilities:[],findings:[],evidence:[],coverage:[]};i.agents=Array(1001).fill({});try{AGDiscovery.inventory(i);return false}catch{return true}}')


@pytest.mark.parametrize('validity',['unknown','invalidated'])
def test_unverified_revision_cannot_keep_previous_summary(populated,validity):
    from playwright.sync_api import expect
    page,*_=populated;dashboard(page)
    expect(page.locator('.discovery-metrics')).to_be_visible()
    def reject(route):
        response=route.fetch();value=response.json();value['validity']=validity
        route.fulfill(response=response,json=value)
    page.route('**/discovery-revisions/*',reject)
    page.locator('#discovery-dashboard').get_by_role('button',name='Keşfi yenile',exact=True).click()
    expect(page.locator('#discovery-dashboard-status')).to_contain_text('sonuç gösterilmedi')
    expect(page.locator('.discovery-metrics')).to_contain_text('Bilinmiyor')
    assert page.locator('.discovery-graph').count()==0


def test_graph_pagination_cycles_and_private_labels_are_bounded(workspace_ui):
    from playwright.sync_api import expect
    page,*_=workspace_ui
    page.evaluate('''async()=>{
      const source='a'.repeat(64),project='b'.repeat(32),connection='c'.repeat(32),revision='d'.repeat(32);
      const evidence=[{id:'ev',origin:'static',authority:'customer_reported'}];
      const agents=Array.from({length:150},(_,k)=>({id:'node_'+k,kind:'definition',evidence:['ev'],name:'PRIVATE_SYMBOL_CANARY'}));
      const edges=Array.from({length:150},(_,k)=>({id:'edge_'+k,source:'node_'+k,target:'node_'+((k+1)%150),kind:'sequence',status:'potential',evidence:['ev']}));
      const inventory={schema_version:1,source_fingerprint:source,adapters:[{id:'agentguard.static_python',version:'1.0.0'}],agents,edges,evidence,capabilities:[],findings:[],coverage:[]};
      const host=document.createElement('div');host.id='graph-fixture';document.body.append(host);
      const api={context:()=>({project,connection,epoch:1}),operations:()=>{},runtime:()=>{},fetch:async route=>route.includes('discovery-dashboard')?{schema_version:1,project,connection,source_fingerprint:source,authorizes_release:false,agent_invoked:false,revisions:[{id:revision,validity:'current',source_fingerprint:source}],operations:[],has_more:false,total:0,automatic_revision:revision}:{id:revision,binding:{project,connection},inventory,authorizes_release:false,behavioral_evidence:false,validity:'current'}};
      await AGDiscovery.create(host,api).load();
    }''')
    host=page.locator('#graph-fixture')
    host.get_by_role('tab',name='Agent Architecture',exact=True).click()
    expect(host.locator('.discovery-graph g')).to_have_count(12)
    host.get_by_role('button',name='Sonraki node sayfası',exact=True).click()
    expect(host.locator('.discovery-graph g')).to_have_count(12)
    expect(host.locator('.discovery-graph')).to_contain_text('Agent tanımı 13')
    host.locator('details').filter(has_text='Klavye dostu node').locator('summary').click()
    host.get_by_role('button',name='Sonraki ilişkiler',exact=True).click()
    expect(host.get_by_role('button',name='Agent tanımı 150 → Agent tanımı 1 · Sıralı akış · potential',exact=True)).to_be_visible()
    assert 'PRIVATE_SYMBOL_CANARY' not in host.inner_text()
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')


@pytest.mark.parametrize("width",[1440,390])
def test_grounded_advisory(populated,width):
    from playwright.sync_api import expect
    page,s,o,p,c,receipt,result=populated
    page.set_viewport_size(dict(width=width,height=1000))
    dashboard(page)
    area=page.locator('#advisory-review')
    area.get_by_role('button',name='Risk önerilerini incele').click()
    expect(area).to_contain_text('Deterministik öneriler')
    expect(area).to_contain_text('Gerçek model kullanılmaz')
    card=area.locator('article').filter(has_text='Devir sırasında')
    expect(card).to_have_count(1)
    card.get_by_role('button').click()
    expect(card).to_contain_text('Çevrimdışı simülasyon')
    card.get_by_text('Kanıt ve sürüm ayrıntıları',exact=True).click()
    expect(card).to_contain_text('customer_reported')
    assert 'PRIVATE_PATH' not in area.inner_text()
    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
    with s.status_db() as db:
        assert not db.execute('SELECT 1 FROM jobs').fetchone()
    page.locator('#connections').dispatch_event('change')
    expect(page.get_by_text('Çevrimdışı simülasyon',exact=False)).to_have_count(0)



@pytest.mark.parametrize('switch',['revision','connection','project','logout'])
def test_late_advisory_is_discarded(populated,switch):
    from playwright.sync_api import expect
    page,s,o,p,*_=populated
    if switch=='project':
        target=s.create_project(o,'Separate project')['id']
        page.locator('#projects').evaluate('(el,id)=>el.add(new Option("Separate project",id))',target)
    dashboard(page)
    held=[]
    def hold(route):
        held.append((route,route.fetch()))
        page.evaluate('()=>window.analysisHeld=true')
    page.route('**/analyses',hold)
    page.locator('#advisory-review button').click()
    page.wait_for_function('()=>window.analysisHeld===true')
    if switch=='revision':
        page.locator('#discovery-revision-picker').select_option('')
    elif switch=='connection':
        page.locator('#connections').dispatch_event('change')
    elif switch=='project':
        page.locator('#projects').select_option(target)
    else:
        page.locator('#logout').click()
    assert len(held)==1 and held[0][1].ok
    with page.expect_response(lambda r:r.url.endswith('/analyses')):
        held[0][0].fulfill(response=held[0][1])
    page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
    expect(page.locator('#advisory-review article')).to_have_count(0)


def test_advisory_renders_text_only(populated):
    from playwright.sync_api import expect
    page,*_=populated
    dashboard(page)
    def inject(route):
        data=route.fetch().json()
        for item in data['recommendations'].values():
            item['impact']='<img src=x onerror="window.injected=true">'
        route.fulfill(json=data)
    page.route('**/analyses',inject)
    page.locator('#advisory-review button').click()
    expect(page.locator('#advisory-review')).to_contain_text('<img')
    expect(page.locator('#advisory-review img')).to_have_count(0)
    assert not page.evaluate('()=>window.injected===true')
