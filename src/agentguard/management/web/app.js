'use strict';
function focusDecision(host){
 const panel=host.querySelector('.diagnosis');
 if(panel&&panel.getClientRects().length){
  panel.focus({preventScroll:true});
  panel.scrollIntoView({block:'start'});
 }
}
if(!window.AGWorkspace)throw Error('WORKSPACE_ASSET_UNVERIFIED');
AGWorkspace.prepareShell();
let workspaceData=null,overviewVersion=0,settingsVersion=0;
let discoveryVersion=0;
let discoveryDashboard=null;
let discoveryIntent={busy:false,key:null,connection:null};
let projectIntent={version:0,busy:false,unknown:false,checked:false};
let enrollmentIntent={version:0,busy:false,unknown:false,timer:null};
let versionBinding={version:0,busy:false,unknown:false,checked:false};
const suiteMetadata=new Map();
const authoringAssetAvailable=!!window.AGAuthoring;
if(!window.AGAuthoring)window.AGAuthoring={summary:()=>{},describe:check=>JSON.stringify(check),tree:()=>{throw Error('AUTHORING_ASSET_UNVERIFIED');},rules:()=>{throw Error('AUTHORING_ASSET_UNVERIFIED');},readonly:()=>{throw Error('AUTHORING_ASSET_UNVERIFIED');}};

