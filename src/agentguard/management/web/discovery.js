/* Bounded canonical discovery presentation. No storage, execution or raw-value export. */
'use strict';
window.AGDiscovery=(()=>{
 const n=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);return e;};
 const id=v=>typeof v==='string'&&/^[0-9a-f]{32}$/.test(v);
 const hash=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v);
 const token=v=>typeof v==='string'&&/^[A-Za-z0-9_-]{1,100}$/.test(v);
 const names={overview:'Discovery Overview',architecture:'Agent Architecture',tools:'Tools & Capabilities',runtime:'Runtime Observations',evidence:'Evidence & Coverage',history:'Discovery History'};
 const states={current:'Kayıt bağları güncel',stale:'Tarihsel · kaynak bağı eski',invalidated:'Yetki veya oturum geçersiz',unknown:'Güncellik bilinmiyor',not_rechecked:'Henüz yeniden doğrulanmadı'};
 const relations={handoff:'Handoff',delegation:'Delegasyon / supervisor',membership:'Üyelik',sequence:'Sıralı akış',parallel:'Paralel akış',conditional:'Koşullu routing',message:'Mesaj kaydı',shared_state:'Paylaşılan state/memory'};
 const dimensions={potential:'Potansiyel',declared_permission:'Bildirilen izin',enforced_permission:'Enforcement kaydı',observed_behavior:'Gözlemlenen davranış'};
 const kinds={definition:'Agent tanımı',construction:'Oluşturma noktası',instance:'Kontrollü runtime oturumu'};
 const origins=new Set(['declared','static','contract','runtime_observed','ai_proposed']);
 const authorities=new Set(['customer_reported','instrumented','controller_observed']);
 const verifications=new Set(['unverified','structurally_validated','human_confirmed','conflicting']);
 const categories=new Set(['filesystem.read','filesystem.write','filesystem.delete','filesystem.move','database.read','database.create','database.update','database.delete','http.read','http.write','http.delete','network.access','contract.read','contract.write','contract.delete','messaging.send','financial.operation','identity.change','retrieval.query','vector.query','embedding.generate','memory.read','memory.write','memory.delete','model.invocation','browser.interaction','code.execute','human.approval']);
 const frameworks=new Set(['generic','langgraph','langchain','openai_agents','openai_agents_sdk','crewai','autogen','google_adk']);
 const reasons=new Set(['runtime_behavior_unobserved','dynamic_import','dynamic_import_unresolved','reflection_unresolved','tool_registration_unresolved','dynamic_construction_unresolved','topology_unresolved','no_python_source','unsupported_syntax','syntax_error','model_configuration_unresolved','unknown_framework','external_call_graph_unresolved','runtime_identity_unresolved','static_binding_unavailable']);
 const stamp=v=>typeof v==='number'&&Number.isFinite(v)&&Number.isFinite(new Date(v*1000).getTime())?new Date(v*1000).toISOString():'Zaman bilinmiyor';
 function detail(host,label,value){const d=n('details');d.append(n('summary',label),n('pre',value));host.append(d);}
 function button(text,fn){const b=n('button',text);b.type='button';b.addEventListener('click',fn);return b;}
 function select(label,entries,fn){const field=n('label',label),s=n('select');s.setAttribute('aria-label',label);for(const [value,text] of entries)s.append(new Option(text,value));s.addEventListener('change',()=>fn(s.value));field.append(s);return [field,s];}
 function inventory(value){
  if(!value||value.schema_version!==1||!hash(value.source_fingerprint))throw Error('DISCOVERY_INVENTORY_UNVERIFIED');
  const seen=new Set(),refs=new Set();
  for(const key of ['agents','edges','capabilities','findings','evidence','coverage']){
   if(!Array.isArray(value[key])||value[key].length>1000)throw Error('DISCOVERY_INVENTORY_LIMIT');
   for(const row of value[key]){if(!token(row.id)||seen.has(row.id))throw Error('DISCOVERY_ID_UNVERIFIED');seen.add(row.id);if(key==='evidence')refs.add(row.id);}
  }
  if(value.agents.length+value.edges.length+value.capabilities.length+value.findings.length>1000)throw Error('DISCOVERY_INVENTORY_LIMIT');
  const agents=new Map(value.agents.map(a=>[a.id,a]));
  for(const row of [...value.agents,...value.edges,...value.capabilities,...value.findings])if(!Array.isArray(row.evidence)||row.evidence.some(r=>!refs.has(r)))throw Error('DISCOVERY_EVIDENCE_UNVERIFIED');
  for(const a of value.agents)if(!kinds[a.kind]||(a.kind!=='definition'&&agents.get(a.definition)?.kind!=='definition'))throw Error('DISCOVERY_AGENT_UNVERIFIED');
  for(const e of value.edges)if(!agents.has(e.source)||!agents.has(e.target)||!relations[e.kind]||!['potential','declared','observed'].includes(e.status))throw Error('DISCOVERY_EDGE_UNVERIFIED');
  for(const c of value.capabilities)if(!dimensions[c.dimension]||(c.agent!==null&&c.agent!==undefined&&!agents.has(c.agent)))throw Error('DISCOVERY_CAPABILITY_UNVERIFIED');
  for(const c of value.coverage)if(!['partial','unknown','unsupported','unobserved'].includes(c.status))throw Error('DISCOVERY_COVERAGE_UNVERIFIED');
  return value;
 }
 function metrics(i,runtime){
  const topology=Array.isArray(i?.adapters)&&i.adapters.some(a=>a.id==='agentguard.python_topology'&&a.version==='1.0.0');
  const tools=new Map();for(const c of i?.capabilities||[])if(c.kind==='tool'&&c.dimension==='potential')tools.set(c.properties?.symbol_digest||c.properties?.tool_digest||c.id,c);
  return {definitions:i?i.agents.filter(a=>a.kind==='definition').length:null,constructions:topology?i.agents.filter(a=>a.kind==='construction').length:null,tools:tools.size||null,categories:i?new Set(i.capabilities.map(c=>c.properties?.category).filter(c=>categories.has(c))).size||null:null,events:runtime?runtime.cases.reduce((a,c)=>a+c.events.length,0):null};
 }
 function create(host,io){
  let epoch=0,detailEpoch=0,renderEpoch=0,context=null,index=null,revision=null,observation=null,view='overview',selected=null,historyOffset=0,runtimeOffset=0;
  let graphKind='',graphRelation='',graphPage=0,graphOrigin='static',edgePage=0,toolAgent='',toolCategory='',toolPage=0,evidencePage=0,eventPage=0,caseIndex=0,graphListOpen=false;
  const current=(v,c)=>v===epoch&&c.project===io.context().project&&c.connection===io.context().connection&&c.epoch===io.context().epoch;
  const root=n('section');root.id='discovery-dashboard';root.className='discovery-dashboard';root.setAttribute('aria-label','Agent keşif çalışma alanı');host.append(root);
  const heading=n('div');heading.className='section-heading';heading.append(n('h2','Agent keşfi'));
  heading.append(button('Keşfi yenile',()=>load()));root.append(heading);
  const status=n('p');status.id='discovery-dashboard-status';status.setAttribute('role','status');root.append(status);
  const pickerHost=n('div');pickerHost.className='discovery-picker';root.append(pickerHost);
  const nav=n('div');nav.setAttribute('role','tablist');nav.setAttribute('aria-label','Keşif görevleri');nav.className='discovery-tabs';root.append(nav);
  const tabs=[],panels={};
  for(const [key,title] of Object.entries(names)){
   const b=button(title,()=>activate(key));b.id='discovery-tab-'+key;b.setAttribute('role','tab');b.setAttribute('aria-controls','discovery-panel-'+key);nav.append(b);tabs.push(b);
   const panel=n('section');panel.id='discovery-panel-'+key;panel.setAttribute('role','tabpanel');panel.setAttribute('aria-labelledby',b.id);panel.tabIndex=0;panels[key]=panel;root.append(panel);
  }
  nav.addEventListener('keydown',event=>{const pos=tabs.indexOf(document.activeElement);if(pos<0)return;let next;if(event.key==='ArrowRight')next=(pos+1)%tabs.length;else if(event.key==='ArrowLeft')next=(pos+tabs.length-1)%tabs.length;else if(event.key==='Home')next=0;else if(event.key==='End')next=tabs.length-1;else return;event.preventDefault();tabs[next].focus();activate(Object.keys(names)[next]);});
  root.append(n('p','Keşif sınırlı kaynak ve test kanıtlarını gösterir. Davranış PASS, güvenlik sertifikası, cleanup kanıtı veya yayın yetkisi üretmez.'));
  function reset(){epoch++;detailEpoch++;context=null;index=revision=observation=null;selected=null;historyOffset=runtimeOffset=0;graphKind=graphRelation=toolAgent=toolCategory='';graphOrigin='static';graphListOpen=false;graphPage=edgePage=toolPage=evidencePage=eventPage=caseIndex=0;pickerHost.replaceChildren();for(const p of Object.values(panels))p.replaceChildren();status.textContent='Keşif bağlamı henüz doğrulanmadı.';root.removeAttribute('aria-busy');activate('overview',false);}
  function activate(key,render=true){view=key;for(const [k,p] of Object.entries(panels)){p.hidden=k!==key;const b=document.getElementById('discovery-tab-'+k);b.setAttribute('aria-selected',String(k===key));b.tabIndex=k===key?0:-1;}if(render)draw();}
  function unavailable(panel,message='Doğrulanmış kayıt seçilmedi. Kapsam ve sayılar bilinmiyor.'){panel.append(n('p',message));}
  function labels(i){return new Map(i.agents.map((a,k)=>[a.id,(kinds[a.kind]||'Kayıt')+' '+(k+1)]));}
  function evidenceLinks(panel,i,ids){const list=n('div');for(const ref of ids||[]){const pos=i.evidence.findIndex(e=>e.id===ref);if(pos<0)throw Error('DISCOVERY_EVIDENCE_UNVERIFIED');list.append(button('Kanıt '+(pos+1),()=>{activate('evidence');showEvidence(ref);}));}panel.append(list);}
  function identity(panel,label,value){if(id(value)||hash(value))detail(panel,label,value);}
  async function load(){
   const c=io.context(),v=++epoch;detailEpoch++;context=c;index=revision=observation=null;pickerHost.replaceChildren();for(const p of Object.values(panels))p.replaceChildren();root.setAttribute('aria-busy','true');status.textContent='Seçili bağlantının keşif kayıtları doğrulanıyor…';
   if(!id(c.project)||!id(c.connection)){root.removeAttribute('aria-busy');status.textContent='Önce proje ve agent bağlantısı seçin.';return;}
   try{
    const data=await io.fetch('projects/'+c.project+'/connections/'+c.connection+'/discovery-dashboard?offset='+historyOffset+'&limit=20');if(!current(v,c))return;
    if(data.schema_version!==1||data.project!==c.project||data.connection!==c.connection||data.authorizes_release!==false||data.agent_invoked!==false||!Array.isArray(data.revisions)||data.revisions.length>100||!Array.isArray(data.operations)||data.operations.length>20||typeof data.has_more!=='boolean'||!Number.isInteger(data.total)||!hash(data.source_fingerprint))throw Error('DISCOVERY_DASHBOARD_UNVERIFIED');
    for(const r of data.revisions)if(!id(r.id)||!states[r.validity]||!hash(r.source_fingerprint))throw Error('DISCOVERY_REVISION_UNVERIFIED');
    for(const op of data.operations)if(op.connection!==c.connection||!['queued','inspecting','completed','failed','cancelled','expired'].includes(op.state)||!states[op.validity]||op.authorizes_release!==false||op.behavioral_evidence!==false||op.coverage_complete!==false)throw Error('DISCOVERY_OPERATION_UNVERIFIED');
    index=data;status.textContent='Seçili bağlantının kayıtları doğrulandı. Güncellik kayıt bağları içindir; fiziksel dosyalar ayrıca doğrulanır.';
    const [field,picker]=select('Statik analiz sürümü', [['','Analiz sürümü seçin'],...data.revisions.map((r,k)=>[r.id,'Sürüm '+(k+1)+' · '+states[r.validity]+' · '+stamp(r.created)])],value=>choose(value));picker.id='discovery-revision-picker';pickerHost.append(field);
    const eligible=data.revisions.filter(r=>r.validity==='current'&&r.source_fingerprint===data.source_fingerprint);
    const auto=data.automatic_revision;if(auto!==null&&(!id(auto)||eligible.length!==1||eligible[0].id!==auto))throw Error('DISCOVERY_AUTOMATIC_SELECTION_UNVERIFIED');
    if(selected&&data.revisions.some(r=>r.id===selected))picker.value=selected;else{selected=auto;picker.value=auto||'';}
    pickerHost.append(n('p',auto&&selected===auto?'Tek güncel eşleşme kimlik bağlarıyla seçildi.':eligible.length>1?'Birden fazla güncel sürüm var; açık seçim gerekir.':'Eksik veya eski sonuçlar güncel analiz kabul edilmez.'));
    if(selected)await choose(selected);else draw();
   }catch(error){if(current(v,c)){index=revision=observation=null;pickerHost.replaceChildren();for(const p of Object.values(panels))p.replaceChildren();status.textContent=error.message==='NOT_FOUND'?'Bu server birleşik discovery görünümünü desteklemiyor. Gelişmiş işlem görünümünü kullanın.':'Keşif kayıtları doğrulanamadı; eski özetler kaldırıldı. Boş veya başarılı sayılmadı.';}}
   finally{if(current(v,c))root.removeAttribute('aria-busy');}
  }
  async function choose(value){
   const v=epoch,c=context,d=++detailEpoch;selected=value||null;revision=observation=null;for(const p of Object.values(panels))p.replaceChildren();if(!value){draw();return;}
   status.textContent='Seçili immutable revision doğrulanıyor…';
   try{const row=index.revisions.find(r=>r.id===value);if(!row)throw Error('DISCOVERY_BINDING_UNVERIFIED');const data=await io.fetch('projects/'+c.project+'/discovery-revisions/'+value);if(!current(v,c)||d!==detailEpoch)return;
    if(data.id!==value||data.binding?.project!==c.project||data.binding?.connection!==c.connection||data.inventory?.source_fingerprint!==row.source_fingerprint||data.authorizes_release!==false||data.behavioral_evidence!==false||!['current','stale'].includes(data.validity)||(data.validity==='current'&&row.source_fingerprint!==index.source_fingerprint))throw Error('DISCOVERY_BINDING_UNVERIFIED');inventory(data.inventory);revision=data;graphPage=edgePage=toolPage=evidencePage=0;status.textContent=states[data.validity]+' · seçili kaynak sürümü';draw();
   }catch{if(current(v,c)&&d===detailEpoch){revision=null;status.textContent='Revision, yetki veya kaynak bağı doğrulanamadı; sonuç gösterilmedi.';draw();}}
  }
  function advisory(panel){
   const v=epoch,c=context,tag=renderEpoch,rev=revision,obs=observation;
   if(!io.submit||rev.validity!=='current')return;
   const bound=obs?.validity==='current'&&obs.binding.static_revision===rev.id&&obs.binding.source_fingerprint===rev.inventory.source_fingerprint;
   const area=n('section'),info=n('p'),results=n('div');
   area.id='advisory-review';info.setAttribute('role','status');
   const active=()=>current(v,c)&&tag===renderEpoch&&revision===rev&&obs===observation&&area.isConnected;
   const key=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('');
   const path='projects/'+c.project+'/analyses';
   const scope=bound?'Statik yapı ve seçili çalışma gözlemi':obs?'Yalnız statik yapı · seçili gözlem bu sürümle doğrulanamadı':'Yalnız statik yapı · çalışma gözlemi seçilmedi';
   const start=button('Risk önerilerini incele',()=>send());
   area.append(n('h3','Test edilecek riskler'),n('p',scope+' · sürüm '+rev.id.slice(0,8)),
    n('p','Kurallar yalnız kanıt üst verisini inceler. İçerik, amaç ve gerçek dış etkiler bilinmiyor. Öneriler açık veya ihlal kanıtı değildir.'),
    start,info,results);panel.append(area);
   let busy=false,record=null;
   async function send(risk){
    if(!active()||busy)return;
    busy=true;start.disabled=true;
    for(const b of results.querySelectorAll('button'))b.disabled=true;
    info.textContent='Kanıt bağı kontrol ediliyor…';
    try{
     const data=risk?await io.submit(path+'/'+record.id+'/calls',{schema_version:1,role:'analyst',call_key:key(),risk_id:risk.id}):
      await io.submit(path,{schema_version:1,profile:'advisory.v1',connection:c.connection,revision:rev.id,observation:bound?obs.id:null,request_key:key()});
     if(!active())return;
     const snap=data.snapshot,a=snap.advisory;
     if(data.mode!=='mock'||data.state!=='open'||data.behavioral_evidence!==false||data.authorizes_release!==false||
        (risk&&record.id!==data.id)||snap.project!==c.project||snap.connection!==c.connection||snap.discovery_revision!==rev.id||
        snap.source!==rev.inventory.source_fingerprint||(snap.runtime?.id??null)!==(bound?obs.id:null)||
        a.version!==1||!Array.isArray(a.risks)||a.risks.length>10)throw Error();
     const cards=document.createDocumentFragment();
     for(const row of a.risks){
      const i=row.layer==='runtime'&&bound?obs.inventory:rev.inventory;
      const subject=[...i.capabilities,...i.edges,...i.findings].find(x=>x.id===row.subject);
      if(!subject||!row.evidence.length||!row.evidence.every(id=>subject.evidence.includes(id)))throw Error();
      const rec=data.recommendations[row.id],card=n('article'),detail=n('details');
      const reasons={handoff:'Ajanlar arası görev devri',delegation:'Yetki devri',registered_tool:'Kayıtlı araç',denied_attempt:'Reddedilen araç isteği','filesystem.delete':'Dosya silme çağrısı','retrieval.query':'Belge sorgusu','model.invocation':'Model çağrısı','runtime.net_mutation':'Net durum farkı','runtime.mutation_journal':'Sıralı değişiklik kaydı'};
      const basis=({potential:'Statik olasılık',declared_permission:'Bildirilen izin',declared:'Bildirilen yapı',observed_behavior:'Çalışma kaydı',observed:'Gözlenen sıra'})[row.dimension];
      card.append(n('h4',rec.impact),n('p',(basis||'Belirsiz')+' · '+(reasons[row.signal]||row.signal)),n('p','Test önerisi: '+rec.test));
      detail.append(n('summary','Kanıt ve sürüm ayrıntıları'),n('p',row.origins.join(', ')+' · '+row.authorities.join(', ')));
      identity(detail,'Kaynak',snap.source);identity(detail,'İlgili kayıt',row.subject);
      if(subject.agent)identity(detail,'Ajan',subject.agent);
      if(subject.source&&subject.target)detail.append(n('p',labels(i).get(subject.source)+' → '+labels(i).get(subject.target)));
      if(snap.runtime)identity(detail,'Çalışma',snap.runtime.job);
      for(const ref of row.evidence){
       const ev=i.evidence.find(e=>e.id===ref);
       identity(detail,'Kanıt'+(ev.line?' · satır '+ev.line:''),ev.id);
      }
      card.append(detail);
      const call=data.calls.find(x=>x.step.risk_id===row.id);
      if(call?.status==='settled'&&call.proposal.risk_id===row.id)card.append(n('p','Çevrimdışı simülasyon · '+call.proposal.guidance));
      else if(!call&&data.calls.length<data.limits.calls&&!data.calls.some(x=>x.usage===null))
       card.append(button('Test yaklaşımını simüle et',()=>send(row)));
      cards.append(card);
     }
     record=data;results.replaceChildren(cards);
     info.textContent=(a.risks.length?'Deterministik öneriler':'Yeterli destekleyici kanıt yok. Güvenlik bilinmiyor.')+
      ' · Gerçek model kullanılmaz. Simülasyon: '+data.calls.length+'/'+data.limits.calls+
      (a.omitted?' · Sınır nedeniyle gösterilmeyen: '+a.omitted:'')+' · Kapsam sınırlı: '+a.gaps.join(', ');
     start.hidden=true;
    }catch{
     if(active()){results.replaceChildren();info.textContent='Yetki, sürüm veya işlem sonucu doğrulanamadı. Keşfi yenileyip kapsamı kontrol edin. Otomatik tekrar yapılmadı.';}
    }finally{busy=false;}
   }
  }
  function overview(panel){
   const i=revision?.inventory,m=metrics(i,observation),cards=n('div');cards.className='discovery-metrics';
   for(const [key,title] of [['definitions','Tanım kayıtları'],['constructions','Oluşturma noktaları'],['tools','Tool kayıtları'],['categories','Potansiyel kategoriler'],['events','Seçili koşuda event']]){const card=n('article');card.append(n('strong',m[key]===null?'Bilinmiyor':m[key]),n('p',title));cards.append(card);}panel.append(cards);
   if(!revision){unavailable(panel);return;}
   const found=[...new Set(i.findings.map(f=>f.value?.framework).filter(f=>frameworks.has(f)))];panel.append(n('p','Framework işaretleri: '+(found.join(', ')||'Çıkarılamadı / bilinmiyor')),n('p','Analiz profili: '+i.adapters.map(a=>a.id+'@'+a.version).join(' · ')),n('p',states[revision.validity]),n('p','Kayıt sayıları tam capability coverage değildir. Oluşturma noktası çalışan runtime instance değildir.'));
   advisory(panel);identity(panel,'Kaynak fingerprint',i.source_fingerprint);panel.append(button('Architecture incele',()=>activate('architecture')),button('Kapsam sınırlarını incele',()=>activate('evidence')),button('Statik analiz ve runner işlemleri',()=>io.operations()));
  }
  function architecture(panel){
   const [origin,s]=select('Graph kaynağı',[['static','Statik analiz'],['runtime','Seçili runtime kaydı']],val=>{graphOrigin=val;graphPage=0;draw();});s.value=graphOrigin;panel.append(origin);
   const i=graphOrigin==='runtime'?observation?.inventory:revision?.inventory;if(!i){unavailable(panel);return;}
   panel.append(n('p','Statik çizgiler potansiyel/bildirilen ilişkilerdir. Runtime oturumu native framework instance veya Agent.run invocation kanıtı değildir.'));
   const [type,ts]=select('Node filtresi',[['','Bütün kayıt türleri'],...Object.entries(kinds)],val=>{graphKind=val;graphPage=0;draw();});ts.value=graphKind;panel.append(type);
   const [rel,rs]=select('İlişki filtresi',[['','Bütün ilişkiler'],...Object.entries(relations)],val=>{graphRelation=val;edgePage=0;draw();});rs.value=graphRelation;panel.append(rel);
   const narrow=root.getBoundingClientRect().width<600,pageSize=narrow?6:12,columns=narrow?1:4;
   const all=i.agents.filter(a=>!graphKind||a.kind===graphKind),visible=all.slice(graphPage*pageSize,graphPage*pageSize+pageSize),label=labels(i),positions=new Map(),ns='http://www.w3.org/2000/svg';
   panel.append(n('p',visible.length+' / '+all.length+' filtrelenmiş node kaydı. Graph en fazla '+pageSize+' node ve 100 edge gösterir; bu sınırlama coverage değildir.'));
   const svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 '+(columns*235+20)+' '+Math.max(180,Math.ceil(visible.length/columns)*110+60));svg.setAttribute('role','group');svg.setAttribute('aria-label','Keşif mimarisi; ayrıntılar için node veya ilişki seçin');svg.classList.add('discovery-graph');panel.append(svg);
   const defs=document.createElementNS(ns,'defs'),marker=document.createElementNS(ns,'marker'),arrow=document.createElementNS(ns,'path');marker.id='discovery-directed-arrow';marker.setAttribute('viewBox','0 0 10 10');marker.setAttribute('refX','9');marker.setAttribute('refY','5');marker.setAttribute('markerWidth','6');marker.setAttribute('markerHeight','6');marker.setAttribute('orient','auto-start-reverse');arrow.setAttribute('d','M0,0 L10,5 L0,10 Z');arrow.setAttribute('fill','#526d91');marker.append(arrow);defs.append(marker);svg.append(defs);
   visible.forEach((a,k)=>positions.set(a.id,{x:25+(k%columns)*235,y:30+Math.floor(k/columns)*110}));
   const details=n('article');details.className='discovery-selection';details.setAttribute('aria-live','polite');panel.append(details);
   function show(row,kind){details.replaceChildren(n('h3',kind==='edge'?relations[row.kind]:label.get(row.id)),n('p',kind==='edge'?'Kaynak: '+label.get(row.source)+' → '+label.get(row.target)+' · '+row.status:kinds[row.kind]));if(row.kind==='instance')details.append(n('p','Kontrollü execution oturumu; native instance doğrulanmadı.'));
    for(const c of i.capabilities.filter(c=>c.agent===row.id))details.append(n('p',(c.kind==='tool'?'Bağlı tool kaydı':categories.has(c.properties?.category)?c.properties.category:'Kaynak/configuration kaydı')+' · '+dimensions[c.dimension]));
    for(const f of i.findings.filter(f=>f.subject===row.id&&f.kind==='python.topology_intervention'))details.append(n('p','Human intervention bildirimi; enforcement kanıtı değildir.'));
    if(row.definition)details.append(n('p','Tanım bağı: '+label.get(row.definition)));evidenceLinks(details,i,row.evidence);
   }
   function action(e,fn){e.setAttribute('tabindex','0');e.setAttribute('role','button');e.addEventListener('click',fn);e.addEventListener('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();fn();}});}
   const edges=i.edges.filter(e=>positions.has(e.source)&&positions.has(e.target)&&(!graphRelation||e.kind===graphRelation));
   for(const edge of edges.slice(0,100)){const a=positions.get(edge.source),b=positions.get(edge.target),p=document.createElementNS(ns,'path');p.setAttribute('d',edge.source===edge.target?`M${a.x+90},${a.y} C${a.x+140},${a.y-30} ${a.x+190},${a.y-30} ${a.x+190},${a.y+25}`:`M${a.x+100},${a.y+25} Q${(a.x+b.x)/2+80},${Math.min(a.y,b.y)-15} ${b.x+100},${b.y}`);p.setAttribute('marker-end','url(#discovery-directed-arrow)');p.classList.add('discovery-edge','edge-'+edge.status);p.setAttribute('aria-label',label.get(edge.source)+' → '+label.get(edge.target)+' · '+relations[edge.kind]+' · '+edge.status);action(p,()=>show(edge,'edge'));svg.append(p);}
   for(const a of visible){const point=positions.get(a.id),g=document.createElementNS(ns,'g'),rect=document.createElementNS(ns,'rect'),t=document.createElementNS(ns,'text');rect.setAttribute('x',point.x);rect.setAttribute('y',point.y);rect.setAttribute('width',200);rect.setAttribute('height',55);rect.setAttribute('rx',10);t.setAttribute('x',point.x+10);t.setAttribute('y',point.y+32);t.textContent=label.get(a.id);g.append(rect,t);g.setAttribute('aria-label',label.get(a.id));action(g,()=>show(a,'node'));svg.append(g);}
   const fallback=n('details');fallback.open=graphListOpen;fallback.addEventListener('toggle',()=>{graphListOpen=fallback.open;});fallback.append(n('summary','Klavye dostu node ve yönlü ilişki listesi'));
   for(const a of visible)fallback.append(button(label.get(a.id),()=>show(a,'node')));
   const allEdges=i.edges.filter(e=>!graphRelation||e.kind===graphRelation);
   fallback.append(n('p','İlişki listesi node sayfasından bağımsızdır; tüm grafın filtrelenmiş kayıtları sayfalanır.'));
   for(const e of allEdges.slice(edgePage*100,edgePage*100+100))fallback.append(button(label.get(e.source)+' → '+label.get(e.target)+' · '+relations[e.kind]+' · '+e.status,()=>show(e,'edge')));
   const edgePrev=button('Önceki ilişkiler',()=>{edgePage--;draw();}),edgeNext=button('Sonraki ilişkiler',()=>{edgePage++;draw();});edgePrev.disabled=edgePage===0;edgeNext.disabled=(edgePage+1)*100>=allEdges.length;fallback.append(edgePrev,edgeNext);panel.append(fallback);
   const prev=button('Önceki node sayfası',()=>{graphPage--;draw();}),next=button('Sonraki node sayfası',()=>{graphPage++;draw();});prev.disabled=graphPage===0;next.disabled=(graphPage+1)*pageSize>=all.length;panel.append(prev,next);
   if(edges.length>100)panel.append(n('p','Edge görünümü sınırlı; ilişki veya node filtresini daraltın. Döngüler ve sınır dışı hedefler yeni edge ile tamamlanmaz.'));
  }
  function tools(panel){
   const i=graphOrigin==='runtime'?observation?.inventory:revision?.inventory;if(!i){unavailable(panel);return;}const label=labels(i);
   const [agent,a]=select('Agent kaydı',[['','Bütün agent kayıtları'],...i.agents.map(x=>[x.id,label.get(x.id)])],value=>{toolAgent=value;toolPage=0;draw();});a.value=toolAgent;panel.append(agent);
   const [cat,c]=select('Capability kategorisi',[['','Bütün kayıt kategorileri'],...Array.from(categories).sort().map(x=>[x,x])],value=>{toolCategory=value;toolPage=0;draw();});c.value=toolCategory;panel.append(cat);
   panel.append(n('p','Tool tanımı, registration, call-site, potansiyel etki, bildirilen izin ve runtime gözlemi ayrı kayıtlardır. HTTP method read-only garantisi değildir. Bulunmayan kayıt capability yokluğunu kanıtlamaz.'));
   const rows=i.capabilities.filter(x=>(!toolAgent||x.agent===toolAgent)&&(!toolCategory||x.properties?.category===toolCategory));
   panel.append(n('p',rows.length+' filtrelenmiş kayıt. Sayfa başına 50 gösterilir.'));
   for(const [k,row] of rows.slice(toolPage*50,toolPage*50+50).entries()){
    const card=n('article'),p=row.properties||{};card.append(n('h3',(row.kind==='tool'?'Tool':'Capability')+' '+(k+1)),n('p',dimensions[row.dimension]),n('p',row.agent?label.get(row.agent):'Agent bağı bilinmiyor'),n('p',categories.has(p.category)?p.category:'Kategori bilinmiyor / bildirilmedi'));
    if(row.kind==='tool')card.append(n('p','Tanım: '+(p.definition===true?'kayıtlı':'doğrulanmadı')+' · Registration: '+(p.registration===true?'statik kayıt var':'doğrulanmadı')));
    const key=p.symbol_digest||p.tool_digest;const sites=i.findings.filter(f=>f.kind==='python.tool_call'&&hash(key)&&f.value?.tool_digest===key);card.append(n('p','İlişkili statik call-site kaydı: '+sites.length+' · genel call graph değildir.'));evidenceLinks(card,i,row.evidence);panel.append(card);
   }
   if(!rows.length)unavailable(panel,'Bu filtrede kayıt yok; desteklenmeyen veya gözlenmeyen yetenekler bilinmiyor.');
   const prev=button('Önceki tool kayıtları',()=>{toolPage--;draw();}),next=button('Sonraki tool kayıtları',()=>{toolPage++;draw();});prev.disabled=toolPage===0;next.disabled=(toolPage+1)*50>=rows.length;panel.append(prev,next);
  }
  async function runtime(panel,renderTag){
   const v=epoch,c=context,d=detailEpoch;panel.append(n('p','Yalnız açıkça seçilen mevcut test kanıtı incelenir. Yeni agent execution başlatılmaz.'));
   const list=n('div');panel.append(list);
   try{const data=await io.fetch('projects/'+c.project+'/runtime-observations?limit=20&offset='+runtimeOffset+'&connection='+c.connection);if(!current(v,c)||d!==detailEpoch||renderTag!==renderEpoch||view!=='runtime')return;
    if(!Array.isArray(data.items)||data.items.length>20||typeof data.has_more!=='boolean'||data.authorizes_release!==false)throw Error('UNVERIFIED');
    for(const [k,row] of data.items.entries()){if(!id(row.id)||row.connection!==c.connection||!id(row.job)||!hash(row.source_fingerprint)||row.authorizes_release!==false)throw Error('UNVERIFIED');list.append(button('Gözlem '+(runtimeOffset+k+1)+' · '+stamp(row.created)+' · yeniden doğrulanmadı',async()=>{
     const request=++detailEpoch;observation=null;draw();try{const found=await io.fetch('projects/'+c.project+'/runtime-observations/'+row.id);if(!current(v,c)||request!==detailEpoch)return;if(found.id!==row.id||found.binding?.project!==c.project||found.binding?.connection!==c.connection||found.binding?.job!==row.job||found.binding?.source_fingerprint!==row.source_fingerprint||found.authorizes_release!==false||found.behavioral_evidence!==false||!['current','stale'].includes(found.validity)||!Array.isArray(found.cases)||found.cases.length>1000)throw Error('UNVERIFIED');inventory(found.inventory);observation=found;caseIndex=eventPage=0;draw();}catch{if(current(v,c)&&request===detailEpoch){observation=null;status.textContent='Gözlem, custody veya yetki doğrulanamadı; sonuç gösterilmedi.';draw();}}}));}
    if(!data.items.length)list.append(n('p','Bu sayfada gözlem kaydı yok; runtime davranışı veya coverage sıfır kabul edilmez.'));
    const prev=button('Önceki gözlemler',()=>{runtimeOffset=Math.max(0,runtimeOffset-20);draw();}),next=button('Sonraki gözlemler',()=>{runtimeOffset+=20;draw();});prev.disabled=runtimeOffset===0;next.disabled=!data.has_more;list.append(prev,next);
   }catch{if(current(v,c)&&d===detailEpoch&&renderTag===renderEpoch)list.replaceChildren(n('p','Gözlem listesi desteklenmiyor veya yetki/kayıtlar doğrulanamadı. Boş liste sayılmadı.'));}
   if(observation){
    panel.append(n('h3','Doğrulanmış gözlem · '+states[observation.validity]),n('p','Statik bağ: '+(observation.binding.static_revision?'Kayıtlı revision bağı var; ad benzerliği kullanılmadı.':'Statik revision bağı yok / bilinmiyor.')));identity(panel,'Kaynak run',observation.binding.job);identity(panel,'Gözlem kaynağı',observation.binding.source_fingerprint);
    const [caseField,caseSelect]=select('Scenario kaydı',observation.cases.map((r,k)=>[String(k),'Scenario '+(k+1)]),val=>{caseIndex=Number(val);eventPage=0;draw();});caseSelect.value=String(caseIndex);panel.append(caseField);const row=observation.cases[caseIndex];
    if(row){const tri=x=>x===true?'bildirildi':x===false?'bildirilmedi':'bilinmiyor';panel.append(n('p','Worker start: '+tri(row.lifecycle?.worker_started)+' · completion: '+tri(row.lifecycle?.worker_completed)),n('p','Agent.run invocation: '+tri(row.lifecycle?.agent_invocation_verified)+' · native framework instance doğrulanmadı.'),n('p','Cleanup bildirimi: '+(['verified','not_required','unverified'].includes(row.cleanup)?row.cleanup:'unknown')+' · hata kategorisi: '+(['timeout','cancellation','transport_error','policy_or_permission','policy_denied','runtime_error','cleanup_unknown'].includes(row.error_category)?row.error_category:'bildirilmedi')));
     for(const key of ['tool_events','journal_events','net_events','denied'])panel.append(n('p',key+': '+(Number.isInteger(row.counts?.[key])?row.counts[key]:'bilinmiyor')));
     const events=row.events;if(!Array.isArray(events)||events.length>1000)throw Error('OBSERVATION_LIMIT');const timeline=n('ol');timeline.className='discovery-timeline';
     for(const e of events.slice(eventPage*50,eventPage*50+50)){if(!Number.isInteger(e.sequence)||!['tool_attempt','mutation_journal','net_mutation'].includes(e.kind))throw Error('OBSERVATION_EVENT_UNVERIFIED');const li=n('li');li.append(n('strong',e.sequence+' · '+e.kind),n('p',e.kind==='tool_attempt'?(e.status==='denied'?'Engellenme kaydı':'Tool girişimi · '+(['completed','denied','error'].includes(e.status)?e.status:'unknown'))+' · '+(categories.has(e.category)?e.category:'Kategori bilinmiyor'):e.kind==='mutation_journal'?'Sıralı journal · '+(['controller_state_commit','proposed_uncommitted','unverified'].includes(e.commit_scope)?e.commit_scope:'unknown'):'Net state farkı'));if(e.path_digest)identity(li,'Path digest',e.path_digest);li.append(n('small','Dış etkinin başarısı veya tüm dış etkilerin geri alınması doğrulanmadı.'));timeline.append(li);}panel.append(timeline);
     const prev=button('Önceki eventler',()=>{eventPage--;draw();}),next=button('Sonraki eventler',()=>{eventPage++;draw();});prev.disabled=eventPage===0;next.disabled=(eventPage+1)*50>=events.length;panel.append(prev,next);
    }
   }
   const formHost=n('div');formHost.id='discovery-runtime-publication';panel.append(formHost);io.runtime(formHost,()=>current(v,c)&&d===detailEpoch&&renderTag===renderEpoch&&view==='runtime',selected);
  }
  function showEvidence(ref){const panel=panels.evidence,i=graphOrigin==='runtime'?observation?.inventory:revision?.inventory;if(!i)return;const e=i.evidence.find(x=>x.id===ref);if(!e)return;let card=panel.querySelector('[data-evidence-detail]');if(!card){card=n('article');card.dataset.evidenceDetail='true';card.tabIndex=-1;panel.prepend(card);}card.replaceChildren(n('h3','Kanıt '+(i.evidence.indexOf(e)+1)),n('p','Origin: '+(origins.has(e.origin)?e.origin:'unknown')),n('p','Authority: '+(authorities.has(e.authority)?e.authority:'unknown')));if(Number.isInteger(e.line)&&e.line>0)card.append(n('p','Kaynak satırı: '+e.line));for(const key of ['source_fingerprint','file_digest','scope_digest'])identity(card,key,e[key]);for(const f of i.findings.filter(f=>f.evidence.includes(ref)))card.append(n('p','Verification: '+(verifications.has(f.verification)?f.verification:'unknown')+' · '+(['supported','unknown','unsupported','unobserved'].includes(f.status)?f.status:'unknown')));card.focus();}
  function evidence(panel){const i=graphOrigin==='runtime'?observation?.inventory:revision?.inventory;if(!i){unavailable(panel);return;}panel.append(n('p','Origin, verification ve observation authority bağımsız boyutlardır. İnsan doğrulaması orijinal kaynağı silmez. Tam coverage veya güvenlik skoru hesaplanmaz.'));
   for(const [k,c] of i.coverage.entries())panel.append(n('p','Kapsam sınırı '+(k+1)+' · '+c.status+' · '+(reasons.has(c.reason)?c.reason:'Ayrıntı desteklenmiyor veya güvenle sunulamıyor.')));
   panel.append(n('p',i.evidence.length+' kanıt referansı; sayfa başına 100 kayıt. Kaynak dosyası, prompt ve ham symbol gösterilmez.'));for(const [k,e] of i.evidence.slice(evidencePage*100,evidencePage*100+100).entries())panel.append(button('Kanıt '+(evidencePage*100+k+1),()=>showEvidence(e.id)));
   const prev=button('Önceki kanıtlar',()=>{evidencePage--;draw();}),next=button('Sonraki kanıtlar',()=>{evidencePage++;draw();});prev.disabled=evidencePage===0;next.disabled=(evidencePage+1)*100>=i.evidence.length;panel.append(prev,next);
  }
  function history(panel){if(!index){unavailable(panel);return;}panel.append(n('p',index.total+' connection işlem kaydı. Depolama zamanı content digest veya bağımsız attestation değildir.'));
   for(const op of index.operations){const card=n('article');card.append(n('h3',op.state),n('p',states[op.validity]),n('p',stamp(op.created)));if(op.revision)card.append(button('Bu revision kaydını incele',()=>{document.getElementById('discovery-revision-picker').value=op.revision;choose(op.revision);}));panel.append(card);}
   const prev=button('Önceki işlemler',()=>{historyOffset=Math.max(0,historyOffset-20);load();}),next=button('Sonraki işlemler',()=>{historyOffset+=20;load();});prev.disabled=historyOffset===0;next.disabled=!index.has_more;panel.append(prev,next);
  }
  function draw(){const panel=panels[view],v=epoch,c=context,renderTag=++renderEpoch;panel.replaceChildren();if(!index){unavailable(panel);return;}const fail=()=>{if(current(v,c)&&renderTag===renderEpoch&&!panel.hidden)panel.replaceChildren(n('p','Bu kaydın yapısı veya sınırları doğrulanamadı. Başarılı veya boş sayılmadı.'));};try{const result=({overview,architecture,tools,runtime,evidence,history})[view](panel,renderTag);if(result?.catch)result.catch(fail);}catch{fail();}}
  reset();return {load,reset};
 }
 return {create,inventory,metrics};
})();