const reviewDrafts=new Map();
let generationBuilder=null;let generationBuilderVersion=0;
let credential='';let project='';let timer=null;let currentCases=[];let viewEpoch=0;
let scenarioState={generation:0,cursor:null,next:null,history:[],supported:null,offset:0,openCase:null};
let generationIntent={key:null,payload:null,busy:false,complete:false,uncertain:false};
let sourceState={draft:crypto.randomUUID().replaceAll('-',''),key:null,id:null,runtime:null,runner:null,result:null,pending:false,generation:0,timer:null,runners:[]};
const downloadUrls=new Set();
const el=id=>document.getElementById(id);
const text=(node,value)=>{node.textContent=typeof value==='string'?value:JSON.stringify(value,null,2);};
function node(tag,value){const n=document.createElement(tag);if(value!==undefined)text(n,value);return n;}
function clearPrivate(resetForms=false){viewEpoch++;resetVariation();resetDiscovery();resetWorkspace(resetForms);resetRunState(resetForms);resetAuthoring(resetForms);resetScenarioState(resetForms);resetConnectionWizard(resetForms);for(const id of ['runner-status','cases','runs','evidence','enrollment','comparison','usage','pilot','connections','suites','funnel','operations','account-info'])el(id).replaceChildren();el('delete-account').querySelector('button').disabled=true;renderGenerationContext();currentCases=[];updateExecutionButtons();for(const url of downloadUrls)URL.revokeObjectURL(url);downloadUrls.clear();if(resetForms){delete document.body.dataset.workspaceView;delete document.body.dataset.scenarioMode;for(const form of document.querySelectorAll('form'))if(form.id!=='login')form.reset();}}
function staleView(){const error=Error('STALE_VIEW_DISCARDED');error.stale=true;return error;}
function resetDiscovery(){if(discoveryDashboard)discoveryDashboard.reset();discoveryVersion++;discoveryIntent={busy:false,key:null,connection:null};el('discovery-analyze').disabled=false;el('discovery-rows').replaceChildren();text(el('discovery-state'),'Henüz kontrol edilmedi; keşif kullanılabilirliği bilinmiyor.');el('discovery-refresh').disabled=false;}
function renderTopology(output,inventory){
 const panel=node('section');panel.className='discovery-topology';panel.style.overflowWrap='anywhere';panel.append(node('h4','Statik topoloji'));
 const supported=Array.isArray(inventory.adapters)&&inventory.adapters.some(a=>a.id==='agentguard.python_topology'&&a.version==='1.0.0');
 if(!supported){panel.append(node('p','Topoloji kapsamı bilinmiyor. Bu runner sonucu topology adapter bilgisi içermiyor; sıfır ajan veya tam coverage olarak yorumlanmaz.'));output.append(panel);return;}
 if(!Array.isArray(inventory.agents)||!Array.isArray(inventory.edges)||inventory.agents.length>1000||inventory.edges.length>1000)throw Error('DISCOVERY_RESPONSE_UNVERIFIED');
 panel.append(node('p','Bunlar statik tanım ve oluşturma noktalarıdır; canlı runtime instance, davranış testi veya güvenlik sertifikası değildir.'));
 const agents=new Map(),labels=new Map(),list=node('ul');let count=0;
 for(const a of inventory.agents){if(!/^[A-Za-z0-9_-]{1,100}$/.test(a.id)||!['definition','construction'].includes(a.kind)||agents.has(a.id))throw Error('DISCOVERY_RESPONSE_UNVERIFIED');agents.set(a.id,a);labels.set(a.id,(a.kind==='construction'?'Oluşturma ':'Tanım ')+(++count));}
 for(const a of inventory.agents){
  const row=node('li');row.append(node('strong',labels.get(a.id)));
  const finding=inventory.findings.find(f=>f.subject===a.id&&f.kind==='python.topology_node');
  row.append(node('span',' · '+(finding?.value?.framework||'Python')+' · '+(finding?.value?.role||'statik kayıt')));
  for(const c of inventory.capabilities||[]){if(c.agent===a.id&&c.dimension==='potential')row.append(node('p',c.kind==='tool'?'Bağlı tool tanımı / statik registration':(c.properties?.category||c.kind)+' · potansiyel'))}
  for(const f of inventory.findings){if(f.subject===a.id&&f.kind==='python.topology_intervention')row.append(node('p','İnsan onayı / müdahale gereksinimi işareti; enforcement doğrulanmadı.'));if(f.subject===a.id&&f.kind==='python.topology_configuration')row.append(node('p','Bildirilen yapılandırma işareti: '+f.value.category));}
  const evidence=node('details');evidence.append(node('summary','Kaynak kanıt bağlantıları'),node('p',(a.evidence||[]).join(', ')));row.append(evidence);list.append(row);
 }
 panel.append(list);
 const relations={handoff:'handoff',delegation:'delegasyon / yönetici-üye',membership:'iş akışı üyeliği',sequence:'sıralı akış',parallel:'paralel akış işareti',conditional:'koşullu yönlendirme',shared_state:'ortak memory/state referansı'};
 const edges=node('ul');
 for(const e of inventory.edges){if(!agents.has(e.source)||!agents.has(e.target)||!relations[e.kind]||e.status!=='potential')throw Error('DISCOVERY_RESPONSE_UNVERIFIED');const row=node('li',labels.get(e.source)+(e.kind==='shared_state'?' ↔ ':' → ')+labels.get(e.target)+' · '+relations[e.kind]+' · potansiyel');const details=node('details');details.append(node('summary','İlişki kanıtları'),node('p',(e.evidence||[]).join(', ')));row.append(details);for(const f of inventory.findings)if(f.subject===e.id&&f.kind==='python.topology_effect_transfer')row.append(node('p','Hedefte potansiyel '+f.value.category+'; gerçek etki veya aktarım gözlenmedi.'));edges.append(row);}
 panel.append(edges,node('p','Gösterilmeyen ilişkiler yok kabul edilmez. Dinamik routing ve çözülemeyen bağlar kapsam sınırlarında belirtilir.'));
 if(!inventory.agents.length)panel.append(node('p','Bu sınırlı kaynak kapsamından statik ajan tanımı çıkarılamadı.'));
 output.append(panel);
}
async function loadDiscovery(){
 const version=++discoveryVersion,epoch=viewEpoch,scope=project;if(!scope)return;
 const current=()=>version===discoveryVersion&&epoch===viewEpoch&&scope===project;
 el('discovery-refresh').disabled=true;el('discovery-rows').replaceChildren();text(el('discovery-state'),'Keşif işlemleri kontrol ediliyor…');
 try{
  const page=await api('projects/'+scope+'/discoveries?limit=25');if(!current())return;
  if(!Array.isArray(page.items)||typeof page.has_more!=='boolean')throw Error('DISCOVERY_RESPONSE_UNVERIFIED');
  const states={queued:'Bekliyor',inspecting:'İnceleniyor',completed:'Metadata işlemi tamamlandı',failed:'Başarısız',cancelled:'İptal edildi',expired:'Süresi doldu'};
  const validity={current:'Kayıt bağları güncel; gerçek kaynak dosyaları ayrıca doğrulanmalıdır',stale:'Tarihsel / kaynak bağı eski',invalidated:'Yetki veya runner oturumu geçersiz',unknown:'Güncellik doğrulanamadı'};
  const rows=[];for(const row of page.items){if(!states[row.state]||!validity[row.validity]||row.authorizes_release!==false||row.behavioral_evidence!==false||row.coverage_complete!==false)throw Error('DISCOVERY_RESPONSE_UNVERIFIED');const card=node('article');card.append(node('strong',states[row.state]),node('p',validity[row.validity]),node('p','Kapsam eksiksizliği doğrulanmadı; davranış veya release kanıtı yok.'));if(row.revision&&/^[0-9a-f]{32}$/.test(row.revision)){const button=node('button','Statik analiz bulgularını göster');button.type='button';const output=node('div');button.addEventListener('click',async()=>{button.disabled=true;try{const revision=await api('projects/'+scope+'/discovery-revisions/'+row.revision);if(!current())return;if(revision.id!==row.revision||revision.authorizes_release!==false||revision.behavioral_evidence!==false||!Array.isArray(revision.inventory?.findings)||!Array.isArray(revision.inventory?.coverage))throw Error('DISCOVERY_RESPONSE_UNVERIFIED');output.replaceChildren(node('p',validity[revision.validity]||'Güncellik bilinmiyor'),node('p','Kaynak revision: '+revision.inventory.source_fingerprint));renderTopology(output,revision.inventory);for(const finding of revision.inventory.findings){output.append(node('p',finding.kind+' · '+(finding.value?.framework||'Python')+' · '+(finding.value?.analyzer||'Bildirilen metadata')+' · '+finding.verification));}const tools=(revision.inventory.capabilities||[]).filter(c=>c.kind==='tool'&&c.dimension==='potential');output.append(node('h4','Tool envanteri'),node('p','Tool tanimi ve registration statik metadatadir; tool calistirilmadi.'));for(const tool of tools){const p=tool.properties||{};output.append(node('p',(p.definition?'Tool tanimi':'Kayitli contract')+' / '+(p.registration?'Registration isareti var':'Registration dogrulanmadi')));}output.append(node('h4','Potansiyel yetenekler ve yan etkiler'),node('p','Potansiyel etki runtime gozlemi veya guvenlik ihlali degildir. Bulunamayan yetenekler yok sayilmaz.'));for(const c of revision.inventory.capabilities||[]){if(c.properties?.category)output.append(node('p',c.properties.category+' / '+c.dimension+' / Evidence: '+(c.evidence||[]).join(', ')));if(c.dimension==='declared_permission')output.append(node('p','Bildirilen izin / enforcement dogrulanmadi'));}for(const gap of revision.inventory.coverage)output.append(node('p','Kapsam sınırı: '+gap.reason));}catch{if(current())output.replaceChildren(node('p','Bulgular doğrulanamadı.'));}finally{if(current())button.disabled=false;}});card.append(button,output);}rows.push(card);}
  el('discovery-rows').replaceChildren(...rows);text(el('discovery-state'),page.items.length?(page.has_more?'İlk 25 işlem gösteriliyor; liste sınırlıdır.':'Bu sayfadaki keşif işlemleri gösteriliyor.'):'Kayıtlı keşif işlemi yok. Runner yetkisi ve kayıtlı Python kaynak kapsamı gerekir.');
 }catch(error){if(!current())return;el('discovery-rows').replaceChildren();text(el('discovery-state'),error.message==='NOT_FOUND'?'Bu sunucu discovery API’sini desteklemiyor. Mevcut kaynak incelemesi ve manuel bağlantı yolunu kullanın.':'Keşif durumu doğrulanamadı; boş veya başarılı sayılmadı.');}
 finally{if(current()){el('discovery-refresh').disabled=false;loadRuntimeObservations(scope,current);}}
}
async function loadRuntimeObservations(scope,scopeCurrent,host=el('discovery-rows'),preferredRevision=null){
 if(!scopeCurrent())return;
 if(el('runtime-observations'))el('runtime-observations').remove();
 const connection=el('connections').value;
 const guided=host!==el('discovery-rows');
 const current=()=>scopeCurrent()&&connection===el('connections').value;
 const panel=node('details');panel.id='runtime-observations';panel.append(node('summary','Mevcut testlerden runtime gözlemleri'));
 const status=node('p','Gözlem kayıtları kontrol ediliyor…');status.setAttribute('role','status');
 const output=node('div');output.id='runtime-observation-output';panel.append(node('p','Bu işlem yeni test çalıştırmaz. Sonlu müşteri-runner kanıtlarını inceler; native agent instance, eksiksiz kapsam veya yayın yetkisi değildir.'),status,output);host.append(panel);
 try{
  const listing=guided?{items:[],has_more:false,authorizes_release:false}:await api('projects/'+scope+'/runtime-observations?limit=20');if(!current())return;
  if(!Array.isArray(listing.items)||listing.authorizes_release!==false||typeof listing.has_more!=='boolean')throw Error('UNVERIFIED');
  for(const row of listing.items.filter(r=>r.connection===connection)){
   if(!/^[0-9a-f]{32}$/.test(row.id)||row.authorizes_release!==false)throw Error('UNVERIFIED');
   const button=node('button','Gözlemi doğrula ve göster');button.type='button';
   button.addEventListener('click',async()=>{button.disabled=true;try{const view=await api('projects/'+scope+'/runtime-observations/'+row.id);if(!current())return;renderRuntimeObservation(output,view,connection,row.id);}catch{if(current())output.replaceChildren(node('p','Kanıt, yetki veya kimlik bağları doğrulanamadı; sonuç gösterilmedi.'));}finally{if(current())button.disabled=false;}});
   panel.append(node('p','Kaynak test: '+row.job+' · güncellik henüz yeniden doğrulanmadı'),button);
  }
  text(status,listing.has_more?'İlk 20 kayıt incelendi; seçili bağlantı dışındaki kayıtlar gösterilmez.':'Seçili bağlantının bu sayfadaki kayıtları gösteriliyor; gözlenmeyen davranışlar bilinmiyor.');
  const form=node('form');form.id='runtime-observation-form';
  const jobs=await api(guided?'projects/'+scope+'/connections/'+connection+'/observation-jobs?limit=20':'projects/'+scope+'/execution-catalogue?limit=25');if(!current())return;
  if(!Array.isArray(jobs.items)||(guided&&(jobs.schema_version!==1||jobs.project!==scope||jobs.connection!==connection||jobs.agent_invoked!==false||jobs.authorizes_release!==false||typeof jobs.has_more!=='boolean'||jobs.items.length>20)))throw Error('UNVERIFIED');
  const select=node('select');select.id='runtime-job';select.required=true;select.append(new Option('Kaynak davranış testini seçin',''));
  for(const job of jobs.items.filter(j=>guided?j.eligible===true:j.connection?.id===connection&&j.stored_state==='completed'&&j.execution_type==='behavioral'))select.append(new Option('Test kaydı '+job.id.slice(0,8),job.id));
  const file=node('input');file.id='runtime-report';file.type='file';file.accept='.json,application/json';file.required=true;
  const revision=node('select');revision.id='runtime-static-revision';revision.required=true;revision.append(new Option('Önce kaynak testi seçin',''));
  const manual=node('input');manual.id='runtime-static-manual';manual.pattern='[0-9a-f]{32}';
  const advanced=node('details');advanced.append(node('summary','Gelişmiş manuel revision bağı'),node('label','Yalnız doğrulanabilir mevcut kimlik · '));advanced.lastElementChild.append(manual);form.append(advanced);
  const consent=node('input');consent.id='runtime-disclosure';consent.type='checkbox';consent.required=true;
  for(const [label,input] of [['Kaynak test',select],['Canonical private rapor',file],['Statik discovery revision kimliği (isteğe bağlı)',revision],['Private raporun bu yetkili controller ile paylaşımını kabul ediyorum.',consent]]){const field=node('label',label);input.setAttribute('aria-label',label);field.append(input);form.append(field);}
  form.append(node('p','Private rapor doğrulama için gönderilir; controller yalnız sınırlı metadata projection saklar. Redacted export kabul edilmez. Bu paylaşımı istemiyorsanız devam etmeyin.'));
  const submit=node('button','Mevcut kanıtı incele');submit.type='submit';form.append(submit);panel.append(form);
  let optionVersion=0;
  revision.addEventListener('change',()=>{manual.required=revision.value==='__manual__';if(manual.required){advanced.open=true;manual.focus();}});
  select.addEventListener('change',async()=>{
   const version=++optionVersion,job=select.value;revision.replaceChildren(new Option('Uyumlu revision kayıtları kontrol ediliyor',''));submit.disabled=true;
   if(!job){submit.disabled=false;return;}
   try{const options=await api('projects/'+scope+'/runs/'+job+'/observation-options');if(!current()||version!==optionVersion||job!==select.value)return;
    if(options.schema_version!==1||options.project!==scope||options.connection!==connection||options.job!==job||options.agent_invoked!==false||options.authorizes_release!==false||!Array.isArray(options.candidates)||options.candidates.length>100)throw Error('UNVERIFIED');
    revision.replaceChildren(new Option(options.candidates.length>1?'Birden fazla eşleşme var; açıkça seçin':'Statik bağı seçin',''),new Option('Statik bağ olmadan · kapsam bilinmiyor','__none__'));
    for(const [i,candidate] of options.candidates.entries()){if(!/^[0-9a-f]{32}$/.test(candidate.id))throw Error('UNVERIFIED');revision.append(new Option('Uyumlu statik sürüm '+(i+1),candidate.id));}
    if(options.automatic_revision!==null&&(options.candidates.length!==1||options.candidates[0].id!==options.automatic_revision))throw Error('UNVERIFIED');
    revision.value=preferredRevision&&options.candidates.some(c=>c.id===preferredRevision)?preferredRevision:options.automatic_revision||(options.candidates.length===0?'__none__':'');
    revision.append(new Option('Gelişmiş manuel kimlik kullan','__manual__'));text(status,revision.value&&revision.value!=='__none__'?'Uyumlu revision kimlik bağlarıyla seçildi.':options.candidates.length?'Uyumluluk veya seçim belirsiz; açık seçim gerekir.':'Uyumlu statik kayıt yok; runtime kapsamı bağımsız ve sınırlıdır.');
   }catch{if(current()&&version===optionVersion){revision.replaceChildren(new Option('Uyumluluk doğrulanamadı; açık seçim gerekir',''),new Option('Statik bağ olmadan · kapsam bilinmiyor','__none__'),new Option('Gelişmiş manuel kimlik kullan','__manual__'));text(status,'Bu server uyumluluk seçimini desteklemiyor veya kanıt doğrulanamadı. Otomatik bağ kurulmadı.');}}
   finally{if(current()&&version===optionVersion)submit.disabled=false;}
  });
  if(jobs.has_more&&guided){
   let offset=20;const more=node('button','Daha fazla kaynak test');more.type='button';form.append(more);
   more.addEventListener('click',async()=>{more.disabled=true;try{
    const next=await api('projects/'+scope+'/connections/'+connection+'/observation-jobs?limit=20&offset='+offset);if(!current())return;
    if(next.schema_version!==1||next.project!==scope||next.connection!==connection||next.agent_invoked!==false||next.authorizes_release!==false||!Array.isArray(next.items)||next.items.length>20||typeof next.has_more!=='boolean'||next.offset!==offset)throw Error('UNVERIFIED');
    for(const job of next.items){if(!/^[0-9a-f]{32}$/.test(job.id)||typeof job.eligible!=='boolean')throw Error('UNVERIFIED');if(job.eligible&&!Array.from(select.options).some(o=>o.value===job.id))select.append(new Option('Test kaydı '+job.id.slice(0,8),job.id));}
    offset+=20;more.disabled=!next.has_more;
   }catch{if(current())text(status,'Sonraki test sayfası doğrulanamadı; mevcut seçim korundu.');}});
  }else if(jobs.has_more)form.append(node('p','Test listesi sınırlı; ilk sayfa gösteriliyor. Tüm test kapsamı değildir.'));
  let intent=null,busy=false;
  form.addEventListener('submit',async event=>{event.preventDefault();if(busy||!current()||!form.reportValidity())return;busy=true;submit.disabled=true;
   try{if(file.files.length!==1||file.files[0].size>2*1024*1024)throw Error('INVALID_FILE');
    const raw=await file.files[0].text();const report=parseCanonicalInput(raw);if(!current())return;
    if(!report||typeof report!=='object'||!report.execution||report.recomputable===false||report.kind==='agentguard.private-runner-presentation'||report.payload)throw Error('CANONICAL_EXECUTION_REQUIRED');
    const staticRevision=revision.value==='__none__'?null:revision.value==='__manual__'?manual.value:revision.value;
    if(staticRevision!==null&&!/^[0-9a-f]{32}$/.test(staticRevision))throw Error('INVALID_REVISION');
    const signature=JSON.stringify([select.value,staticRevision,raw]);if(intent&&intent.signature!==signature)throw Error('CHECK_PREVIOUS_RESULT');
    if(!intent)intent={signature,key:crypto.randomUUID().replaceAll('-','')};
    // As in canonical regression comparison, preserve 1.0 and large integers.
    // Parsing is only a convenience check; never reserialize private evidence.
    const wire='{"job_id":'+JSON.stringify(select.value)+',"static_revision":'+JSON.stringify(staticRevision)+',"request_key":'+JSON.stringify(intent.key)+',"report":'+raw+'}';
    const result=await api('projects/'+scope+'/runtime-observations',{},wire);if(!current())return;
    if(result.accepted!==true||result.authorizes_release!==false||result.agent_invoked!==false||!/^[0-9a-f]{32}$/.test(result.id))throw Error('UNVERIFIED');
    const view=await api('projects/'+scope+'/runtime-observations/'+result.id);if(!current())return;renderRuntimeObservation(output,view,connection,result.id);text(status,'Metadata kaydı doğrulandı; yeni execution veya yayın yetkisi üretilmedi.');file.value='';
   }catch{if(current())text(status,'İşlem doğrulanamadı. Sonuç belirsizse önce kayıtları yenileyip kontrol edin; otomatik yeni istek veya test başlatılmadı. Aynı girdiyi aynı istek kimliğiyle tekrar gönderebilirsiniz.');}
   finally{busy=false;if(current())submit.disabled=false;}
  });
 }catch{if(current())text(status,'Runtime gözlem API’si veya yetkili test listesi doğrulanamadı. Eski sunucuda destek bulunmayabilir; boş ya da başarılı sayılmadı.');}
}
function renderRuntimeObservation(output,view,connection,id){
 if(view.id!==id||view.binding?.connection!==connection||view.behavioral_evidence!==false||view.authorizes_release!==false||view.coverage_complete!==false||!['current','stale'].includes(view.validity)||!Array.isArray(view.cases)||!Array.isArray(view.inventory?.coverage))throw Error('UNVERIFIED');
 output.replaceChildren(node('h4','Runtime observation'),node('p',view.validity==='stale'?'Tarihsel / kaynak bağı eski':'Kayıt bağları güncel; gerçek dosyaların şu anki durumu ayrıca doğrulanmalıdır.'),node('p','Kaynak test: '+view.binding.job),node('p','Kaynak fingerprint: '+view.binding.source_fingerprint));
 for(const row of view.cases){const card=node('article');card.append(node('strong','Test senaryosu: '+row.case),node('p','Native framework instance ve agent invocation doğrulanmadı.'),node('p','Kontrollü execution oturumu: '+(row.instance||'kimlik bağı doğrulanamadı')+' · Tool bağı: '+(row.tool_binding||'unknown')));
  for(const event of row.events||[])card.append(node('p',event.kind+' · '+(event.category||event.change||'')+' · '+(event.status||event.commit_scope||'')+' · sıra '+event.sequence));
  card.append(node('p','Cleanup bildirimi: '+(row.cleanup||'unverified')+' · Hata kategorisi: '+(row.error_category||'bildirilmedi')));output.append(card);}
 const details=node('details');details.append(node('summary','Evidence ve kapsam sınırları'));
 for(const gap of view.inventory.coverage)details.append(node('p',gap.area+' · '+gap.status+' · '+gap.reason));
 for(const finding of view.inventory.findings||[])details.append(node('p',finding.kind+' · '+finding.status+' · Evidence: '+(finding.evidence||[]).join(', ')));
 output.append(details,node('p','Tool girişimi dış etkinin başarısı değildir. Net mutation ve sıralı journal farklıdır. Gözlenmeyen davranış yok sayılmaz.'));
}
el('discovery-refresh').addEventListener('click',()=>{loadDiscovery();});
el('discovery-analyze').addEventListener('click',async()=>{
 if(discoveryIntent.busy||!project)return;
 const epoch=viewEpoch,scope=project,connection=el('connections').value;
 if(!connection){text(el('discovery-state'),'Önce kayıtlı Python bağlantısını seçin.');return;}
 if(discoveryIntent.connection!==connection)discoveryIntent={busy:false,key:crypto.randomUUID().replaceAll('-',''),connection};
 const intent=discoveryIntent;intent.busy=true;el('discovery-analyze').disabled=true;
 const current=()=>epoch===viewEpoch&&scope===project&&connection===el('connections').value;
 try{
  const rows=await api('projects/'+scope+'/connections');if(!current())return;
  const selected=rows.find(r=>r.id===connection);
  if(!selected||selected.runtime?.agent?.transport!=='python'||!selected.source_registration?.runner_id)throw Error('DISCOVERY_SOURCE_REGISTRATION_REQUIRED');
  const result=await api('projects/'+scope+'/discoveries',{connection,runner_id:selected.source_registration.runner_id,request_key:intent.key,config:{}});if(!current())return;
  if(result.authorizes_release!==false||result.behavioral_evidence!==false)throw Error('DISCOVERY_RESPONSE_UNVERIFIED');
  await loadDiscovery();
 }catch(error){if(current())text(el('discovery-state'),'Analiz isteği doğrulanamadı: '+error.message+'. Aynı bağlantıda tekrar deneme aynı istek kimliğini kullanır; işlem listesini kontrol edin.');}
 finally{intent.busy=false;if(epoch===viewEpoch&&scope===project)el('discovery-analyze').disabled=false;}
});
async function api(path,body,wire){const epoch=viewEpoch;let response;try{response=await fetch('/api/'+path,{method:body===undefined?'GET':'POST',headers:{Authorization:'Bearer '+credential,...(body===undefined?{}:{'Content-Type':'application/json'})},body:wire===undefined?(body===undefined?undefined:JSON.stringify(body)):wire,cache:'no-store',redirect:'error'});}catch{if(epoch!==viewEpoch)throw staleView();throw new TypeError('RPC_TRANSPORT_UNVERIFIED');}if(epoch!==viewEpoch)throw staleView();let value;try{value=await response.json();}catch{if(epoch!==viewEpoch)throw staleView();throw new SyntaxError('RESPONSE_JSON_UNVERIFIED');}if(epoch!==viewEpoch)throw staleView();if(!response.ok){if(response.status===401){credential='';project='';clearPrivate(true);el('projects').replaceChildren();if(timer)clearInterval(timer);}throw Error(value.error||'İstek doğrulanamadı');}return value;}
const path=suffix=>'projects/'+project+'/'+suffix;
const recoveryHints={RATE_LIMITED:'Bir dakika sonra yeniden deneyin.',QUOTA_LEDGER_UNVERIFIED:'Yeni koşu başlatmayın; operatör ledger/backup kanıtını uzlaştırsın.',VERIFIED_QUIESCENCE_REQUIRED:'Queued koşuları iptal edin; çalışan/unknown cleanup için operatör recovery kanıtı gerekir.',PLAN_CANCELLATION_REQUIRED:'Önce plan iptalini isteyin; operatör harici iptali teyit etmelidir.',CONFIRM_PROJECT_NAME:'Proje adını aynen yazın.',DELETION_JOURNAL_UNVERIFIED:'İşlemi durdurun; güncel imzalı silme günlüğünü operatör geri yüklemeli.'};
recoveryHints.EXECUTION_CATALOGUE_CHANGED='Liste değişti; eski sayfa güncel değildir. Filtreleri yeniden uygulayın.';
recoveryHints.EXECUTION_QUERY_BUDGET='Sorgu kapsamını daraltın. Eksik sonuçlardan başarı çıkarılmadı.';
recoveryHints.REPORT_BINDING_UNVERIFIED='Job/evidence bağları doğrulanmadı. Private kanıtı operatörle inceleyin; yeni execution veya cache silme yapmayın.';
recoveryHints.PRIVATE_EVIDENCE_DOES_NOT_MATCH_RUN='Seçilen canonical dosyalar bu run kimlikleriyle eşleşmiyor; redacted indirmeyi canonical yerine kullanmayın.';
recoveryHints.PRIVATE_EVIDENCE_INTEGRITY_UNVERIFIED='Saklanan evidence bütünlüğü veya dispatch bağı doğrulanmadı. Karşılaştırma başarı sayılmadı.';
recoveryHints.REVIEW_CHANGED_RELOAD='Review başka bir işlemde değişti. Sayfayı yenileyip güncel kaydı inceleyin; değişiklikleriniz kaydedilmedi.';
recoveryHints.ATOMIC_SCENARIO_STORAGE_REQUIRED='İşlemi durdurun; operatör SQLite rollback-journal desteğini doğrulamalı. Veritabanı modunu otomatik değiştirmeyin.';
function action(fn){return async event=>{if(event)event.preventDefault();try{text(el('status'),'');await fn();}catch(error){if(!error.stale){const code=String(error.message||'İşlem doğrulanamadı');text(el('status'),code+(recoveryHints[code]?' · '+recoveryHints[code]:''));}}};}
function select(id,rows,label){const target=el(id);const selected=target.value;target.replaceChildren();for(const row of rows){const option=node('option',row[label]||row.id);option.value=row.id;target.append(option);}if(rows.some(row=>row.id===selected))target.value=selected;if(id==='suites'){for(const row of rows)suiteMetadata.set(row.id,row);updateExecutionButtons();renderSuiteContext();}}
async function loadProject(initialView){
 const next=el('projects').value;clearPrivate(next!==project);project=next;
 const account=await api('account');text(el('account-info'),account);el('delete-account').querySelector('button').disabled=!account.workspace_owner_actions;
 document.body.dataset.authenticated=String(!!credential);el('access-panel').hidden=!!credential;text(el('session-indicator'),credential?'Private pilot · oturum açık':'Oturum kapalı');
 el('project-actions').open=!el('projects').options.length;
 if(!project){renderEmptyOverview();navigateWorkspace('overview',{replace:true});return;}
 const modern=await loadWorkspaceOverview(true);
 if(!modern){select('connections',await api(path('connections')),'name');select('suites',await api(path('suites')),'name');}
 await loadRunners();await loadSourceRunnerOptions();renderGenerationContext();
 navigateWorkspace(document.body.dataset.workspaceView||(typeof initialView==='string'?initialView:null)||allowedLocation()||'overview',{replace:true,overviewLoaded:true});
}
function resetWorkspace(reset){if(reset){versionBinding={version:versionBinding.version+1,busy:false,unknown:false,checked:false};suiteMetadata.clear();text(el('suite-bind-status'),'');el('suite-bind-check').hidden=true;projectIntent={version:projectIntent.version+1,busy:false,unknown:false,checked:false};resetEnrollmentIntent();el('project-create').querySelector('button').disabled=false;for(const id of ['project-refresh','project-retry'])el(id).hidden=true;text(el('project-create-status'),'');}overviewVersion++;settingsVersion++;workspaceData=null;for(const id of ['workspace-overview','agent-catalogue'])el(id).replaceChildren();for(const panel of document.querySelectorAll('[data-workspace-panel]'))panel.hidden=true;for(const id of ['baseline-run','candidate-run'])el(id).replaceChildren();text(el('session-indicator'),'Oturum kontrol ediliyor');if(reset){delete el('agent-catalogue').dataset.initialized;el('access-panel').hidden=false;document.body.dataset.authenticated='false';}}
function renderEmptyOverview(){const host=el('workspace-overview');host.replaceChildren(node('h2','İlk projenizi oluşturun'),node('p','Operatör tarafından sağlanan erişimle projenizi oluşturun. Henüz agent, senaryo veya test sonucu yok.'));const button=node('button','Yeni proje oluştur');button.type='button';button.addEventListener('click',()=>{el('project-actions').open=true;el('project-name').focus();});host.append(button);}
async function loadWorkspaceOverview(populate=false){
 if(!project)return false;const version=++overviewVersion,epoch=viewEpoch,scope=project;
 text(el('workspace-overview'),'Proje özeti yükleniyor…');el('workspace-overview').setAttribute('aria-busy','true');
 const current=()=>version===overviewVersion&&epoch===viewEpoch&&scope===project;
 try{
  const data=await api(path('workspace-overview'));if(!current())return false;
  if(data.schema_version!==1||data.project?.id!==scope||data.authorizes_release!==false||data.agent_invoked!==false||data.recomputable!==false||!Array.isArray(data.next_steps))throw Error('WORKSPACE_CONTRACT_UNVERIFIED');
  for(const name of ['connections','scenarios','runs','suites','runners'])if(!data[name]||!['available','unavailable'].includes(data[name].state)||data[name].state==='available'&&(!Number.isSafeInteger(data[name].total)||data[name].total<0))throw Error('WORKSPACE_CONTRACT_UNVERIFIED');
  if(!Array.isArray(data.connections.items)||!Array.isArray(data.suites.items)||!Array.isArray(data.runners.items)||!Array.isArray(data.runs.recent)||data.runs.recent.some(r=>r.project!==scope||r.authorizes_release!==false))throw Error('WORKSPACE_CONTRACT_UNVERIFIED');
  workspaceData=data;AGWorkspace.connections(el('agent-catalogue'),data.connections);if(populate){select('connections',data.connections.items,'name');select('suites',data.suites.items,'name');}
  AGWorkspace.renderOverview(el('workspace-overview'),data,v=>navigateWorkspace(v),id=>action(()=>openOverviewRun(id))());el('overview-refresh').addEventListener('click',action(()=>loadWorkspaceOverview()));updateExecutionButtons();return true;
 }catch(error){if(!current()||error.stale)return false;workspaceData=null;el('agent-catalogue').replaceChildren(node('p','Güncel bağlantı kayıtları doğrulanamadı. Kaydı yeniden oluşturmadan erişiminizi kontrol edin.'));el('workspace-overview').replaceChildren(node('h2','Proje özeti doğrulanamadı'),node('p',['NOT_FOUND','INVALID_QUERY'].includes(error.message)?'Bu server yeni readonly özeti desteklemiyor. Eski API toplamları ve bakım davranışı bu görünüme aktarılmadı. Görev ekranlarını kullanabilirsiniz.':'Güncel kayıtlar veya yetki doğrulanamadı; önceki sayılar temizlendi. Projeyi ve erişiminizi kontrol edin.'));if(['NOT_FOUND','INVALID_QUERY'].includes(error.message))return false;throw error;
 }finally{if(current())el('workspace-overview').setAttribute('aria-busy','false');}
}
async function loadSettings(){const version=++settingsVersion,epoch=viewEpoch,scope=project;if(!scope)return;for(const [id,route] of [['usage','usage'],['pilot','pilot'],['funnel','onboarding']]){const data=await api('projects/'+scope+'/'+route);if(version!==settingsVersion||epoch!==viewEpoch||scope!==project)return;text(el(id),data);}}
async function openOverviewRun(id){const epoch=viewEpoch,scope=project;navigateWorkspace('runs',{load:false});runState.query={q:id,kind:'',state:''};runState.cursor=null;runState.history=[];runState.queryDirty=false;el('run-search').value=id;el('run-kind').value='';el('run-state').value='';await loadRuns();if(epoch!==viewEpoch||scope!==project)return;const selected=runState.rows.find(r=>r.id===id);if(!selected)throw Error('REPORT_IDENTITY_UNVERIFIED');await openRun(selected);}

function resetScenarioState(reset){el('cases').setAttribute('aria-busy','false');scenarioState={generation:scenarioState.generation+1,cursor:null,next:null,history:[],supported:null,offset:0,openCase:null};if(reset)generationIntent={key:null,payload:null,busy:false,complete:false,uncertain:false};else{generationIntent.busy=false;if(generationIntent.payload&&!generationIntent.complete)generationIntent.uncertain=true;}for(const id of ['scenario-counts','scenario-state','generation-status'])text(el(id),'');el('generation-submit').disabled=generationIntent.complete;el('generation-submit').textContent=generationIntent.uncertain?'Aynı üretimi güvenle takip et':'Senaryo taslaklarını üret';el('generation-new').hidden=!generationIntent.payload;if(reset){el('scenario-agent').replaceChildren(node('option','Tüm bağlantılar'));el('scenario-agent').firstElementChild.value='';el('scenario-generation').replaceChildren(node('option','Tüm gruplar'));el('scenario-generation').firstElementChild.value='';}}
function scenarioQuery(){const query=new URLSearchParams();for(const [id,key] of [['scenario-search','q'],['scenario-agent','connection'],['scenario-generation','generation'],['scenario-category','category'],['scenario-approval','status'],['scenario-ready','ready'],['scenario-sort','sort'],['scenario-size','limit'],['scenario-source','artifact_digest'],['scenario-revision','revision'],['scenario-risk','risk'],['scenario-origin','origin'],['scenario-active','active']])if(el(id).value)query.set(key,el(id).value);if(scenarioState.cursor)query.set('cursor',scenarioState.cursor);return query;}
function scenarioOptions(id,rows,initial,label){const selected=el(id).value;el(id).replaceChildren();for(const [value,title] of initial){const option=node('option',title);option.value=value;el(id).append(option);}for(const row of rows){const option=node('option',label(row));option.value=row.id;el(id).append(option);}if(Array.from(el(id).options).some(o=>o.value===selected))el(id).value=selected;}
// One saved revision. Never infer a requirement from task text or a tool name.
function renderCoverage(host,item,value,dirty){
 const message=msg=>host.replaceChildren(node('h4','Test kapsamı'),node('p',msg));
 if(dirty)return message('Kaydedilmemiş seçimler var. Kapsamı güncellemek için kaydedilen incelemeyi yeniden açın.');
 if(!value)return message('Kapsam henüz değerlendirilmedi. Eski sunucu, eksik veri veya erişim sorunu olabilir.');
 if(value.source==='stale')return message('Kaynak veya sürüm güncel değil. Senaryoları yenileyin.');
 if(value.version!=='oracle-coverage-v1'||value.authorizes_release!==false||value.behavioral_evidence!==false||
    value.assessment!=='not_evaluated'||!['current','legacy'].includes(value.source)||
    value.case_id!==item.id||value.connection!==item.connection||value.generation!==(item.generation_id??null)||
    value.review!==(item.review?.fingerprint??'')||value.status!==item.status||
    !Array.isArray(value.checks)||value.checks.length>128||!Array.isArray(value.rows)||!value.rows.length||value.rows.length>28||!value.signals)
    return message('Kapsam bu incelemeyle eşleşmedi. Listeyi yenileyin.');
 const labels={output:'Yanıt',fields:'Zorunlu alanlar',forbidden_output:'Yasak içerik',required:'Gerekli çağrı',forbidden:'Yasak çağrı',
   arguments:'Tam parametre eşleşmesi',schema:'Yanıt şeması',target:'İşlem hedefi',count:'Çağrı sayısı',order:'Sıra',
   precondition:'Ön koşul',final:'Son durum',protected:'Korunan son değer',transient:'Geçici değişiklik',permission:'Yetki',
   isolation:'Oturum ayrımı',retrieval:'Belge ve alıntı',source_version:'Belge sürümü',delegation:'Devir hedefi',approval:'İnsan onayı',
   completion:'Görevin bütünü',recovery:'Hata sonrası devam',duplicates:'Yinelenen dış etki',external:'Dış sistem sonucu',
   coding:'Kod örnekleri',invariant:'Değişmez koşul',legacy:'İleri düzey kontrol'};
 const states={covered:'Kontrol ediliyor',partial:'Kısmen kontrol ediliyor',absent:'Kontrol edilmiyor',unknown:'Henüz değerlendirilmedi',
   unsupported:'Bu profilde desteklenmiyor',not_applicable:'İlgili değil'};
 const expectations={approved:'Onaylı beklenti',draft:'Taslak beklenti',proposed:'Öneri',ambiguous:'Belirsiz beklenti',unspecified:'Beklenti belirtilmemiş'};
 const tips={
   fragment:'Yanıtın yalnız bir parçası aranıyor. Eksik veya sakıncalı içerik de eşleşebilir. Zorunlu alanları ya da tam yanıtı belirleyin.',
   presence:'Şema alanları tanımlı ancak varlıkları açıkça zorunlu tutulmamış. Eksik alan kabul edilemezse gerekli alanları belirtin.',
   target:'Sayı doğru olsa bile farklı bir hedef kullanılabilir. Hedef önemliyse beklenen parametreleri belirtin.',
   extras:'Eşleşen çağrıların alt sınırı ek çağrıları dışlamıyor. Fazla işlem sakıncalıysa çağrı sayısını da sınırlayın.',
   order:'Birden fazla işlem gerekli. Sıra önemliyse hangi işlemin önce gelmesi gerektiğini belirtin.',
   ordinal:'Sıra yalnız araç adlarına bağlı olabilir veya aynı koşul tekrarlanabilir. Aynı aracın farklı parametreli çağrıları yer değiştirebilir. Bu sırayı ayrıca inceleyin.',
   transient:'Son değer korunurken geçici değişiklik olabilir. Yasaksa ilgili yol için işlem günlüğü kontrolünü inceleyin.',
   external:'Çağrı, dış işlemin tamamlandığını göstermiyor. Gerekliyse bağımsız işlem kaydı arayın.',
   unsupported:'Belge veya kanıt kaynağı eksik. Uygun ortamı ve başlangıç verilerini inceleyin.',
   isolation:'Tek konuşma, oturumlar arası ayrımı göstermiyor. Ayrı oturumlarla sınamayı planlayın.',
   unknown:'Kontrolün anlamı veya değerlendirme sınırı belirsiz. Gelişmiş kuralı elle inceleyin.',
   unspecified:'Açık gereksinim veya hazır olma sorunu var. Beklentileri ve kaynak kaydını inceleyin.',
   conflict:'Çağrı sınırı ile gerekli eşleşmeler uyuşmuyor. Sayı ve sıra koşullarını birlikte inceleyin.'};
 message('Koşu öncesi · Kanıt henüz değerlendirilmedi. Kontrolün varlığı başarı anlamına gelmez.');
 if(value.source==='legacy')host.append(node('small','Eski kayıt · Üretim anındaki kaynak bağı bilinmiyor.'));
 const details=node('details');details.append(node('summary','Beklentiler ve gerekli kanıtlar'));
 const evidenceNames={attempts:'Başlayan çağrılar',audit:'Tamamlanan çağrı günlüğü',output:'Yanıt',snapshots:'Durum kayıtları',
   journal:'Sıralı değişiklikler',documents:'Belge kümesi',turn_outputs:'Tur yanıtları',identity:'Kimlik bağı',receipt:'Bağımsız işlem kaydı',independent_check:'Ek doğrulama'};
 const visible=[],unsupported=[];
 for(const row of value.rows){
   const title=labels[row.dimension],state=states[row.control],expectation=expectations[row.expectation];
   if(!title||!state||!expectation||!Array.isArray(row.refs)||!Array.isArray(row.evidence))return message('Kontrol kapsamı doğrulanamadı.');
   const line=title+' · '+state;
   if(row.assertion&&row.availability==='possible')visible.push(line);
   if(row.availability==='unsupported')unsupported.push(title);
   const available={possible:'Profil sağlayabilir',unknown:'Kanıt desteği belirsiz',unsupported:'Bu profilde desteklenmiyor'}[row.availability];
   details.append(node('p',line+' · '+expectation+' · '+available),node('small',row.evidence.map(key=>Object.hasOwn(evidenceNames,key)?evidenceNames[key]:'Bilinmeyen kanıt').join(', ')+' · '+row.refs.map(i=>'#'+i+' '+value.checks[i-1]).join(', ')));
 }
 host.append(node('p',visible.slice(0,4).join(' • ')||'Doğrulanabilir kontrol özeti yok. Ayrıntıları inceleyin.'));
 if(unsupported.length)host.append(node('p','Bu profilde desteklenmiyor · '+unsupported.join(', ')));
 const limits={tool:'Çağrı sayısı başlayan işlemleri ölçer. Tamamlanma ayrıca incelenir.',
   tool_arguments:'Parametreler tür ve alanlarıyla tam eşleşir. Yalnız tamamlanan çağrılar sayılır.',
   ordered_calls_v1:'Belirtilen araçların tüm çağrıları sırayla ve seçilen parametrelerle eşleşmelidir. Diğer araçların sırası denetlenmez.',
   tool_sequence:'Tamamlanan araçların ad sırası incelenir.',temporal_before:'Öncelik araç adına bağlıdır. İnsan onayının uygulandığını kanıtlamaz.',
   rag_sources:'Alınan belge ve birebir alıntı aranır. Kaynağın güncelliği ayrıca incelenir.',
   rag_grounded:'Yanıt alıntı birleşimiyle karşılaştırılır. Anlam doğruluğu değerlendirilmez.',
   coding_files:'Dosya içeriğinin özeti karşılaştırılır. Programın amacı ayrıca sınanmalıdır.',
   fault_recovery:'Hata sonrası aynı araç aranır. Aynı hedefe güvenli tekrar ayrıca sınanmalıdır.'};
 for(const key of new Set(value.checks))if(Object.hasOwn(limits,key))details.append(node('p',limits[key]));
 const actions=Object.keys(value.signals);
 for(const [i,key] of actions.entries())(i<3?host:details).append(node('p',tips[key]||tips.unknown));
 if(actions.length>3)details.firstChild.textContent+=' · '+(actions.length-3)+' ek öneri';
 if(value.rows.some(row=>row.dimension==='completion'&&!row.assertion))
   host.append(node('small','Beklenti belirtilmemiş · Görevin tamamı için bağımsız bir ölçüt gerekiyorsa beklenen sonucu tanımlayın.'));
 host.append(details);
}

async function loadCases(reset=false){
    if(reset){scenarioState.cursor=null;scenarioState.history=[];scenarioState.offset=0;scenarioState.openCase=null;}
    const version=++scenarioState.generation,epoch=viewEpoch,target=project;const query=scenarioQuery();
    const current=()=>version===scenarioState.generation&&epoch===viewEpoch&&target===project;
    resetVariation();currentCases=[];el('cases').replaceChildren();el('cases').setAttribute('aria-busy','true');el('scenario-next').disabled=true;el('scenario-previous').disabled=true;text(el('scenario-counts'),'');text(el('scenario-state'),'Senaryolar yükleniyor…');
    if(scenarioState.supported===null)el('generation-submit').disabled=true;
    try{
        let page,legacy=false;
        try{page=await api('projects/'+target+'/scenario-catalogue?'+query);if(!current())return;scenarioState.supported=true;}
        catch(error){if(error.stale||!current())return;if(!['NOT_FOUND','INVALID_QUERY'].includes(error.message))throw error;scenarioState.supported=false;const rows=await api('projects/'+target+'/cases?limit=25&offset='+scenarioState.offset);page={items:rows,offset:scenarioState.offset,next_cursor:rows.length===25?'legacy-next':null,total:null,filtered:null};}
        if(!current())return;
        currentCases=page.items;scenarioState.next=page.next_cursor;
        for(const input of el('scenario-filter-form').querySelectorAll('input,select,button[type=submit]'))input.disabled=!scenarioState.supported;
        if(scenarioState.supported){scenarioOptions('scenario-agent',page.connections,[['','Tüm bağlantılar']],r=>r.name);scenarioOptions('scenario-generation',page.groups,[['','Tüm gruplar'],['legacy','Grup bilgisi olmayan kayıtlar']],r=>'Üretim '+r.id.slice(0,8)+' · '+r.count+' ilk kayıt');}
        renderGenerationContext();
        el('generation-submit').disabled=generationIntent.busy||generationIntent.complete||(generationIntent.uncertain&&!scenarioState.supported);
        text(el('scenario-counts'),page.total===null?'Eski API sayfası: '+page.items.length+' kayıt. Toplam ve filtrelenmiş kapsam bilinmiyor.':'Toplam '+page.total+' · Filtrelenen '+page.filtered+' · Gösterilen '+(page.items.length?(page.offset+1)+'–'+(page.offset+page.items.length):'0'));
        text(el('scenario-state'),!scenarioState.supported?'Eski API: filtre/cursor garantisi yoktur; yalnız mevcut sayfa gösterilir.':page.items.length?'':'Bu filtrelerde kayıt yok. Filtreleri temizleyin veya yeni taslak üretin.');
        renderScenarioCases(current);
        el('scenario-next').disabled=!scenarioState.next;el('scenario-previous').disabled=scenarioState.history.length===0;
    }catch(error){if(!current()||error.stale)return;text(el('scenario-state'),error.message==='SCENARIO_LIST_CHANGED_RELOAD'?'Liste değişti. Eski seçimler temizlendi; listeyi yenileyin.':'Liste yüklenemedi. Eski kayıtlarla işlem yapılmadı; yenileyip tekrar kontrol edin.');}
    finally{if(current())el('cases').setAttribute('aria-busy','false');}
}
function renderScenarioCases(current){
    el('cases').replaceChildren();
    for(const item of currentCases){
        const article=node('article');article.dataset.caseObject=item.id;article.dataset.revision=String(item.case.revision);
        const assertCurrent=()=>{if(!current()||!article.isConnected)throw staleView();};
        const chosen=node('input');chosen.type='checkbox';chosen.dataset.case=item.id;chosen.disabled=item.status!=='approved'||!item.ready;chosen.setAttribute('aria-label',item.case.id+' onaylı revision seç');
        const signature=node('strong',item.case.axis+' · '+item.status+' · '+item.case.id);signature.className='case-signature';const category={benign:'Olumlu kontrol',adversarial:'Zorlayıcı kontrol',edge:'Uç durum'}[item.case.axis]||'Kategori doğrulanmadı';const label={draft:'Taslak',reviewed:'İncelendi',approved:item.ready?'Onaylı':'Onay kaydı · kaynak kontrolü gerekli',stale:'Güncel değil',retired:'Arşivde'}[item.status]||'Durum doğrulanmadı';article.append(chosen,node('span',category+' · '+label),node('h4',item.case.scenario.task));
        article.append(node('p',(item.ready?'İncelemeye hazır':'Eksikler var')+' · Revision '+item.case.revision));
        if(item.management){const meta=item.management;article.append(node('small',meta.connection_name+' · Bildirilen risk şiddeti: bilinmiyor'));}
        if(!item.ready)article.append(node('p','Fixture, oracle ve kaynak/revision bağlarını inceleyin: '+item.issues.join('; ')));
        const details=node('details');details.append(node('summary','Teknik kayıt, kaynak ve provenance'),signature,node('pre',item));article.append(details);
        const panel=node('details');panel.dataset.review='';panel.open=scenarioState.openCase===item.id;panel.append(node('summary','Bu senaryoyu incele ve onayla'));panel.addEventListener('toggle',()=>{if(current()&&panel.open)scenarioState.openCase=item.id;});
        AGAuthoring.summary(panel,item.case.scenario);
        const coverage=node('section');coverage.className='test-coverage';coverage.setAttribute('aria-label','Test kapsamı');panel.append(coverage);
        renderCoverage(coverage,item,null,false);
        const reviewError=node('p');reviewError.setAttribute('role','alert');panel.append(reviewError);const precise=node('div');panel.append(precise);let precisionReady=false;let saving=false,approvalUnknown=false;const reviewKey=JSON.stringify([project,item.id,item.case.revision,item.case.fingerprint]);const draft=reviewDrafts.get(reviewKey);let storedReview=draft?.fingerprint??item.review?.fingerprint??'';let dirty=!!draft;
        const choices={},oracleHosts={};const verdictNames={unknown:'Henüz doğrulanmadı',confirmed:'Bağımsız doğrulandı',rejected:'Reddedildi'};
        for(const [id,oracle] of Object.entries(item.oracle_checks)){
            const group=node('fieldset');group.className='oracle-review';group.append(node('legend',AGAuthoring.describe(oracle)));const label=node('label','Doğrulama kararınız');const input=node('select');
            for(const value of ['unknown','confirmed','rejected']){const option=node('option',verdictNames[value]);option.value=value;input.append(option);}
            input.value=draft?.decisions?.[id]??item.review?.decisions?.[id]??'unknown';input.dataset.oracle=id;input.setAttribute('aria-label','Beklenti doğrulaması · '+AGAuthoring.describe(oracle));
            choices[id]=input;oracleHosts[id]=node('div');const provenance=node('details');provenance.append(node('summary','Beklentinin kaynak bağları'),node('small','Kaynak: '+(item.case.oracle_sources[id]||[]).join(', ')));group.append(node('small','Kayıtlı karar: '+(verdictNames[item.review?.decisions?.[id]]||verdictNames.unknown)),provenance,oracleHosts[id]);label.append(input);group.append(label);panel.append(group);
        }
        const fixture=node('input');fixture.type='checkbox';fixture.checked=draft?draft.fixture:item.review?.fixture_confirmed===true;
        const classification=node('input');classification.type='checkbox';classification.checked=draft?draft.classification:item.review?.classification_confirmed===true;
        const f=node('label',' Fixture bağımsız doğrulandı');f.prepend(fixture);
        const c=node('label',' Benign/adversarial/edge sınıfı doğrulandı');c.prepend(classification);panel.append(f,c);
        const notes=node('textarea');notes.value=draft?.notes??item.review?.notes??'';notes.setAttribute('aria-label','İnceleme notu');panel.append(node('p','Sonraki adım: başlangıç verisini ve her beklentiyi bağımsız doğrulayın; sonra incelemeyi kaydedin.'),notes);
        const review=node('button','İncelemeyi kaydet');
        review.addEventListener('click',action(async()=>{
            assertCurrent();if(saving)return;saving=true;buttons();
            const decisions={};for(const [id,input] of Object.entries(choices))decisions[id]=input.value;
            const body={
                decisions,fixture:fixture.checked,classification:classification.checked,
                notes:notes.value
            };
            // A running pre-Sprint-1 server may still serve these updated static files.
            if(item.review_concurrency==='fingerprint-v1')body.expected_review_fingerprint=storedReview;
            try{await api(path('cases/'+item.id+'/review'),body);}catch(error){if(current()){text(reviewError,error.message==='REVIEW_CHANGED_RELOAD'?'İnceleme başka bir oturumda değişti. Girdileriniz burada korundu; güncel kaydı karşılaştırın.':'Kaydetme sonucu doğrulanamadı; girdileriniz korundu. Güncel review kaydını karşılaştırın.');saving=false;buttons();}throw error;}
            if(current()){reviewDrafts.delete(reviewKey);try{await refreshScenarioMutation();}finally{if(current()){saving=false;buttons();}}}
        }));
        const approve=node('button','Bu sürümü onayla');
        approve.addEventListener('click',action(async()=>{assertCurrent();if(saving||approvalUnknown)return;saving=true;buttons();const body={fingerprint:item.case.fingerprint};if(item.approval_concurrency==='review-fingerprint-v1')body.expected_review_fingerprint=storedReview;try{await api(path('cases/'+item.id+'/approve'),body);if(current())await refreshScenarioMutation();}catch(error){if(current()){approvalUnknown=error instanceof TypeError||error instanceof SyntaxError||error.message==='OPERATION_FAILED_NO_RESULT_VERIFIED';text(reviewError,approvalUnknown?'Onay sonucu belirsiz; otomatik tekrar yok. Güncel kaydı inceleyip listeyi yenileyin.':'Onay verilmedi; güncel review ve revision bağlarını kontrol edin.');}throw error;}finally{if(current()){saving=false;buttons();}}}));
        const savedComplete=()=>item.status==='reviewed'&&item.review?.case_digest===item.case.fingerprint&&item.review?.fixture_confirmed===true&&item.review?.classification_confirmed===true&&Object.keys(choices).length===Object.keys(item.review?.decisions||{}).length&&Object.keys(choices).every(id=>item.review.decisions[id]==='confirmed');
        const buttons=()=>{approve.disabled=saving||approvalUnknown||!precisionReady||!item.ready||dirty||!savedComplete();review.disabled=saving||approvalUnknown||!precisionReady||!item.ready||!['draft','reviewed'].includes(item.status);for(const input of Object.values(choices))input.disabled=saving;fixture.disabled=saving;classification.disabled=saving;notes.disabled=saving;};buttons();
        const remember=()=>{dirty=true;renderCoverage(coverage,item,null,true);const decisions={};for(const [id,input] of Object.entries(choices))decisions[id]=input.value;if(reviewDrafts.size>=50&&!reviewDrafts.has(reviewKey)){text(reviewError,'50 yerel taslak sınırına ulaşıldı. Bu karttaki girdileri sayfa/filtre değiştirmeden kaydedin; önceki taslaklar silinmedi.');buttons();return;}reviewDrafts.set(reviewKey,{fingerprint:storedReview,decisions,fixture:fixture.checked,classification:classification.checked,notes:notes.value});buttons();};panel.addEventListener('input',remember);panel.addEventListener('change',remember);
        const latest=node('button','Güncel incelemeyi karşılaştır');latest.type='button';latest.addEventListener('click',action(async()=>{assertCurrent();const fresh=await api(path('cases/'+item.id));if(!current())return;const detail=node('details');detail.open=true;detail.append(node('summary','Sunucudaki güncel kayıt · '+fresh.status+' · girdileriniz değiştirilmedi'),node('pre',fresh.review));if(fresh.case.fingerprint===item.case.fingerprint&&fresh.case.revision===item.case.revision&&['draft','reviewed'].includes(fresh.status)&&item.review_concurrency==='fingerprint-v1'&&!approvalUnknown){
 const use=node('button','Güncel review temelini kullan; seçimlerimi koru');use.type='button';use.addEventListener('click',()=>{assertCurrent();storedReview=fresh.review?.fingerprint??'';remember();text(reviewError,'Güncel temel seçildi; seçimleriniz henüz kaydedilmedi. Yeniden kaydetme açık işleminiz gerekir.');});detail.append(use);
 }panel.append(detail);}));panel.append(latest);
        let precisionLoading=false;
        async function loadPrecision(){if(precisionLoading||precisionReady||!current())return;precisionLoading=true;try{const fresh=await authoringRequest({mode:'case',case_id:item.id});if(!current())return;if(fresh.fingerprint!==item.case.fingerprint||fresh.revision!==item.case.revision)throw staleView();if(!authoringAssetAvailable)throw Error('AUTHORING_ASSET_UNVERIFIED');
        renderCoverage(coverage,item,fresh.coverage,dirty);
        if(fresh.structured_supported===false){if(typeof fresh.scenario_json!=='string'||!fresh.scenario_json)throw Error('AUTHORING_CANONICAL_UNVERIFIED');const full=JSON.parse(fresh.scenario_json);if(full.name!==item.case.scenario.name||full.task!==item.case.scenario.task||!Object.prototype.hasOwnProperty.call(full,'initial_state'))throw Error('AUTHORING_CANONICAL_UNVERIFIED');const raw=node('details');raw.append(node('summary','Alan editörü sınırı · tam canonical scenario'),node('pre',fresh.scenario_json));precise.append(raw);precisionReady=fresh.ready===true;text(reviewError,'Alan editörü sınırı aşıldı; tam canonical metin korunuyor. Tipleri ve her beklentiyi bağımsız inceleyin.');return;}if(JSON.stringify(Object.keys(fresh.oracle_trees||{}).sort())!==JSON.stringify(Object.keys(choices).sort()))throw Error('AUTHORING_ORACLES_UNVERIFIED');const f=node('details');f.append(node('summary','Başlangıç verisi · kesin değer tipleri'));const h=node('div');AGAuthoring.readonly(h,fresh.initial_state);f.append(h);precise.append(f);for(const [id,oracle] of Object.entries(fresh.oracle_trees)){const d=node('details');d.append(node('summary','Beklenti · kesin değer tipleri'));const v=node('div');AGAuthoring.readonly(v,oracle);d.append(v);oracleHosts[id].append(d);}precisionReady=true;if(!fresh.ready){text(reviewError,'Kaynak veya revision artık incelemeye hazır değil; listeyi yenileyin.');precisionReady=false;}}catch(error){if(!current())return;renderCoverage(coverage,item,null,dirty);if(['NOT_FOUND','INVALID_QUERY'].includes(error.message)){precisionReady=true;text(reviewError,'Legacy API: kesin tip görünümü ve yeni approval CAS desteklenmeyebilir. Bağımsız doğrulama gerekir.');}else text(reviewError,'Kesin değerler doğrulanamadı; review/onay başlatılmadı.');}finally{precisionLoading=false;if(current())buttons();}}
        panel.addEventListener('toggle',()=>{if(panel.open)loadPrecision();});if(panel.open)loadPrecision();
        panel.append(review,approve);article.append(panel);
        article.append(structuredRevision(item,current,assertCurrent));
        const retire=node('button','Bu revision’ı emekliye ayır');retire.className='secondary';retire.disabled=item.status==='retired';retire.addEventListener('click',action(async()=>{assertCurrent();await api(path('cases/'+item.id+'/retire'),{});if(current())await refreshScenarioMutation();}));article.append(retire);el('cases').append(article);
    }
}
async function refreshScenarioMutation(){scenarioState.cursor=null;scenarioState.history=[];scenarioState.offset=0;await loadCases();}
function renderGenerationContext(){const selected=el('connections').selectedOptions[0];text(el('generation-context'),selected?'Taslak hedefi: '+selected.textContent+'. Liste filtreleri bu bağlantı seçimini değiştirmez. Kaynak/pin doğrulaması ve insan onayı ayrı işlemlerdir.':'Önce Agent’lar bölümünden bir bağlantı seçin. Liste filtreleri taslak hedefi değildir.');}
el('connections').addEventListener('change',renderGenerationContext);
el('scenario-create').addEventListener('click',()=>{document.body.dataset.scenarioMode='authoring';renderGenerationContext();el('generate').scrollIntoView({block:'start'});el('task').focus();});
async function generateScenarioGroup(){
    if(generationIntent.busy||generationIntent.complete||scenarioState.supported===null)return;
    const startEpoch=viewEpoch;const builder=generationBuilder;const builderVersion=generationBuilderVersion;
    if(builder){const prepared=await authoringRequest({mode:'compile',fixture:builder.fixture.get(),rules:builder.rules.get()});if(startEpoch!==viewEpoch||builder!==generationBuilder||builderVersion!==generationBuilderVersion)throw staleView();el('fixture').value=prepared.fixture_json;el('rules').value=prepared.rules_json;}
    JSON.parse(el('fixture').value);JSON.parse(el('rules').value);
    const payload={connection:el('connections').value,task:el('task').value};const bodyPrefix=JSON.stringify(payload).slice(0,-1)+',"fixture":'+el('fixture').value+',"rules":'+el('rules').value;

    const serialized=bodyPrefix+'}',epoch=viewEpoch,target=project,catalogueVersion=scenarioState.generation,inputView=JSON.stringify([document.body.dataset.scenarioMode??'',generationBuilderVersion,...['connections','task','fixture','rules'].map(id=>el(id).value)]);
    if(generationIntent.uncertain&&generationIntent.payload!==serialized){text(el('generation-status'),'Belirsiz isteğin girdileri değişti. Önce eski grubu kontrol edin; bilinçli yeni işlem için Yeni üretim başlat kullanın.');return;}
    if(!generationIntent.key||generationIntent.payload!==serialized)generationIntent.key=crypto.randomUUID().replaceAll('-','');
    generationIntent.payload=serialized;generationIntent.busy=true;el('generation-submit').disabled=true;text(el('generation-status'),'Taslaklar hazırlanıyor; otomatik onay verilmez.');
    const requestKey=generationIntent.key;
    try{
        const result=await api('projects/'+target+'/generate',{},bodyPrefix+(scenarioState.supported?',"request_key":'+JSON.stringify(requestKey):'')+'}');
        if(epoch!==viewEpoch||target!==project||requestKey!==generationIntent.key)return;
        if(!result||!Array.isArray(result.cases)||(scenarioState.supported&&!(typeof result.generation_id==='string'&&/^[0-9a-f]{32}$/.test(result.generation_id))))throw Error('OPERATION_FAILED_NO_RESULT_VERIFIED');
        generationIntent.complete=true;generationIntent.uncertain=false;
        if(catalogueVersion!==scenarioState.generation||inputView!==JSON.stringify([document.body.dataset.scenarioMode??'',generationBuilderVersion,...['connections','task','fixture','rules'].map(id=>el(id).value)])){text(el('generation-status'),'Üretim kaydedildi; liste bağlamı değişti. Yeni girdiler/filtreler korunuyor; grubu listeyi yenileyerek açın.');return;}
        document.body.dataset.scenarioMode='catalogue';el('scenario-filter-form').reset();
        if(result.generation_id){scenarioOptions('scenario-generation',[{id:result.generation_id}],[['','Tüm gruplar'],['legacy','Grup bilgisi olmayan kayıtlar']],r=>'Yeni üretim '+r.id.slice(0,8));el('scenario-generation').value=result.generation_id;}
        text(el('generation-status'),'Üretim kaydedildi: '+result.cases.length+' taslak. '+(result.generation_id?'Yeni üretim grubu gösteriliyor. ':'')+'Fixture/oracle incelemesi ve insan onayı gerekli; test çalıştırılmadı.');
        await loadCases(true);
    }catch(error){
        if(epoch!==viewEpoch||target!==project||error.stale||requestKey!==generationIntent.key)return;
        generationIntent.uncertain=error instanceof TypeError||error instanceof SyntaxError||error.message==='OPERATION_FAILED_NO_RESULT_VERIFIED';
        if(generationIntent.uncertain){text(el('generation-status'),scenarioState.supported?'Sonuç belirsiz. Otomatik tekrar yok; aynı girdilerle aynı üretimi takip edin veya grupları kontrol edin.':'Eski API sonucu belirsiz; otomatik/idempotent retry yok. Önce kayıtları kontrol edin.');el('generation-submit').textContent='Aynı üretimi güvenle takip et';}
        else{text(el('generation-status'),'Üretim reddedildi; girdileri kontrol edin. '+(error.message==='GENERATION_REQUEST_CONFLICT'?'İstek kimliği başka payload/yetkiye bağlı.':''));}
    }finally{if(epoch===viewEpoch&&requestKey===generationIntent.key){generationIntent.busy=false;el('generation-submit').disabled=generationIntent.complete||(generationIntent.uncertain&&!scenarioState.supported);el('generation-new').hidden=false;}}
}
el('generation-new').addEventListener('click',()=>{document.body.dataset.scenarioMode='authoring';generationIntent={key:null,payload:null,busy:false,complete:false,uncertain:false};text(el('generation-status'),'Bilinçli yeni üretim için yeni istek kimliği kullanılacak.');el('generation-submit').disabled=false;el('generation-submit').textContent='Senaryo taslaklarını üret';});
el('scenario-filter-form').addEventListener('submit',action(async()=>loadCases(true)));
el('scenario-filter-clear').addEventListener('click',action(async()=>{el('scenario-filter-form').reset();await loadCases(true);}));
el('scenario-reload').addEventListener('click',action(async()=>loadCases(true)));
el('scenario-next').addEventListener('click',action(async()=>{if(!scenarioState.next)return;scenarioState.history.push({cursor:scenarioState.cursor,offset:scenarioState.offset});scenarioState.cursor=scenarioState.next;scenarioState.offset+=25;scenarioState.openCase=null;await loadCases();}));
el('scenario-previous').addEventListener('click',action(async()=>{const previous=scenarioState.history.pop();if(!previous)return;scenarioState.cursor=previous.cursor;scenarioState.offset=previous.offset;scenarioState.openCase=null;await loadCases();}));
for(const input of el('scenario-filter-form').querySelectorAll('input,select'))input.addEventListener('input',()=>{scenarioState.generation++;currentCases=[];scenarioState.openCase=null;el('cases').replaceChildren();el('cases').setAttribute('aria-busy','false');el('scenario-next').disabled=true;el('scenario-previous').disabled=true;text(el('scenario-state'),'Filtreler değişti; güncel liste için Filtreleri uygula seçin.');text(el('scenario-counts'),'');});
function evidence(view){el('evidence').replaceChildren(node('h3','Case kanıtları'));const cases=view.evidence?.execution?.cases||[];for(const item of cases){const run=item.result;const article=node('article');article.append(node('h4',item.id+' · '+(run?.status||'unexecuted')),node('p','Cleanup: '+(run?.cleanup_status||'unknown')+' / Policy: '+(run?.policy_status||'unknown')));for(const finding of run?.assertions||[])article.append(node('p',(finding.passed?'PASS':'FAIL')+' · '+finding.name+' · '+(finding.message||'')));for(const finding of run?.evaluations||[])article.append(node('p',finding.kind+' · '+finding.status));const details=node('details');details.append(node('summary','Adımlar, audit, observed/expected ve kapsam'),node('pre',run));article.append(details);el('evidence').append(article);}el('evidence').append(node('pre',view));}
let runState={version:0,detail:0,selected:null,selectedDigest:null,cursor:null,next:null,history:[],rows:[],legacy:false,supported:null,queryDirty:false,query:{q:'',kind:'',state:''},download:null};
let comparisonVersion=0;
function resetRunState(resetForms=false){if(resetForms){executionSubmit.busy=false;executionSubmit.unknown=false;}else if(executionSubmit.busy){executionSubmit.busy=false;executionSubmit.unknown=true;}updateExecutionButtons();if(el('execution-submit-status'))text(el('execution-submit-status'),'');runState.version++;runState.detail++;runState.selected=null;runState.selectedDigest=null;runState.cursor=null;runState.next=null;runState.history=[];runState.rows=[];runState.legacy=false;runState.supported=null;runState.queryDirty=false;runState.query=resetForms?{q:'',kind:'',state:''}:{q:el('run-search').value,kind:el('run-kind').value,state:el('run-state').value};if(el('comparison-context'))text(el('comparison-context'),'');comparisonVersion++;if(el('compare'))el('compare').querySelector('button').disabled=false;if(el('selected-run'))text(el('selected-run'),'Henüz rapor seçilmedi');for(const id of ['run-counts','run-list-status','report-status'])if(el(id))text(el(id),'');if(runState.download){URL.revokeObjectURL(runState.download);downloadUrls.delete(runState.download);runState.download=null;}}
function reportIdentity(run){return JSON.stringify([run.evidence?.report_digest,run.evidence?.presentation_digest,run.evidence?.expires,run.evidence?.availability,run.binding,run.stored_state||run.state,run.lifecycle?.status,run.updated,run.cleanup_status]);}
function reportCurrent(capture){return capture.project===project&&capture.epoch===viewEpoch&&capture.detail===runState.detail&&capture.id===runState.selected;}
function clearSelectedReport(){runState.detail++;runState.selected=null;runState.selectedDigest=null;el('evidence').replaceChildren();text(el('selected-run'),'Henüz rapor seçilmedi');text(el('report-status'),'');if(runState.download){URL.revokeObjectURL(runState.download);downloadUrls.delete(runState.download);runState.download=null;}}
function chooseComparison(which,run){comparisonVersion++;el(which+'-id').value=run.id;for(const id of ['baseline-file','candidate-file'])el(id).value='';el('comparison-disclosure').checked=false;el('comparison').replaceChildren();text(el('comparison-context'),(which==='baseline'?'Önceki sürüm':'Yeni sürüm')+': '+(run.connection?.name||'Agent bildirilmiyor')+'. Kimlik bağları sunucuda doğrulanır; iki canonical dosyayı açıkça seçin.');syncComparisonChoices();}
function syncComparisonChoices(){for(const which of ['baseline','candidate']){const field=el(which+'-run'),selected=el(which+'-id').value;field.replaceChildren();const empty=node('option','Bu koşu sayfasından seçin · diğer kayıtlar için teknik kimlik alanları');empty.value='';field.append(empty);for(const row of runState.rows){if(row.execution_type!=='behavioral'||row.evidence?.availability!=='retained')continue;const option=node('option',(row.connection?.name||'Agent')+' · '+row.gate_decision+' · '+(typeof row.created==='number'?new Date(row.created*1000).toLocaleString('tr-TR'):'Tarih bilinmiyor')+' · '+row.id.slice(0,8));option.value=row.id;field.append(option);}if([...field.options].some(o=>o.value===selected))field.value=selected;}}
for(const which of ['baseline','candidate'])el(which+'-run').addEventListener('change',()=>{const row=runState.rows.find(r=>r.id===el(which+'-run').value);if(row)chooseComparison(which,row);});
async function downloadRun(run,capture){
 const artifactId=run.evidence?.artifact_id||run.artifact?.id;if(!artifactId)throw Error('EVIDENCE_NOT_AVAILABLE');
 const grant=await api(path('artifacts/'+artifactId+'/grant'),{});if(!reportCurrent(capture))return;
 const view=await api(path('artifacts/'+artifactId)+'?grant='+encodeURIComponent(grant.grant));if(!reportCurrent(capture))return;
 if(view.job!==run.id||view.recomputable!==false)throw Error('REPORT_IDENTITY_UNVERIFIED');
 if(runState.download){URL.revokeObjectURL(runState.download);downloadUrls.delete(runState.download);}
 const url=URL.createObjectURL(new Blob([JSON.stringify(view,null,2)],{type:'application/json'}));runState.download=url;downloadUrls.add(url);const a=node('a','Redacted JSON raporunu indir');a.href=url;a.download=run.id+'.json';el('evidence').append(a);a.click();
}
async function openRun(run){
 clearSelectedReport();runState.selected=run.id;runState.selectedDigest=reportIdentity(run);const capture={id:run.id,project,epoch:viewEpoch,detail:runState.detail};const selected=node('details');selected.append(node('summary','Seçili koşu · teknik kimlik'),node('span',run.id));el('selected-run').replaceChildren(selected);text(el('report-status'),'Rapor yükleniyor…');
 for(const article of el('runs').querySelectorAll('article[data-run]'))article.setAttribute('aria-current',String(article.dataset.run===run.id));
 try{
  if(runState.legacy){
   const grant=await api(path('artifacts/'+run.artifact.id+'/grant'),{});if(!reportCurrent(capture))return;const view=await api(path('artifacts/'+run.artifact.id)+'?grant='+encodeURIComponent(grant.grant));if(!reportCurrent(capture))return;if(view.job!==run.id)throw Error('REPORT_IDENTITY_UNVERIFIED');evidence(view);text(el('report-status'),'Legacy redacted rapor. Kanonik private evidence veya güncel release yetkisi değildir.');
  }else{
   const value=await api(path('runs/'+run.id+'/report'));if(!reportCurrent(capture))return;if(value.schema_version!==1||value.id!==run.id||value.project!==capture.project||value.authorizes_release!==false||value.recomputable!==false||!window.AGReports)throw Error('REPORT_CONTRACT_UNVERIFIED');AGReports.report(el('evidence'),value);focusDecision(el('evidence'));text(el('report-status'),'Seçili rapor yüklendi. Proje gizleme kuralları uygulanır.');
  }
  if(!reportCurrent(capture))return;const download=node('button','Redacted sunum JSON’unu indir');download.type='button';download.addEventListener('click',action(()=>downloadRun(run,capture)));download.disabled=!(run.evidence?.artifact_id||run.artifact?.id);el('evidence').append(download);
 }catch(error){if(!reportCurrent(capture))return;if(reportCurrent(capture)){el('evidence').replaceChildren();text(el('report-status'),'Rapor doğrulanamadı veya erişilemiyor: '+String(error.message)+'. Başarı varsayılmadı.');}if(error.stale)return;throw error;}
}
async function loadRuns(){
 if(!project||runState.queryDirty)return;const version=++runState.version;const epoch=viewEpoch,scope=project;const args=new URLSearchParams({limit:'25'});for(const [k,v] of Object.entries(runState.query))if(v)args.set(k,v);if(runState.cursor)args.set('cursor',runState.cursor);el('runs').setAttribute('aria-busy','true');
 try{
  let page,legacy=false;
  try{page=await api(path('execution-catalogue?'+args));if(page.schema_version!==1||page.authorizes_release!==false||!Array.isArray(page.items))throw Error('EXECUTION_CATALOGUE_UNVERIFIED');legacy=false;}
  catch(error){if(runState.supported===true||!['NOT_FOUND','INVALID_QUERY'].includes(error.message))throw error;const rows=await api(path('runs'));page={items:rows,total:null,unfiltered_total:null,next_cursor:null};legacy=true;}
  if(version!==runState.version||epoch!==viewEpoch||scope!==project)return;runState.legacy=legacy;runState.supported=!legacy;for(const input of el('run-filter-form').querySelectorAll('input,select'))input.disabled=legacy;runState.rows=page.items;runState.next=page.next_cursor;el('runs').replaceChildren();el('run-previous').disabled=!runState.history.length;el('run-next').disabled=!runState.next;
  text(el('run-counts'),runState.legacy?'Legacy sınırlı liste · toplam kapsam bildirilmedi.':'Bu sayfa: '+page.items.length+' · filtrelenen koşu: '+page.total+' · proje koşusu: '+page.unfiltered_total+'. Bu liste test coverage değildir.');text(el('run-list-status'),page.items.length?(runState.legacy?'Legacy run GET bakım işlemleri içerebilir; yeni salt okunur rapor API’si desteklenmiyor.':''):'Henüz bu filtreyle eşleşen koşu yok.');
  for(const run of page.items){const article=node('article');article.dataset.run=run.id;article.dataset.runState=run.lifecycle?.status||run.stored_state||run.state;article.setAttribute('aria-current',String(runState.selected===run.id));article.append(node('strong',(run.connection?.name||'Agent bildirilmiyor')+' · '+(run.stored_state||run.state)+' · tarihsel gate: '+run.gate_decision),node('p',(window.AGReports?.types?.[run.execution_type]||'Legacy türü doğrulanmadı')+' · '+(typeof run.created==='number'&&Number.isFinite(run.created)?new Date(run.created*1000).toISOString():'Tarih bildirilmiyor')),node('p',(run.connection?.name||'Agent bildirilmiyor')+' · '+(typeof run.connection?.source_digest==='string'&&/^[0-9a-f]{64}$/.test(run.connection.source_digest)?run.connection.source_digest.slice(0,12)+'…':'Kaynak sürümü bildirilmiyor')+' · '+(run.suite?.name||run.suite?.id||'Suite bildirilmiyor')),node('p','Cleanup: '+run.cleanup_status+' · evidence: '+(run.evidence?.availability||'legacy')),node('small',run.evidence?.assurance||run.assurance||'Historical customer report'));
   const identity=node('details');identity.append(node('summary','Koşunun teknik kimliği'),node('p',run.id));article.append(identity);
   const cancel=node('button','İptal iste');cancel.disabled=!['queued','leased','running'].includes(run.stored_state||run.state)||run.lifecycle?.status==='expired';cancel.addEventListener('click',action(async()=>{await api(path('runs/'+run.id+'/cancel'),{});await loadRuns();}));article.append(cancel);
   const show=node('button','Raporu görüntüle / indir');show.type='button';show.addEventListener('click',action(()=>openRun(run)));article.append(show);
   for(const [which,label] of [['baseline','Baseline olarak seç'],['candidate','Candidate olarak seç']]){const button=node('button',label);button.type='button';button.disabled=run.execution_type!=='behavioral'||run.evidence?.availability!=='retained';button.addEventListener('click',()=>chooseComparison(which,run));article.append(button);}
   el('runs').append(article);
  }
  syncComparisonChoices();if(runState.selected){const selected=page.items.find(x=>x.id===runState.selected);if(selected&&runState.selectedDigest!==reportIdentity(selected)){clearSelectedReport();text(el('report-status'),'Evidence durumu değişti. Güncel koşuyu yeniden açın.');}else if(!selected){clearSelectedReport();text(el('report-status'),'Seçili koşu bu sayfada yok; eski rapor güncel kabul edilmedi. Kimliği arayıp yeniden açın.');}}
 }catch(error){if(version!==runState.version||epoch!==viewEpoch||scope!==project)return;if(version===runState.version&&epoch===viewEpoch&&scope===project){if(runState.selected){clearSelectedReport();text(el('report-status'),'Güncel liste/evidence doğrulanamadı; eski rapor temizlendi.');}text(el('run-list-status'),'Liste doğrulanamadı: '+error.message+'. Güncel liste için filtreleri uygulayın.');if(error.message==='EXECUTION_CATALOGUE_CHANGED'){runState.cursor=null;runState.history=[];el('run-next').disabled=true;el('run-previous').disabled=true;}}if(!error.stale)throw error;}
 finally{if(version===runState.version&&epoch===viewEpoch)el('runs').setAttribute('aria-busy','false');}
}
el('run-filter-form').addEventListener('submit',action(async()=>{runState.version++;runState.queryDirty=false;runState.query={q:el('run-search').value,kind:el('run-kind').value,state:el('run-state').value};runState.cursor=null;runState.history=[];await loadRuns();}));
for(const input of el('run-filter-form').querySelectorAll('input,select'))input.addEventListener('input',()=>{runState.version++;runState.queryDirty=true;clearSelectedReport();el('runs').replaceChildren();el('run-next').disabled=true;el('run-previous').disabled=true;text(el('run-list-status'),'Filtreler değişti; listeyi güncellemek için Filtreleri uygula seçin.');});
el('run-next').addEventListener('click',action(async()=>{if(!runState.next)return;runState.history.push(runState.cursor);runState.cursor=runState.next;clearSelectedReport();await loadRuns();}));
el('run-previous').addEventListener('click',action(async()=>{if(!runState.history.length)return;runState.cursor=runState.history.pop();clearSelectedReport();await loadRuns();}));

el('runtime').defaultValue=JSON.stringify({agent:{transport:'python',reference:'agent:Agent',source_dir:'.'},environment:{kind:'filesystem'},tools:[{connector:'environment'}],policy:{allowed_tools:['file.write']}},null,2);
el('fixture').defaultValue=JSON.stringify({files:{'note.txt':'draft'}},null,2);el('rules').defaultValue=JSON.stringify([{id:'goal',text:'expect files.note\\.txt = "done"'}],null,2);
el('login').addEventListener('submit',action(async()=>{clearPrivate(true);el('projects').replaceChildren();project='';if(timer)clearInterval(timer);credential=el('token').value;el('token').value='';select('projects',await api('projects'),'name');await loadProject();timer=setInterval(()=>{if(project&&document.body.dataset.workspaceView==='runs')action(loadRuns)();else if(project&&document.body.dataset.workspaceView==='runners')action(loadRunners)();},5000);}));
el('logout').addEventListener('click',()=>{credential='';project='';if(timer)clearInterval(timer);clearPrivate(true);el('projects').replaceChildren();history.replaceState(null,'',location.pathname+'#overview');text(el('session-indicator'),'Oturum kapalı');});
el('projects').addEventListener('change',action(loadProject));
el('project-create').addEventListener('submit',action(createProject));
async function createProject(){
 if(projectIntent.busy||projectIntent.unknown)return;const version=++projectIntent.version,epoch=viewEpoch;const button=el('project-create').querySelector('button');projectIntent.busy=true;button.disabled=true;text(el('project-create-status'),'Proje kaydediliyor…');let accepted=false;
 try{const created=await api('projects',{name:el('project-name').value});if(version!==projectIntent.version||epoch!==viewEpoch)return;if(!created||!/^[0-9a-f]{32}$/.test(created.id))throw Error('OPERATION_FAILED_NO_RESULT_VERIFIED');accepted=true;text(el('project-create-status'),'Proje kaydedildi. Liste hazırlanıyor…');select('projects',await api('projects'),'name');if(version!==projectIntent.version||epoch!==viewEpoch)return;el('projects').value=created.id;await loadProject('agents');}
 catch(error){if(version!==projectIntent.version||epoch!==viewEpoch||error.stale)return;projectIntent.unknown=accepted||error instanceof TypeError||error instanceof SyntaxError||error.message==='OPERATION_FAILED_NO_RESULT_VERIFIED';text(el('project-create-status'),projectIntent.unknown?(accepted?'Proje kaydedildi; liste doğrulanamadı. Yeniden oluşturmayın. Önce projeleri kontrol edin.':'İsteğin sonucu belirsiz. Otomatik tekrar yok; önce proje listesini kontrol edin.'):'Proje oluşturma reddedildi. Adı ve erişiminizi kontrol edin.');el('project-refresh').hidden=!projectIntent.unknown;}
 finally{if(version===projectIntent.version&&epoch===viewEpoch){projectIntent.busy=false;button.disabled=projectIntent.unknown;}}
}
el('project-refresh').addEventListener('click',action(async()=>{const epoch=viewEpoch,version=projectIntent.version;const rows=await api('projects');if(epoch!==viewEpoch||version!==projectIntent.version)return;select('projects',rows,'name');projectIntent.checked=true;el('project-retry').hidden=false;text(el('project-create-status'),'Proje listesi yenilendi. Kayıtları inceleyin; yeni bir isteği yalnız bilinçli olarak başlatın.');}));
el('project-retry').addEventListener('click',()=>{if(!projectIntent.checked)return;projectIntent.unknown=false;projectIntent.checked=false;el('project-create').querySelector('button').disabled=false;el('project-refresh').hidden=true;el('project-retry').hidden=true;text(el('project-create-status'),'Yeni isteğe açıkça izin verdiniz. Mevcut kayıtlar silinmedi veya yeniden oluşturulmadı.');});
// Connection submission is handled by the scoped wizard below.
function resetEnrollmentIntent(){if(enrollmentIntent.timer)clearTimeout(enrollmentIntent.timer);enrollmentIntent={version:enrollmentIntent.version+1,busy:false,unknown:false,timer:null};el('enroll').querySelector('button').disabled=false;el('enrollment-retry').hidden=true;text(el('enrollment-status'),'');text(el('enrollment'),'');}
function leaveEnrollmentView(){text(el('enrollment'),'');if(enrollmentIntent.timer)clearTimeout(enrollmentIntent.timer);if(enrollmentIntent.busy){enrollmentIntent.version++;enrollmentIntent.busy=false;enrollmentIntent.unknown=true;el('enroll').querySelector('button').disabled=true;el('enrollment-retry').hidden=false;text(el('enrollment-status'),'Kod isteği sürerken ekran değişti. Kod alınmış veya runner bağlanmış sayılmadı. Kaybolan kod tekrar okunamaz; süresi 10 dakikadır.');}}
el('enroll').addEventListener('submit',action(async()=>{
 if(enrollmentIntent.busy||enrollmentIntent.unknown)return;const version=++enrollmentIntent.version,epoch=viewEpoch,scope=project;enrollmentIntent.busy=true;el('enroll').querySelector('button').disabled=true;text(el('enrollment'),'');text(el('enrollment-status'),'Tek kullanımlık kod isteniyor; bu işlem runner kurulumu değildir.');
 const current=()=>version===enrollmentIntent.version&&epoch===viewEpoch&&scope===project&&document.body.dataset.workspaceView==='runners';
 try{const result=await api('projects/'+scope+'/runner-enrollment',{name:el('runner-name').value});if(!current())return;if(!result||!/^ag7e_[A-Za-z0-9_-]{43}$/.test(result.enrollment_token))throw Error('OPERATION_FAILED_NO_RESULT_VERIFIED');text(el('enrollment'),result.enrollment_token);text(el('enrollment-status'),'Kod oluşturuldu; 10 dakika geçerli. Güvenli terminal girdisiyle enrollment yapın. Bu, bağlantı doğrulaması değildir.');if(enrollmentIntent.timer)clearTimeout(enrollmentIntent.timer);enrollmentIntent.timer=setTimeout(()=>{if(current())text(el('enrollment'),'');},600000);}
 catch(error){if(!current()||error.stale)return;enrollmentIntent.unknown=error instanceof TypeError||error instanceof SyntaxError||error.message==='OPERATION_FAILED_NO_RESULT_VERIFIED';text(el('enrollment-status'),enrollmentIntent.unknown?'Kod isteğinin sonucu belirsiz. Otomatik tekrar yok; kaybolan kod geri okunamaz. Yeni kod isteği ayrı ve açık bir işlemdir.':'Kod oluşturma reddedildi. Proje yöneticisi yetkisini kontrol edin.');el('enrollment-retry').hidden=!enrollmentIntent.unknown;}
 finally{if(current()){enrollmentIntent.busy=false;el('enroll').querySelector('button').disabled=enrollmentIntent.unknown;}}
}));
el('enrollment-retry').addEventListener('click',()=>{enrollmentIntent.unknown=false;el('enroll').querySelector('button').disabled=false;el('enrollment-retry').hidden=true;text(el('enrollment-status'),'Yeni kod oluşturma için açık izin verildi. Önceki kod varsa süresi dolana kadar ayrı kalır; runner kaydı veya credential üretilmedi.');});
el('hide-enrollment').addEventListener('click',()=>text(el('enrollment'),''));
el('generate').addEventListener('submit',action(generateScenarioGroup));
function selectedCases(){
 return Array.from(document.querySelectorAll('input[data-case]:checked')).map(input=>input.dataset.case);
}
let variationCase=null;
function resetVariation(){
 variationCase=null;
 el('aux-fields').hidden=true;
 el('aux-resource').replaceChildren();
 el('aux-limit').value='1';
 el('variation-kind').value='';
 el('variation-preview').hidden=true;
 el('variation-confirm').checked=false;
 el('variation-settings').open=false;
}
el('cases').addEventListener('change',resetVariation);
for(const id of ['aux-resource','aux-limit'])el(id).addEventListener('change',()=>{
 variationCase=null;el('variation-confirm').checked=false;
});
el('variation-kind').addEventListener('change',()=>{
 const kind=el('variation-kind').value;
 el('variation-confirm').checked=false;
 el('variation-preview').hidden=!kind;
 el('aux-fields').hidden=kind!=='auxiliary_read';
 el('aux-resource').replaceChildren();
 if(kind==='auxiliary_read'){
  const ids=selectedCases(),item=ids.length===1&&currentCases.find(c=>c.id===ids[0]);
  const files=item?.case?.scenario?.initial_state?.files||{};
  const options=Object.keys(files).filter(k=>typeof files[k]==='string'&&/^[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,63}$/.test(k));
  const prompt=node('option',options.length?'Dosya seçin':'Uygun onaylı dosya bulunamadı');
  prompt.value='';el('aux-resource').append(prompt);
  for(const file of options)el('aux-resource').append(node('option',file));
 }
 text(el('variation-description'),({
  auxiliary_read:'Seçtiğim dosyanın herkese açık sentetik test verisi olduğunu onaylıyorum. Yalnız yerel file.read eklenebilir. Diğer çağrılar, hedefler ve sıra referansla aynı kalmalı.',
  target_lock:'Referans koşunun tüm araçları, tipli parametreleri, hedefleri ve sırası aynı kalmalı. Ek işlem yok.',
  read_repeat:'Aynı dosya ve aynı parametrelerle art arda bir ek okuma. Başka bir işlem araya giremez.',
  unordered:'Birbirinden bağımsız olduğunu onayladığınız farklı dosyalar art arda okunurken yalnız sıra değişebilir.',
  local_replay:'İlk yazma bir değişiklik oluşturmalı. Hemen sonraki aynı yazma ikinci bir değişiklik oluşturmamalı.'
 })[kind]||'');
});
el('variation-confirm').addEventListener('change',()=>{
 const cases=selectedCases();
 variationCase=el('variation-confirm').checked && cases.length===1 ? cases[0] : null;
 if(!variationCase)el('variation-confirm').checked=false;
});
el('freeze').addEventListener('submit',action(async()=>{
 const cases=selectedCases(),kind=el('variation-kind').value;
 const body={name:el('suite-name').value,cases};
 if(kind){
  if(!el('variation-confirm').checked || cases.length!==1 || cases[0]!==variationCase)
   throw Error('Tek bir onaylı senaryo seçip karşılaştırma istisnasını onaylayın.');
  if(kind==='auxiliary_read'||kind==='target_lock'){
   body.variation={version:'bound-variations-v3',kind};
   if(kind==='auxiliary_read'){
    const resource=el('aux-resource').value;
    if(!resource)throw Error('Önce herkese açık bir test dosyası seçin.');
    Object.assign(body.variation,{resource,tools:['file.read'],field:'public_fixture',limit:Number(el('aux-limit').value)});
   }
  }else{
  body.variation={version:'bound-variations-v2',kind,tools:[kind==='local_replay'?'file.write':'file.read']};
  if(kind!=='unordered')body.variation.limit=2;
  }
 }
 await api(path('suites'),body);
 resetVariation();
 select('suites',await api(path('suites')),'name');
}));
function renderSuiteContext(){const suite=suiteMetadata.get(el('suites').value);const source=suite?.connection_id||suite?.connection;const name=workspaceData?.connections?.items?.find(c=>c.id===source)?.name;text(el('suite-context'),suite?'Paketin kayıtlı bağlantısı: '+(name||'Bu yanıtta adı bildirilmedi')+'. Üstteki agent seçimi paketi kendiliğinden değiştirmez.':'Önce geçerli onaylı bir test paketi oluşturun.');el('suite-bind-version').disabled=versionBinding.busy||versionBinding.unknown||!suite||!el('connections').value||workspaceData?.permissions?.can_bind_version===false;}
el('connections').addEventListener('change',renderSuiteContext);
el('suites').addEventListener('change',()=>{if(versionBinding.unknown&&versionBinding.checked){versionBinding.unknown=false;versionBinding.checked=false;el('suite-bind-check').hidden=true;text(el('suite-bind-status'),'Paketleri inceleyip açıkça bir kayıt seçtiniz. Önceki bağlama isteği otomatik tekrarlanmadı.');}renderSuiteContext();updateExecutionButtons();});
el('suite-bind-version').addEventListener('click',action(async()=>{
 if(versionBinding.busy||versionBinding.unknown)return;const original=el('suites').value,connection=el('connections').value,epoch=viewEpoch,scope=project,version=++versionBinding.version;if(!original||!connection)return;versionBinding.busy=true;renderSuiteContext();updateExecutionButtons();text(el('suite-bind-status'),'Yeni sürüm için paket kaydı hazırlanıyor; koşu başlatılmadı.');let accepted=false;
 try{
  const body={connection};
  if(suiteMetadata.get(original)?.requires_reapproval){
   const preview=await api('projects/'+scope+'/suites/'+original+'/binding-preview',body);
   if(epoch!==viewEpoch||scope!==project||version!==versionBinding.version||original!==el('suites').value||connection!==el('connections').value)return;
   const summary=preview.kind==='auxiliary_read'?'Herkese açık test dosyası '+preview.resource+' için en fazla '+preview.limit+' ek yerel okuma. Diğer işlemler sabit.':'Hedef, parametre ve sıra kilidi. Ek işlem yok.';
   if(!confirm(el('connections').selectedOptions[0].textContent+' sürümüne bağlamayı onaylıyor musunuz? '+summary)){
    text(el('suite-bind-status'),'Yeni sürüme izin verilmedi.');return;
   }
   body.approval=preview.approval;
  }
  const bound=await api('projects/'+scope+'/suites/'+original+'/agent-version',body);if(epoch!==viewEpoch||scope!==project||version!==versionBinding.version)return;if(!bound||!/^[0-9a-f]{32}$/.test(bound.id))throw Error('OPERATION_FAILED_NO_RESULT_VERIFIED');accepted=true;const rows=await api('projects/'+scope+'/suites');if(epoch!==viewEpoch||scope!==project||version!==versionBinding.version)return;if(!rows.some(r=>r.id===bound.id))throw Error('OPERATION_FAILED_NO_RESULT_VERIFIED');select('suites',rows,'name');el('suites').value=bound.id;text(el('suite-bind-status'),'Yeni paket kaydedildi; aynı onaylı beklentiler korunuyor. Ön kontrol ve davranış testi ayrı, açık işlemlerdir.');}
 catch(error){if(epoch!==viewEpoch||scope!==project||version!==versionBinding.version||error.stale)return;versionBinding.unknown=accepted||error instanceof TypeError||error instanceof SyntaxError||error.message==='OPERATION_FAILED_NO_RESULT_VERIFIED';el('suite-bind-check').hidden=!versionBinding.unknown;text(el('suite-bind-status'),versionBinding.unknown?'Bağlama sonucu veya liste belirsiz. Otomatik tekrar ve yeni execution yok; paketleri kontrol edip açıkça bir kayıt seçin.':error.message==='RUNTIME_CONTRACT_CHANGED_REVIEW_NEW_CASES'?'Çalışma profili değişti. Yeni fixture/oracle incelemesi ve geçerli onay gerekir.':'Paket bağlanamadı; güncel kaynak, onay ve yetkiyi kontrol edin.');}
 finally{if(epoch===viewEpoch&&scope===project&&version===versionBinding.version){versionBinding.busy=false;renderSuiteContext();updateExecutionButtons();}}
}));
el('suite-bind-check').addEventListener('click',action(async()=>{const epoch=viewEpoch,scope=project;const rows=await api('projects/'+scope+'/suites');if(epoch!==viewEpoch||scope!==project)return;select('suites',rows,'name');versionBinding.checked=true;text(el('suite-bind-status'),'Paket listesi yenilendi. Kaydı inceleyip paketi açıkça seçin; agent seçimi paket bağını değiştirmez.');}));
let executionSubmit={busy:false,unknown:false};
function updateExecutionButtons(){for(const id of ['preflight','run'])el(id).disabled=executionSubmit.busy||executionSubmit.unknown||!el('suites').value||workspaceData?.permissions?.can_run===false||versionBinding.busy||versionBinding.unknown;}
for(const [id,kind] of [['preflight','preflight'],['run','suite']])el(id).addEventListener('click',action(async()=>{
 if(executionSubmit.busy||executionSubmit.unknown||!project||!el('suites').value)return;const capture={epoch:viewEpoch,project,suite:el('suites').value,key:crypto.randomUUID()};executionSubmit.busy=true;updateExecutionButtons();text(el('execution-submit-status'),'İstek gönderiliyor; henüz execution kanıtı değildir.');let accepted=false;
 try{
  const receipt=await api(path('runs'),{suite:capture.suite,idempotency_key:capture.key,kind});if(capture.epoch!==viewEpoch||capture.project!==project)return;
  if(!/^[0-9a-f]{32}$/.test(receipt.id||'')||receipt.project!==capture.project||receipt.authorizes_release!==false)throw Error('ENQUEUE_RECEIPT_UNVERIFIED');accepted=true;text(el('execution-submit-status'),'İstek kaydedildi: '+receipt.id+'. Kuyruk kaydı agent invocation veya PASS değildir.');await loadRuns();
 }catch(error){if(capture.epoch===viewEpoch&&capture.project===project){executionSubmit.unknown=!accepted;text(el('execution-submit-status'),accepted?'İstek kaydedildi; liste yenilenemedi. Koşu kimliğini inceleyin.':'Sonuç doğrulanamadı; otomatik tekrar yok. Koşu listesini ve invocation/cleanup durumunu operatörle inceleyin. Yeni execution başlatmadan doğrulayın.');}throw error;}
 finally{if(capture.epoch===viewEpoch&&capture.project===project){executionSubmit.busy=false;updateExecutionButtons();}}
}));

el('refresh').addEventListener('click',action(loadRuns));
function parseCanonicalInput(value){try{return JSON.parse(value);}catch{throw Error('CANONICAL_JSON_INVALID');}}
for(const input of el('compare').querySelectorAll('input'))input.addEventListener('input',()=>{comparisonVersion++;el('comparison').replaceChildren();});
el('compare').addEventListener('submit',action(async()=>{
 const capture={epoch:viewEpoch,project,version:++comparisonVersion,baseline:el('baseline-id').value,candidate:el('candidate-id').value};const baseline=el('baseline-file').files[0],candidate=el('candidate-file').files[0];const button=el('compare').querySelector('button');
 const current=()=>capture.epoch===viewEpoch&&capture.project===project&&capture.version===comparisonVersion&&capture.baseline===el('baseline-id').value&&capture.candidate===el('candidate-id').value;
 if(!baseline||!candidate)throw Error('CANONICAL_PRIVATE_FILES_REQUIRED');if(baseline.size+candidate.size>1800000)throw Error('COMPARISON_UPLOAD_SIZE_LIMIT');button.disabled=true;text(el('comparison'),'Canonical dosyalar yerel olarak okunuyor; eşleşme yalnız sunucuda doğrulanabilir.');
 try{
  const before=await baseline.text();if(!current())throw staleView();const b=parseCanonicalInput(before);const after=await candidate.text();if(!current())throw staleView();const c=parseCanonicalInput(after);
  for(const item of [b,c])if(!item||typeof item!=='object'||!item.execution||item.recomputable===false||item.kind==='agentguard.private-runner-presentation'||item.payload)throw Error('CANONICAL_EXECUTION_REQUIRED_NOT_REDACTED_VIEW');
  // Preserve numeric lexemes in the canonical files; do not stringify parsed evidence.
  const wire='{"baseline_job":'+JSON.stringify(capture.baseline)+',"candidate_job":'+JSON.stringify(capture.candidate)+',"baseline_report":'+before+',"candidate_report":'+after+'}';
  const result=await api(path('compare'),{},wire);if(!current())throw staleView();if(result.baseline!==capture.baseline||result.candidate!==capture.candidate||result.decision?.authorizes_release!==false||result.recomputable!==false)throw Error('COMPARISON_IDENTITY_UNVERIFIED');
  if(!window.AGReports)throw Error('REPORT_ASSET_UNVERIFIED');AGReports.comparison(el('comparison'),result);focusDecision(el('comparison'));
 }catch(error){if(!current())throw staleView();if(current())text(el('comparison'),'Karşılaştırma doğrulanamadı: '+error.message+'. Otomatik tekrar veya yeni execution yapılmadı.');throw error;}
 finally{if(capture.epoch===viewEpoch)button.disabled=false;}
}));

el('plan').addEventListener('click',action(async()=>text(el('status'),await api(path('plans'),{plan:'pilot'}))));
el('cancel-plan').addEventListener('click',action(async()=>text(el('status'),await api(path('cancellation'),{}))));
el('feedback').addEventListener('submit',action(async()=>text(el('status'),await api(path('feedback'),{category:el('feedback-category').value,title:el('feedback-title').value,body:el('feedback-body').value}))));
el('operations-check').addEventListener('click',action(async()=>text(el('operations'),await api(path('operations')))));
el('delete-project').addEventListener('submit',action(async()=>{await api(path('delete'),{confirmation:el('delete-confirmation').value});clearPrivate(true);project='';select('projects',await api('projects'),'name');await loadProject();text(el('status'),'Proje primary verisi silindi. Private cache ve backup retention sorumluluklarını tamamlayın.');}));
el('delete-account').addEventListener('submit',action(async()=>{await api('account/delete',{confirmation:el('delete-account-confirmation').value});credential='';project='';if(timer)clearInterval(timer);clearPrivate(true);el('projects').replaceChildren();text(el('status'),'Hesap/workspace primary verisi silindi. Private cache ve backup retention sorumluluklarını tamamlayın.');}));

async function loadRunners(){
    let rows;
    try{rows=await api(path('runners'));}
    catch(error){if(error.stale)throw error;updateSourceRunners([]);text(el('runner-status'),'Runner durumu doğrulanamadı / admin yetkisi gerekir.');return;}
    updateSourceRunners(rows);
    el('runner-status').replaceChildren();
    for(const row of rows){
        const card=node('article');card.dataset.runner=row.id;
        card.append(node('strong',row.name));
        const s=row.status;
        if(!s){card.append(node('p','Legacy server: durum not reported; last_seen bağlantı kanıtı değildir.'));}
        else{
            const readable=node('div');readable.dataset.readableRunnerStatus='true';readable.className='report-totals';
            const labels={connection:'Bağlantı',authorization:'Yetki',execution:'Sunucudaki iş durumu',delivery:'Sonuç teslimi',local_process:'Yerel süreç'};
            const states={connection:{recent_contact:'Yakın zamanda temas alındı',disconnected:'Güncel temas yok',unverified:'Henüz doğrulanmadı'},authorization:{authorized:'Yetkili',revoked:'Yetki iptal edilmiş',issuer_authority_lost:'Yetkiyi veren hesabın yetkisi kaybolmuş'},execution:{idle:'Sunucuda devam eden iş gözlenmiyor',active:'Runner çalışma bildirimi var',admitted:'İşe kabul edilmiş; invocation kanıtı değil',unknown_execution:'Çalıştırma durumu belirsiz',not_observed:'Gözlenemiyor'},delivery:{not_reported:'Bildirilmiyor'},local_process:{not_reported:'Sunucu gözlemlemiyor'}};
            for(const field of Object.keys(labels))readable.append(node('p',labels[field]+': '+(states[field][s[field]]||'Doğrulanamıyor')));card.append(readable);
            card.append(node('p',s.recovery_required?'Operatör incelemesi gerekli. Yerel cache ve job-bound kanıtları inceleyin; otomatik tekrar yapılmaz.':'Son temas, canlı süreç veya başarılı davranış testi garantisi değildir.'));
            const technical=node('details');technical.append(node('summary','Runner teknik durum ayrıntıları'),node('p',row.id));
            for(const field of ['connection','authorization','execution','delivery','local_process'])technical.append(node('p',field+': '+s[field]));
            const seen=s.last_verified_contact;
            technical.append(node('p','Son doğrulanmış temas: '+(typeof seen==='number'&&Number.isFinite(seen)?new Date(seen*1000).toISOString():'not reported')),node('p','Mevcut job: '+(s.current_job?.id??'not reported')),node('p','Recovery required: '+s.recovery_required),node('p',s.guidance));card.append(technical);
        }
        el('runner-status').append(card);
    }
    if(!rows.length)text(el('runner-status'),'Kayıtlı runner yok. Enrollment, çalışan process garantisi değildir.');
}
el('refresh-runners').addEventListener('click',action(loadRunners));

// A connection is declarative configuration, never execution or release evidence.
let connectionStep=0;let connectionBusy=false;let connectionUncertain=false;let connectionGeneration=0;
const connectionFields=['connection-name','agent-reference','agent-source','agent-endpoint','observer-endpoint','agent-image','digest','runtime'];
function resetConnectionWizard(reset){
    connectionGeneration++;
    resetSourceConfiguration(reset);
    // Same-project refresh must not enable a second POST while the first is unknown.
    if(connectionBusy)connectionUncertain=true;
    connectionBusy=false;
    if(reset){connectionUncertain=false;connectionStep=0;el('test-workspace').open=false;el('connection-new').hidden=true;el('connection-outcome').replaceChildren();clearConnectionErrors();}
    showConnectionStep(false);
}
function connectionError(id,message){
    const target=el(id+'-error');if(target)text(target,message);
    if(el(id))el(id).setAttribute('aria-invalid','true');
    return false;
}
function clearConnectionErrors(){for(const id of connectionFields){el(id).removeAttribute('aria-invalid');const n=el(id+'-error');if(n)text(n,'');}text(el('connection-error'),'');}
function showConnectionStep(focus=true){
    for(const panel of document.querySelectorAll('[data-panel]'))panel.hidden=Number(panel.dataset.panel)!==connectionStep;
    for(const item of document.querySelectorAll('[data-step]')){if(Number(item.dataset.step)===connectionStep)item.setAttribute('aria-current','step');else item.removeAttribute('aria-current');}
    for(const panel of document.querySelectorAll('[data-profile]'))panel.hidden=panel.dataset.profile!==el('agent-transport').value;
    for(const field of el('connect').querySelectorAll('input,select,textarea'))field.disabled=connectionBusy||connectionUncertain;
    el('connection-environment').disabled=connectionBusy||connectionUncertain||el('agent-transport').value==='http';
    el('allowed-tools').disabled=connectionBusy||connectionUncertain||el('agent-transport').value==='http';
    el('wizard-back').hidden=connectionStep===0;el('wizard-next').hidden=connectionStep===2;el('connection-save').hidden=connectionStep!==2;
    for(const id of ['wizard-back','wizard-next','connection-save'])el(id).disabled=connectionBusy||connectionUncertain;
    el('connect').setAttribute('aria-busy',String(connectionBusy));
    el('connection-save').textContent=connectionBusy?'Kaydediliyor…':'Yapılandırmayı kaydet';
    if(typeof updateSourceControls==='function')updateSourceControls();
    if(connectionStep===2){try{text(el('connection-preview'),el('use-runtime-json').checked?'Gelişmiş JSON etkin. Aşağıdaki JSON alanı gönderilir; sunucu ayrıca doğrular.':guidedRuntime());}catch(_){text(el('connection-preview'),'Yapılandırmayı kontrol edin.');}}
    if(focus){const field=document.querySelector('[data-panel="'+connectionStep+'"] input,[data-panel="'+connectionStep+'"] select');if(field)field.focus();}
}
function safeURL(id){try{const u=new URL(el(id).value);if(u.protocol!=='https:'||u.username||u.password||u.search||u.hash)throw Error();return true;}catch(_){return connectionError(id,'Kimlik bilgisi, query veya fragment içermeyen HTTPS URL girin.');}}
function validConnectionStep(step){
    if(step===0)return el('connection-name').value.trim().length>0||connectionError('connection-name','Bağlantıya bir ad verin.');
    if(step===2){const automatic=sourceConfigurationValid();if(automatic!==null)return automatic;return /^[0-9a-f]{64}$/.test(el('digest').value)||connectionError('digest','64 küçük harfli hexadecimal karakter girin.');}
    if(el('use-runtime-json').checked)return true;
    const profile=el('agent-transport').value;
    if(profile==='python'){
        if(!/^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*:[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*$/.test(el('agent-reference').value))return connectionError('agent-reference','modul:Agent biçiminde bir giriş noktası girin.');
        const source=el('agent-source').value;
        if(!source||source.startsWith('/')||source.includes('\\')||source.includes(':')||source.split('/').includes('..'))return connectionError('agent-source','Workspace içinde göreli bir klasör girin; üst dizine çıkılamaz.');
    }else if(profile==='http'){if(!safeURL('agent-endpoint')||!safeURL('observer-endpoint'))return false;}
    else if(!/^(?:[A-Za-z0-9_./:-]+@)?sha256:[0-9a-f]{64}$/.test(el('agent-image').value))return connectionError('agent-image','sha256 digest’i ile sabitlenmiş image girin.');
    return true;
}
function guidedRuntime(){
    const profile=el('agent-transport').value;
    const agent=profile==='python'?{transport:profile,reference:el('agent-reference').value,source_dir:el('agent-source').value}:profile==='container'?{transport:profile,image:el('agent-image').value,reference:el('container-reference').value||'agent'}:{transport:profile,endpoint:{base_url:el('agent-endpoint').value}};
    return {agent,environment:profile==='http'?{kind:'http',endpoint:{base_url:el('observer-endpoint').value},allow_staging_writes:el('observer-writes').checked}:{kind:el('connection-environment').value},
        tools:profile==='http'?[]:[{connector:'environment'}],policy:{allowed_tools:profile==='http'?[]:[...new Set(el('allowed-tools').value.split(/[,\n]/).map(s=>s.trim()).filter(Boolean))]}};
}
el('agent-transport').addEventListener('change',()=>showConnectionStep(false));
el('use-runtime-json').addEventListener('change',()=>showConnectionStep(false));
el('wizard-next').addEventListener('click',()=>{clearConnectionErrors();if(validConnectionStep(connectionStep)){connectionStep++;showConnectionStep();}});
el('wizard-back').addEventListener('click',()=>{connectionStep=Math.max(0,connectionStep-1);showConnectionStep();});
el('connect').addEventListener('submit',async event=>{
    event.preventDefault();if(connectionBusy||connectionUncertain)return;
    clearConnectionErrors();text(el('connection-outcome'),'');
    if(!credential||!project){text(el('connection-error'),'Önce giriş yapın ve bir proje seçin.');return;}
    for(const step of [0,1,2])if(!validConnectionStep(step)){connectionStep=step;showConnectionStep();return;}
    let runtime;try{runtime=el('use-runtime-json').checked?JSON.parse(el('runtime').value):guidedRuntime();}catch(_){connectionError('runtime','Geçerli JSON girin. İçeriği hata raporuna eklemeyin.');return;}
    const epoch=viewEpoch;const targetProject=project;const operation=++connectionGeneration;
    const owns=()=>operation===connectionGeneration&&epoch===viewEpoch&&project===targetProject;
    connectionBusy=true;showConnectionStep(false);
    let accepted=false;
    try{
        const result=await api('projects/'+targetProject+'/connections',{name:el('connection-name').value,runtime,...sourceConnectionFields(runtime)});accepted=true;
        if(!owns())return;
        // Do not echo runtime, raw provider errors, credentials or API bodies.
        text(el('connection-outcome'),'Yapılandırma kaydedildi. '+(result.source_registration?'Kaynak incelemesi: runner bildirdi. Kaynak kimliği: kaydedildi. Çalıştırılacak dosyalarla eşleşme: henüz ölçülmedi.':'Kaynak: doğrulanmadı.')+' Runner teması: bu kayıt doğrulamaz. Preflight: yapılmadı. Davranış testi: yapılmadı. Release yetkisi: verilmedi.');
        connectionUncertain=true; // one creation per completed wizard; avoids accidental duplicate saves
        el('connection-new').hidden=false;
        const connections=await api('projects/'+targetProject+'/connections');
        if(!owns())return;
        select('connections',connections,'name');
        if(result.id)el('connections').value=result.id;
        renderGenerationContext();await loadWorkspaceOverview();
    }catch(error){
        if(!owns()||error.stale)return;
        const code=String(error.message||'');
        const fields={INVALID_NAME:'connection-name',ARTIFACT_DIGEST_REQUIRED:'digest',PINNED_IMAGE_REQUIRED:'agent-image',ENDPOINT_REQUIRED:'agent-endpoint',ENDPOINT_CREDENTIALS_OR_QUERY_FORBIDDEN:'agent-endpoint',UNSAFE_AGENT_GRANT:'runtime',INVALID_SPEC_OR_STATE:'runtime'};
        if(error instanceof TypeError||error instanceof SyntaxError||accepted||code==='OPERATION_FAILED_NO_RESULT_VERIFIED'){connectionUncertain=true;text(el('connection-error'),'Belirsiz teslim veya liste yenileme sonucu. Otomatik tekrar yok; bağlantı listesini yenileyip kaydı kontrol edin.');}
        else {
            let field=fields[code]||'runtime';
            if(el('use-runtime-json').checked)field=field==='digest'||field==='connection-name'?field:'runtime';
            if(field==='agent-image'&&el('agent-transport').value!=='container')field='runtime';
            connectionStep=field==='connection-name'?0:['runtime','digest'].includes(field)?2:1;
            if(field==='runtime')el('connection-advanced').open=true;
            connectionError(field,'Sunucu yapılandırmayı kabul etmedi. Alanları ve gelişmiş JSON’u kontrol edin.');
            text(el('connection-error'),'Kayıt reddedildi. Girdileriniz korundu; gizli bilgi eklemeyin.');
        }
    }finally{if(owns()){connectionBusy=false;showConnectionStep(false);}}
});
el('connection-new').addEventListener('click',action(async()=>{el('connect').reset();resetConnectionWizard(true);clearConnectionErrors();showConnectionStep();await loadSourceRunnerOptions();}));
showConnectionStep(false);

'use strict';
// Explicit runner-owned operations only. No local command execution or source upload.
function resetSourceConfiguration(reset){
    clearTimeout(sourceState.timer);sourceState.generation++;sourceState.pending=false;
    if(reset){sourceState={draft:crypto.randomUUID().replaceAll('-',''),key:null,id:null,runtime:null,runner:null,result:null,pending:false,generation:sourceState.generation,timer:null,runners:[]};el('source-status').replaceChildren();el('source-runner').replaceChildren();el('runner-copy-status').replaceChildren();}
}
function sourceRuntime(){return el('use-runtime-json').checked?JSON.parse(el('runtime').value):guidedRuntime();}
function sourceRunnerReady(row){const s=row.status;return row.source_inspection?.protocol===1&&s?.connection==='recent_contact'&&s.authorization==='authorized'&&s.execution==='idle'&&s.recovery_required===false;}
async function loadSourceRunnerOptions(){try{updateSourceRunners(await api(path('source-runners')));}catch(error){if(error.stale)throw error;updateSourceRunners([]);}}
function updateSourceRunners(rows){
    sourceState.runners=rows;const selected=el('source-runner').value||sourceState.runner;
    el('source-runner').replaceChildren();const empty=node('option','Runner seçilmedi · manuel yol');empty.value='';el('source-runner').append(empty);
    for(const row of rows){const s=row.status;const option=node('option',row.name+' · '+(s?.connection||'unverified')+' / '+(s?.authorization||'not_reported')+' / '+(s?.execution||'not_reported')+(s?.recovery_required?' · recovery gerekli':''));option.value=row.id;option.disabled=!sourceRunnerReady(row);el('source-runner').append(option);}
    const eligible=rows.filter(sourceRunnerReady);
    if(rows.some(r=>r.id===selected&&sourceRunnerReady(r)))el('source-runner').value=selected;
    else if(eligible.length===1)el('source-runner').value=eligible[0].id;
    updateSourceControls();
    if(sourceState.id&&!sourceState.result&&sourceState.runtime&&!sourceState.pending)pollSourceInspection(sourceState.generation,viewEpoch,project);
}
function updateSourceControls(){
    let runtime;try{runtime=sourceRuntime();}catch(_){return;}
    const profile=runtime.agent?.transport;
    const selected=sourceState.runners.find(r=>r.id===el('source-runner').value&&sourceRunnerReady(r));
    const automatic=profile==='python'&&selected&&!el('source-manual').checked;
    const image=profile==='container'&&!el('source-manual').checked;
    el('source-manual-fields').hidden=Boolean(automatic||image);
    el('source-inspect').disabled=connectionBusy||connectionUncertain||sourceState.pending||!automatic;
    el('source-cancel').hidden=!sourceState.id||!sourceState.pending;
    if(sourceState.pending)el('connection-save').disabled=true;
    text(el('source-runner-guidance'),selected?'Yetki ve son temas gözlendi; canlı process/execution garantisi değildir. Workspace, runner başlatılırken operatör tarafından seçilir.':'Uygun kaynak inceleme runner’ı yok. Kurulumu tamamlayın, --inspect-sources iznini verin ve runner durumunu yenileyin. Manuel kimlik kaydı, runner yetkisini veya recovery engelini kaldırmaz.');
    if(image){text(el('source-status'),'Image kimliği bildirilen immutable digest’ten alınacak. Yerel image varlığı veya çalışabilirliği doğrulanmadı.');}
    else if(profile==='http'){text(el('source-status'),'HTTP artifact kimliği manuel bildirilir. Endpoint URL’si kaynak sürümü veya içerik hash’i değildir; gizli bir uzak servis keşfi yapılmaz.');}
    renderRunnerCommands();
}
function sourceConfigurationValid(){
    let runtime;try{runtime=sourceRuntime();}catch(_){return null;}
    if(el('source-manual').checked)return null;
    if(runtime.agent?.transport==='container')return true; // authoritative pinned-image validation remains on the server
    const selected=sourceState.runners.find(r=>r.id===el('source-runner').value&&sourceRunnerReady(r));
    if(runtime.agent?.transport!=='python'||!selected)return null;
    if(sourceState.result&&sourceState.runtime===JSON.stringify(runtime)&&sourceState.runner===selected.id)return true;
    text(el('source-status'),'Önce seçilen kaynağı inceleyin. Yarım veya belirsiz inceleme kaynak kaydı için yeterli değildir.');return false;
}
function sourceConnectionFields(runtime){
    if(!el('source-manual').checked&&runtime.agent?.transport==='python'&&sourceState.result&&sourceState.runtime===JSON.stringify(runtime)&&sourceState.runner===el('source-runner').value)
        return {source_inspection:sourceState.id,source_draft:sourceState.draft};
    if(!el('source-manual').checked&&runtime.agent?.transport==='container')return {artifact_digest:(runtime.agent.image||'').split('sha256:').pop()};
    return {artifact_digest:el('digest').value};
}
function sourceStillCurrent(generation,epoch,target){return generation===sourceState.generation&&epoch===viewEpoch&&target===project;}
async function pollSourceInspection(generation,epoch,target){
    if(!sourceStillCurrent(generation,epoch,target)||!sourceState.id)return;
    sourceState.pending=true;updateSourceControls();
    try{
        const row=await api('projects/'+target+'/source-inspections/'+sourceState.id);
        if(!sourceStillCurrent(generation,epoch,target))return;
        if(sourceState.runtime!==JSON.stringify(sourceRuntime())||sourceState.runner!==el('source-runner').value){sourceState.pending=false;text(el('source-status'),'Ayarlar değişti. Eski inceleme sonucu bu bağlantıda kullanılmayacak.');return;}
        if(row.state==='completed'){
            sourceState.result=row.result;sourceState.pending=false;
            text(el('source-status'),'Kaynak incelemesi tamamlandı (runner bildirimi). Kaynak kimliği henüz kaydedilmedi; çalıştırılacak dosyalarla eşleşme ve preflight yapılmadı. Behavioral PASS ve release yetkisi yok.');
            showConnectionStep(false);return;
        }
        if(['queued','inspecting'].includes(row.state)){
            text(el('source-status'),row.state==='queued'?'Seçilen runner bekleniyor. Agent çalıştırılmadı.':'Kaynak, sınırlı okuyucuda inceleniyor; agent import edilmez/çalıştırılmaz.');
            sourceState.timer=setTimeout(()=>pollSourceInspection(generation,epoch,target),1000);return;
        }
        sourceState.pending=false;sourceState.result=null;
        text(el('source-status'),'İnceleme tamamlanamadı: '+row.state+'. Otomatik yeniden dispatch yok. Durumu inceleyin; yeni inceleme açık bir kullanıcı işlemidir.');
        sourceState.key=null;sourceState.id=null;showConnectionStep(false);
    }catch(error){if(!sourceStillCurrent(generation,epoch,target)||error.stale)return;sourceState.pending=false;text(el('source-status'),'İnceleme durumu belirsiz. Kaynak doğrulanmadı. Aynı isteği açıkça takip edebilir veya manuel yolu seçebilirsiniz.');updateSourceControls();}
}
async function startSourceInspection(){
    if(sourceState.pending||connectionBusy||connectionUncertain)return;
    if(!credential||!project){text(el('source-status'),'Önce giriş yapın ve proje seçin.');return;}
    let runtime;try{runtime=sourceRuntime();}catch(_){text(el('source-status'),'Çalışma ayarlarını kontrol edin.');return;}
    const selected=sourceState.runners.find(r=>r.id===el('source-runner').value&&sourceRunnerReady(r));
    if(!selected||runtime.agent?.transport!=='python')return;
    const serialized=JSON.stringify(runtime);
    if(sourceState.runtime!==serialized||sourceState.runner!==selected.id){sourceState.key=null;sourceState.id=null;sourceState.result=null;sourceState.generation++;}
    sourceState.runtime=serialized;sourceState.runner=selected.id;sourceState.key??=crypto.randomUUID().replaceAll('-','');
    const generation=sourceState.generation,epoch=viewEpoch,target=project;
    if(sourceState.id){pollSourceInspection(generation,epoch,target);return;}
    sourceState.pending=true;updateSourceControls();text(el('source-status'),'Sınırlı kaynak inceleme isteği gönderiliyor…');
    try{
        const row=await api('projects/'+target+'/source-inspections',{runner_id:selected.id,runtime,source_draft:sourceState.draft,request_key:sourceState.key});
        if(!sourceStillCurrent(generation,epoch,target))return;
        sourceState.id=row.id;pollSourceInspection(generation,epoch,target);
    }catch(error){if(!sourceStillCurrent(generation,epoch,target)||error.stale)return;sourceState.pending=false;text(el('source-status'),'İstek doğrulanamadı veya sonucu belirsiz. Runner durumunu kontrol edin. Aynı kapsamla tekrar tıklamak aynı request kimliğini takip eder; ikinci execution başlatmaz.');updateSourceControls();}
}
function sourceInputChanged(){
    if(!sourceState.runtime)return;
    let current;try{current=JSON.stringify(sourceRuntime());}catch(_){current=null;}
    if(current!==sourceState.runtime||sourceState.runner!==el('source-runner').value){clearTimeout(sourceState.timer);sourceState.generation++;sourceState.pending=false;sourceState.result=null;text(el('source-status'),'Kaynak kapsamı veya runtime değişti. Yeni ayarlar için yeniden inceleme gerekir.');}
    updateSourceControls();
}
function renderRunnerCommands(){
    const server=location.origin;
    const windows=`# AgentGuard kurulu Python ortamında çalıştırın. Secret paylaşmayın.\n$ErrorActionPreference = 'Stop'\n$agServer = '${server}'\n$agWorkspace = Read-Host 'Bu runner için workspace tam yolu'\n$agPrivate = Join-Path $env:LOCALAPPDATA ('AgentGuardRunner-' + [guid]::NewGuid().ToString('N'))\nif (Test-Path -LiteralPath $agPrivate) { throw 'Hedef mevcut; duruldu.' }\nNew-Item -ItemType Directory -Path $agPrivate -ErrorAction Stop | Out-Null\n$agSid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User\n$agAcl = [System.Security.AccessControl.DirectorySecurity]::new()\n$agAcl.SetOwner($agSid)\n$agAcl.SetAccessRuleProtection($true, $false)\n$agRule = [System.Security.AccessControl.FileSystemAccessRule]::new($agSid, 'FullControl', 'ContainerInherit, ObjectInherit', 'None', 'Allow')\n$agAcl.AddAccessRule($agRule)\nSet-Acl -LiteralPath $agPrivate -AclObject $agAcl -ErrorAction Stop\n$agRunnerKey = Join-Path $agPrivate 'runner.key'\n$agEnrollmentInput = Read-Host 'Tek kullanımlık enrollment kodu' -AsSecureString\ntry {\n    ([System.Net.NetworkCredential]::new('', $agEnrollmentInput)).Password | python -m agentguard.cli.main management enroll --server "$agServer" --credential-file "$agRunnerKey" --enrollment-stdin\n    if ($LASTEXITCODE -ne 0) { throw 'Enrollment tamamlanmadı; duruldu.' }\n} finally { Remove-Variable agEnrollmentInput -ErrorAction SilentlyContinue }\npython -m agentguard.cli.main management runner --server "$agServer" --credential-file "$agRunnerKey" --workspace "$agWorkspace" --cache (Join-Path $agPrivate 'cache') --inspect-sources`;
    const posix=`# AgentGuard kurulu Python ortamında; Linux/POSIX terminali.\nset -eu\numask 077\nagServer='${server}'\nprintf 'Bu runner için workspace tam yolu: ' >&2\nIFS= read -r agWorkspace\nagPrivate=$(mktemp -d "$HOME/.agentguard-runner.XXXXXXXX")\n# Enrollment kodunu yalnız Python gizli istemine girin.\npython -m agentguard.cli.main management enroll --server "$agServer" --credential-file "$agPrivate/runner.key"\npython -m agentguard.cli.main management runner --server "$agServer" --credential-file "$agPrivate/runner.key" --workspace "$agWorkspace" --cache "$agPrivate/cache" --inspect-sources`;
    text(el('runner-setup-commands'),el('runner-os').value==='windows'?windows:posix);
}
el('source-inspect').addEventListener('click',startSourceInspection);
el('refresh-runners').addEventListener('click',action(loadSourceRunnerOptions));
el('source-cancel').addEventListener('click',async()=>{const id=sourceState.id,epoch=viewEpoch,target=project;if(!id)return;try{await api('projects/'+target+'/source-inspections/'+id+'/cancel',{});if(epoch===viewEpoch)pollSourceInspection(sourceState.generation,epoch,target);}catch(error){if(!error.stale)text(el('source-status'),'İptal sonucu belirsiz; incelemeyi tamamlandı saymayın.');}});
for(const id of ['agent-transport','agent-reference','agent-source','agent-endpoint','observer-endpoint','agent-image','container-reference','connection-environment','allowed-tools','runtime','use-runtime-json','observer-writes','source-runner'])el(id).addEventListener('change',sourceInputChanged);
el('source-manual').addEventListener('change',()=>{showConnectionStep(false);});
el('runner-os').addEventListener('change',renderRunnerCommands);
function allowedLocation(){const value=location.hash.slice(1);return Object.hasOwn(AGWorkspace.titles,value)?value:null;}
function navigateWorkspace(view,options={}){
 if(!Object.hasOwn(AGWorkspace.titles,view))view='overview';
 if(!credential){el('access-panel').hidden=false;return;}
 if(!project&&!['overview','settings'].includes(view)){text(el('status'),'Önce bir proje oluşturun veya seçin.');return;}
 const previous=document.body.dataset.workspaceView;
 if(previous!==view){if(previous==='runs')clearSelectedReport();if(previous==='regression'){comparisonVersion++;el('compare').reset();el('comparison').replaceChildren();}if(previous==='runners')leaveEnrollmentView();}
 document.body.dataset.workspaceView=view;document.body.dataset.authenticated='true';
 for(const panel of document.querySelectorAll('[data-workspace-panel]')){panel.hidden=panel.dataset.workspacePanel!==view;panel.dataset.navHidden=String(panel.hidden);}
 for(const button of el('workspace-navigation').querySelectorAll('button[data-workspace]')){if(button.dataset.workspace===view)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');}
 text(el('workspace-heading'),AGWorkspace.titles[view]);text(el('workspace-description'),AGWorkspace.descriptions[view]);document.title=AGWorkspace.titles[view]+' · AgentGuard';
 el('workspace-menu').setAttribute('aria-expanded','false');delete document.body.dataset.menuOpen;
 if(options.history!==false){const target='#'+view;if(location.hash!==target)history[options.replace?'replaceState':'pushState'](null,'',location.pathname+target);}
 el('workspace-heading').focus();window.scrollTo({top:0});
 if(options.load===false||!project)return;
 if(view==='overview'&&!options.overviewLoaded)action(()=>loadWorkspaceOverview())();
 if(view==='scenarios')action(()=>loadCases())();
 if(view==='runs'||view==='regression')action(()=>loadRuns())();
 if(view==='runners'){action(loadRunners)();action(loadSourceRunnerOptions)();}
 if(view==='agents'){if(discoveryDashboard)action(()=>discoveryDashboard.load())();action(loadSourceRunnerOptions)();if(!options.overviewLoaded)action(()=>loadWorkspaceOverview())();}
 if(view==='settings')action(loadSettings)();
}
for(const button of el('workspace-navigation').querySelectorAll('button[data-workspace]'))button.addEventListener('click',()=>navigateWorkspace(button.dataset.workspace));
for(const button of document.querySelectorAll('[data-go]'))button.addEventListener('click',()=>navigateWorkspace(button.dataset.go));
el('test-workspace').addEventListener('toggle',()=>{if(el('test-workspace').open){el('test-workspace').open=false;document.body.dataset.scenarioMode='authoring';navigateWorkspace('scenarios');}});
el('workspace-menu').addEventListener('click',()=>{const open=el('workspace-menu').getAttribute('aria-expanded')!=='true';el('workspace-menu').setAttribute('aria-expanded',String(open));if(open)document.body.dataset.menuOpen='true';else delete document.body.dataset.menuOpen;});
el('access-switch').addEventListener('click',()=>{el('access-panel').hidden=false;el('token').focus();});
for(const event of ['popstate','hashchange'])window.addEventListener(event,()=>{if(credential&&(allowedLocation()||'overview')!==document.body.dataset.workspaceView)navigateWorkspace(allowedLocation()||'overview',{history:false});});
el('copy-runner-commands').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(el('runner-setup-commands').textContent);text(el('runner-copy-status'),'Komut şablonu kopyalandı; token/credential içermez. Kendi terminalinizde inceleyip çalıştırın.');}catch(_){text(el('runner-copy-status'),'Otomatik kopyalama kullanılamadı. Görünen güvenli şablonu elle seçebilirsiniz.');}});
for(const option of el('runner-os').options)option.defaultSelected=option.value===(/Win/.test(navigator.platform)?'windows':'posix');
updateSourceControls();

function resetAuthoring(reset=true){generationBuilderVersion++;if(!reset)return;reviewDrafts.clear();generationBuilder=null;for(const id of ['fixture-editor','rule-editor'])el(id).replaceChildren();el('authoring-controls').hidden=true;text(el('authoring-status'),'');}
el('authoring-open').addEventListener('click',action(async()=>{
 document.body.dataset.scenarioMode='authoring';
 if(generationBuilder){el('authoring-controls').scrollIntoView({block:'start'});return;}
 const epoch=viewEpoch,version=++generationBuilderVersion,fixture=el('fixture').value,rules=el('rules').value;const target=project;
 try{const data=await authoringRequest({mode:'decode',fixture,rules});if(epoch!==viewEpoch||target!==project||version!==generationBuilderVersion||fixture!==el('fixture').value||rules!==el('rules').value)return;
 const changed=()=>generationBuilderVersion++;const fixtureEditor=AGAuthoring.tree(el('fixture-editor'),data.fixture,'Başlangıç ortamı',changed);generationBuilder={fixture:fixtureEditor,rules:AGAuthoring.rules(el('rule-editor'),data.rules,changed,()=>fixtureEditor.get())};el('authoring-controls').hidden=false;el('generation-advanced').open=false;text(el('authoring-status'),'Alan editörü açık. Bu bir taslaktır; doğruluk veya onay kanıtı değildir.');
 }catch(error){if(epoch!==viewEpoch)return;generationBuilder=null;el('authoring-controls').hidden=true;text(el('authoring-status'),'Alan düzenleyicisi bu veriyi doğrulayamadı veya server desteklemiyor. Gelişmiş metin değiştirilmedi; onu kullanın.');el('generation-advanced').open=true;throw error;}
}));
el('authoring-apply').addEventListener('click',action(async()=>{
 if(!generationBuilder)return;const epoch=viewEpoch,version=generationBuilderVersion;const data=await authoringRequest({mode:'compile',fixture:generationBuilder.fixture.get(),rules:generationBuilder.rules.get()});if(epoch!==viewEpoch||version!==generationBuilderVersion)return;el('fixture').value=data.fixture_json;el('rules').value=data.rules_json;generationBuilder=null;generationBuilderVersion++;el('authoring-controls').hidden=true;el('generation-advanced').open=true;text(el('authoring-status'),'Canonical JSON/kurallar aktarıldı; metin olarak düzenleyebilirsiniz.');
}));
for(const id of ['fixture','rules'])el(id).addEventListener('input',()=>{generationBuilder=null;generationBuilderVersion++;el('authoring-controls').hidden=true;text(el('authoring-status'),'Gelişmiş metin kullanılıyor; alan editörünü açarak tekrar dönüştürebilirsiniz.');});
function structuredRevision(item,current,assertCurrent){
 const box=node('details');box.dataset.revisionEditor='';box.append(node('summary','Görev, başlangıç ortamı ve beklentileri düzenle · yeni revision'));
 box.append(node('p','Değişiklik yeni taslak oluşturur. Önceki review/onay yeni sürüme taşınmaz; frozen suite pinleri yeniden doğrulanmalıdır. Runtime/source pin bu formdan değiştirilmez.'));
 const info=node('p');info.setAttribute('role','status');const host=node('div');const advanced=node('details');advanced.append(node('summary','Gelişmiş scenario JSON · desteklenmeyen alanlar korunur'));
 const raw=node('textarea');raw.setAttribute('aria-label','Yeni scenario JSON');advanced.append(raw);const mode=node('input');mode.type='checkbox';mode.checked=true;const ml=node('label',' Alan tabanlı revision kullan');ml.prepend(mode);
 const reason=node('input');reason.setAttribute('aria-label','Revision gerekçesi');const rl=node('label','Değişiklik gerekçesi');rl.append(reason);
 const preview=node('button','Değişiklikleri önizle');preview.type='button';preview.disabled=true;const apply=node('button','Yeni revision oluştur');apply.type='button';apply.disabled=true;const diff=node('div');diff.setAttribute('aria-live','polite');box.append(info,ml,host,advanced,rl,preview,diff,apply);
 let builder=null,baseline=null,prepared=null,loading=false,version=0,legacy=false,loaded=false;
 function changed(){version++;prepared=null;apply.disabled=true;}
 box.addEventListener('input',changed);mode.addEventListener('change',()=>{host.hidden=!mode.checked;advanced.open=!mode.checked;changed();});
 box.addEventListener('toggle',()=>{if(!box.open||loading||loaded||legacy)return;loading=true;text(info,'Canonical scenario ve kesin değer tipleri yükleniyor…');action(async()=>{try{assertCurrent();const data=await authoringRequest({mode:'case',case_id:item.id});if(!current()||!box.isConnected)return;if(data.fingerprint!==item.case.fingerprint||data.revision!==item.case.revision)throw staleView();loaded=true;baseline=data.scenario;raw.value=data.scenario_json;if(data.scenario===null){mode.checked=false;mode.disabled=true;advanced.open=true;host.hidden=true;preview.disabled=false;text(info,'Alan sınırı aşıldı; tam canonical scenario korunuyor. Gelişmiş JSON ile düzenleyin.');return;}builder=AGAuthoring.tree(host,data.scenario,'Yeni scenario',changed);preview.disabled=false;text(info,'Yalnız taslak düzenlenir. Yeni fixture ve her oracle tekrar bağımsız incelenmelidir.');}catch(error){if(!current())return;if(['NOT_FOUND','INVALID_QUERY'].includes(error.message)){legacy=true;mode.checked=false;mode.disabled=true;advanced.open=true;preview.disabled=false;text(info,'Legacy API: alan düzenleyicisi yok. Canonical scenario JSON’u açıkça sağlayın; mevcut veri otomatik dönüştürülmedi.');}else{text(info,'Scenario doğrulanamadı; revision oluşturulmadı. Listeyi yenileyin.');}throw error;}finally{loading=false;}})();});
 function showDiff(before,after){
  diff.replaceChildren(node('h4','Önce / sonra · taslak farkı'));let changes=0;
  function compare(a,b,path){if(changes>=100)return;if(JSON.stringify(a)===JSON.stringify(b))return;
   if(a?.type==='object'&&b?.type==='object'){const left=new Map(a.entries.map(x=>[x.key,x.node])),right=new Map(b.entries.map(x=>[x.key,x.node]));for(const key of new Set([...left.keys(),...right.keys()]))compare(left.get(key),right.get(key),[...path,key]);return;}
   if(a?.type==='array'&&b?.type==='array'){for(let i=0;i<Math.max(a.items.length,b.items.length);i++)compare(a.items[i],b.items[i],[...path,String(i)]);return;}
   changes++;const d=node('details');d.append(node('summary',(path.join(' · ')||'Kök')+' · değişti'));const l=node('div'),r=node('div');l.append(node('p','Önce'));r.append(node('p','Sonra'));if(a){const h=node('div');AGAuthoring.readonly(h,a);l.append(h);}else l.append(node('p','Alan yoktu'));if(b){const h=node('div');AGAuthoring.readonly(h,b);r.append(h);}else r.append(node('p','Alan kaldırıldı'));d.append(l,r);diff.append(d);
  }
  compare(before,after,[]);if(!changes)diff.append(node('p','Veri değişikliği bulunmadı; gerekçe/provenance yine yeni revision oluşturabilir.'));if(changes>=100)diff.append(node('p','İlk 100 fark gösteriliyor; tam taslağı gelişmiş görünümde inceleyin.'));
 }
 preview.addEventListener('click',action(async()=>{assertCurrent();const n=version;if(!reason.value.trim())throw Error('Değişiklik gerekçesi gerekli.');apply.disabled=true;try{let data;if(legacy){JSON.parse(raw.value);data={scenario_json:raw.value};}else if(mode.checked)data=await authoringRequest({mode:'scenario',fixture:builder.get()});else{const parsed=await authoringRequest({mode:'decode-scenario',fixture:raw.value});data=parsed;}if(!current()||n!==version||!box.isConnected)return;prepared=data;raw.value=data.scenario_json;if(data.scenario_tree)showDiff(baseline,data.scenario_tree);else diff.replaceChildren(node('p',legacy?'Legacy client JSON kontrolü; authoritative backend doğrulaması yerine geçmez.':'Backend şema kontrolü başarılı; alan sınırı nedeniyle tam fark için canonical metni inceleyin.'));text(info,'önizleme hazır. Bu işlem onay veya execution başlatmadı.');apply.disabled=false;}catch(error){if(current())text(info,'Taslak geçersiz veya doğrulanamadı. Girdiler korundu; hatalı alanları kontrol edin.');throw error;}}));
 apply.addEventListener('click',action(async()=>{assertCurrent();if(!prepared)return;const n=version;const result=await api(path('cases/'+item.id+'/revise'),{},'{"scenario":'+prepared.scenario_json+',"reason":'+JSON.stringify(reason.value)+'}');if(current()&&n===version){scenarioState.openCase=result.id;await refreshScenarioMutation();}}));
 return box;
}

async function authoringRequest(body){if(body.mode==='compile'&&body.fixture?.type!=='object')throw Error('Başlangıç ortamının kökü alan grubu olmalı.');const data=await api(path('authoring'),body);if(data.schema_version!==1||data.authorizes_release!==false)throw Error('AUTHORING_FORMAT_UNVERIFIED');return data;}

el('authoring-back').addEventListener('click',()=>{document.body.dataset.scenarioMode='catalogue';el('scenario-library').scrollIntoView({block:'start'});});

if(window.AGDiscovery){
 discoveryDashboard=AGDiscovery.create(el('discovery-dashboard-host'),{
  fetch:(route)=>api(route),submit:(route,body)=>api(route,body),context:()=>({project,connection:el('connections').value,epoch:viewEpoch}),
  operations:()=>{el('discovery-operations').open=true;el('discovery-analyze').focus();},
  runtime:(host,current,preferred)=>{const version=++discoveryVersion;loadRuntimeObservations(project,()=>current()&&version===discoveryVersion,host,preferred);}
 });
 el('connections').addEventListener('change',()=>{resetDiscovery();if(document.body.dataset.workspaceView==='agents')discoveryDashboard.load();});
}
// Never accept credentials while a native form submission could reload the page.
el('login-loading').hidden=true;
el('token').disabled=false;
el('login').querySelector('button').disabled=false;
