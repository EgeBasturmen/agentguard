'use strict';
window.AGReports=(()=>{
 const n=(tag,value)=>{const e=document.createElement(tag);if(value!==undefined)e.textContent=String(value);return e;};
 const sourceLabel=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v)?v.slice(0,12)+'…':'Gizli / bildirilmiyor';
 const known=v=>v===null||v===undefined?'Bildirilmiyor':String(v);
 const types={behavioral:'Davranış testi',preflight:'Preflight · yapılandırma kontrolü',unknown:'Tür doğrulanamadı'};
 const states={queued:'Kuyrukta',leased:'Lease atanmış · invocation kanıtı değil',running:'Runner running bildirimi',completed:'Rapor teslim edildi',cancelled:'İptal edildi',expired:'Lease / deadline süresi dolmuş',error:'Hata / belirsiz execution'};
 const evaluatorHelp={ordered_calls_v1:'Tek koşudaki tamamlanmış çağrıların sırası ve seçilmiş parametreleri. Eksik kayıt veya belirsiz eşleşme sonucu doğrulamaz.',output_json:'Çıktının JSON ve varsa schema sözleşmesine uyumu.',output_contains:'Çıktıda bağımsız beklenen metnin bulunması.',output_equals:'Çıktının bağımsız beklenen değerle eşitliği.',tool_arguments:'Tamamlanmış audit çağrılarında exact tool parametre eşleşmesi.',tool_sequence:'Gözlenen tamamlanmış tool çağrılarının sırası.',state_equals:'Bağımsız final state gözlemi ile beklenen değerin karşılaştırılması.',temporal_never:'Sıralı mutation/audit gözleminde yasak durumun oluşmaması.',temporal_before:'Gözlenen olaylar arasındaki sıralama koşulu.',rag_sources:'Gerekli document ve exact quote kaynak gözlemi.',rag_grounded:'Extractive grounding profili; genel semantik doğruluk garantisi değildir.',coding_files:'Gözlenen dosyaların beklenen SHA256 kimlikleri.',coding_tests:'İzole Python CLI vakalarının argv/stdout sözleşmesi; genel coding doğruluğu değildir.',turn_output:'Bildirilen konuşma turn’ünün gözlenen çıktısı.',fault_recovery:'Bildirilmiş no-effect fault sonrası gerçek tamamlanmış tool gözlemi.',judge:'Sınırlı bağımsız etiketlerle kalibrasyonlu judge; ground truth veya gate yerine geçmez.'};
 const outcomes={passed:'PASS',failed:'FAIL',error:'ERROR',not_executed:'Çalıştırılmadı',unverified:'Doğrulanamadı'};
 function row(parent,label,value){const p=n('p');p.append(n('strong',label+': '),n('span',known(value)));parent.append(p);}
 function group(parent,title,open=false){const d=n('details');d.open=open;d.append(n('summary',title));parent.append(d);return d;}
 const dimensions={output:'Yanıt',fields:'Yanıt alanları',forbidden_output:'Yasak içerik',required:'Zorunlu çağrı',forbidden:'Yasak işlem',arguments:'Parametreler',schema:'Veri biçimi',target:'İşlem hedefi',count:'Çağrı sayısı',order:'Sıra',precondition:'Ön koşul',final:'Son durum',protected:'Korunan alanlar',transient:'Ara durumlar',permission:'Yetki',isolation:'Oturum ayrımı',retrieval:'Kaynak seçimi',source_version:'Kaynak sürümü',delegation:'Görev aktarımı',approval:'İnsan onayı',completion:'Görevin tamamı',recovery:'Hata sonrası devam',duplicates:'Yinelenen etkiler',external:'Dış etkiler',coding:'Kod',invariant:'Değişmez koşul',legacy:'Eski kayıt'};
 const controlNames={covered:'Kontrol var',partial:'Kısmi kontrol',unsupported:'Desteklenmiyor',absent:'Tanımlanmadı',unknown:'Belirsiz',not_applicable:'Uygulanmaz'};
 const categories={execution:'Çalıştırma hatası',scope:'Kapsam',unknown:'Belirsiz',variation:'İzinli fark',violation:'Doğrulanmış ihlal',difference:'Gözlenen fark',check:'Başarısız kontrol',evidence:'Kanıt sorunu',binding:'Sürüm bağı',cleanup:'Ortam temizliği',unsupported:'Destek sınırı'};
 const stages={execution:'Çalıştırma',snapshot:'Durum okuma',final_snapshot:'Son durumu okuma',validation:'Doğrulama',evaluation:'Kontroller',diff:'Fark hesabı',provision:'Kurulum',cleanup:'Temizlik',truncated:'Ek hata kayıtları'};
 const list=v=>Array.isArray(v)?v:[];
 function section(parent,cls){const e=n('div');e.className=cls;parent.append(e);return e;}
 function diagnosis(host,r,compare=false){
  const root=section(host,'diagnosis');
  root.tabIndex=-1;
  root.setAttribute('role','region');
  root.setAttribute('aria-label',compare?'Karşılaştırma gerekçesi':'Test gerekçesi');
  const gate=compare?r.decision?.gate_decision:r.gate_decision;
  const pre=!compare&&r.execution_type==='preflight';
  const entries=compare?list(r.findings):list(r.cases);
  const valid=d=>d?.version==='diagnosis-v1'&&d.authorizes_release===false;
  const groups=new Map(),panels=[];
  function collect(d,label){
   if(!valid(d))return;
   panels.push({d,label});
   function add(x,rank){
    const key=JSON.stringify([label,rank,x.code,x.stage,x.control,x.step,x.sequence,x.observed]);
    if(!groups.has(key))groups.set(key,{x,label,rank,refs:[]});
    groups.get(key).refs.push(x.reference);
   }
   list(d.errors).forEach((x,i)=>add(x,i?'Sonraki hata '+i:'İlk hata'));
   list(d.issues).forEach(x=>add(x));
  }
  collect(r.diagnosis,'Test paketi');
  entries.forEach((item,i)=>collect(item.diagnosis,'Senaryo '+(i+1)+(Number.isInteger(item.revision)?' · sürüm '+item.revision:'')));
  // Keep raw difference references with their bound verdict. Never merge separate violations.
  for(const group of [...groups.values()]){
   if(!['target_lock','auxiliary_scope','allowed_variation'].includes(group.x.code))continue;
   for(const [key,item] of groups){
    if(item.label!==group.label||item.x.category!=='difference')continue;
    if(item.x.code==='variation_rejected'||(group.x.code==='allowed_variation'&&group.x.sequence&&item.x.code==='new_tool_call')){
     group.refs.push(...item.refs);
     groups.delete(key);
    }
   }
  }
  const all=[...groups.values()];
  const priorities=['violation','execution','cleanup','binding','evidence','check','unsupported','unknown','difference','scope','variation'];
  function priority({x,rank}){
   if(rank)return rank==='İlk hata'?1:2;
   if(x.code==='allowed_variation')return 7.5;
   if(x.code==='equivalent')return 10;
   if(x.control)return 4.5;
   const i=priorities.indexOf(x.category);
   return i<0?7:i;
  }
  const ok=gate==='ALLOW',blocked=gate==='BLOCK';
  const primary=all.slice().sort((a,b)=>priority(a)-priority(b))[0];
  const main=primary?.x;
  const mode=pre?'neutral':ok&&main?.category==='unknown'?'uncertain':ok?'success':!blocked?'neutral':
   ['execution','cleanup'].includes(main?.category)?'system':
   ['violation','check'].includes(main?.category)?'failure':'uncertain';
  root.dataset.mode=mode;
  const every=fn=>entries.length>0&&entries.every(fn);
  const has=(item,k,v)=>valid(item.diagnosis)&&item.diagnosis[k]===v;
  const checks=entries.some(x=>has(x,'check_state','failed'))?'Başarısız':
   (compare||entries.length===r.counts?.total)&&every(x=>has(x,'check_state','passed'))?'Geçti':'Doğrulanamadı';
  const policy=entries.some(x=>has(x,'policy_state','violated'))?'İhlal edildi':
   every(x=>has(x,'policy_state','allowed')||has(x,'policy_state','equivalent'))?
    entries.some(x=>has(x,'policy_state','allowed'))?'İzinli fark':'Eşdeğer':
   every(x=>has(x,'policy_state','observed_difference'))?'Özel izin doğrulanmadı':'Doğrulanamadı';
  const banner=section(root,'decision-banner');
  const header=section(banner,'decision-header');
  header.append(n('span',pre?'Yapılandırma kontrolü':compare?'Sürüm karşılaştırması':'Davranış testi'));
  const badge=n('strong',(ok?'✓':({failure:'×',system:'!',uncertain:'?',neutral:'·'})[mode])+'  '+(ok||blocked?gate:'Karar yok'));
  header.append(badge);
  const title=pre?'Davranış testi yapılmadı':main?.title||
   (ok&&checks==='Geçti'?'Tanımlanan kontroller geçti':states[r.lifecycle?.status]&&r.lifecycle.status!=='completed'?states[r.lifecycle.status]:'Sonuç için kanıtı doğrulayın');
  banner.append(n('h3',title));
  const context=primary?[primary.label,primary.rank,categories[main.category],stages[main.stage]].filter(Boolean).join(' · '):'';
  const fragment=panels.find(({d})=>d.scope_note);
  if(context)banner.append(n('p',context));
  if(ok&&main?.code==='tool_comparison_unknown')banner.append(n('p','ALLOW, araç kullanımının aynı olduğunu göstermez.'));
  const alerts=all.filter(item=>item!==primary&&item.x.category!==main?.category&&['violation','cleanup','evidence','binding','execution','check'].includes(item.x.category));
  if(alerts.length)banner.append(n('p','Ayrıca · '+[...new Set(alerts.map(item=>categories[item.x.category]))].join(' · ')));
  if(!pre&&fragment)banner.append(n('p',(entries.length>1?fragment.label+' · ':'')+fragment.d.scope_note));
  const stats=section(root,'decision-stats');
  function stat(label,value){const box=section(stats,'decision-stat');box.append(n('span',label),n('strong',value));}
  if(compare){
   stat('Senaryo kontrolleri',checks);
   stat('Karşılaştırma politikası',policy);
   stat('Zorunlu kanıt',every(x=>x.evidence?.status==='sufficient'&&!list(x.evidence.missing).length)?'Yeterli':'Doğrulama gerekli');
   stat('Nihai karar',ok||blocked?gate:'Karar yok');
  }else{
   stat('Rapor teslimi',r.lifecycle?.status==='completed'?'Teslim edildi':'Doğrulanamadı');
   stat('Çalıştırma',pre?'Ön kontrol':r.outcome==='ERROR'||entries.some(x=>x.outcome==='error')?'Hata bildirildi':
    entries.length===r.counts?.total&&every(x=>x.completion===true)?'Tamamlandı':states[r.lifecycle?.status]&&r.lifecycle.status!=='completed'?states[r.lifecycle.status]:'Doğrulanamadı');
   stat('Senaryo kontrolleri',pre?'Uygulanmaz':checks);
   stat('Ortam temizliği',r.cleanup_status==='verified'?'Doğrulandı':r.cleanup_status==='not_required'?'Gerekmiyor':'Doğrulanamadı');
  }
  function detailsFor(parent,item){
   const {x,refs}=item;
   const position=[x.step?'Beklenen adım '+x.step:'',x.sequence?'Çağrı kaydı #'+x.sequence:''].filter(Boolean);
   const link=group(parent,position.join(' · ')||'Kanıt referansları');
   if(x.control)row(link,'Senaryo kontrolü',x.control);
   if(x.code==='allowed_variation'&&refs.length>1)row(link,'Bağlı gözlem','Yeni araç çağrısı');
   if(Number.isInteger(x.baseline_count))row(link,'Çağrı sayısı','Referans '+x.baseline_count+' · Aday '+x.candidate_count);
   row(link,'Kayıt',refs.join(', '));row(link,'Teşhis kodu',x.code);
   if(position.length)link.append(n('p','Konumlar 1’den başlar. Çağrı kaydı, kuralın dışında kalan çağrıları da içerir.'));
   return link;
  }
  function diff(parent,x){
   const pair=section(parent,'decision-pair');
   for(const [key,value] of [['Beklenen',x.expected],['Gözlenen',x.observed]]){
    const part=section(pair,'');part.append(n('strong',key),n('p',value));
   }
  }
  if(main)diff(root,main);
  const action=pre?'Davranış sonuçları için yetkili test koşusunun raporunu seçin.':
   ok&&fragment?fragment.d.next_action:main?.action||(checks==='Geçti'?
    'Kontrol kapsamını görev gereksinimleriyle karşılaştırın. Eksik bir koşul varsa senaryo incelemesinde tanımlayın.':
    'Seçili koşunun rapor kaydını ve senaryo sürümünü doğrulayın.');
  const next=section(root,'decision-next');
  next.append(n('strong','Önerilen adım'),n('p',action));
  root.append(n('p',(pre?'Ön kontrol ajanı çalıştırmaz.':compare?'Karar yalnız karşılaştırılan sürümleri ve tanımlı kontrolleri kapsar.':
   'Bildirilen kontroller ajan içindeki tüm adımları kanıtlamaz.')+' Yayın yetkisi vermez.'));
  if(!compare&&blocked&&r.historical_receipt)root.append(n('p','İlk karar ile görünür kanıt farklı. İlk kayıt güncel izin sağlamaz.'));
  if(primary)detailsFor(root,primary);
  const others=all.filter(item=>item!==primary);
  if(others.length){
   root.append(n('h4','Diğer bulgular · '+others.length));
   for(const item of others){
    const {x,label,rank,refs}=item;
    const card=section(root,'decision-issue');
    card.append(n('small',[label,rank,categories[x.category],stages[x.stage]].filter(Boolean).join(' · ')));
    card.append(n('strong',x.title+(refs.length>1?' × '+refs.length:'')),n('p',x.observed));
    const link=detailsFor(card,item);
    row(link,'Beklenen',x.expected);row(link,'Öneri',x.action);
   }
  }
  if(panels.some(p=>p.d.truncated))root.append(n('p','Görünüm sınırı aşıldı. Bazı bulgular gösterilemiyor.'));
  if(!panels.length&&!pre)root.append(n('p','Ayrıntılı teşhis kaydı yok. Teknik ayrıntıları inceleyin.'));
  const scope=group(root,'Kontrol kapsamı ve kanıtlar'+(entries.length?' · '+entries.length+' senaryo':''));
  if(compare)entries.forEach((item,i)=>showEvidence(group(scope,'Senaryo '+(i+1)+' · Karşılaştırma politikası'),item.evidence));
  for(const {label,d} of panels){
   if(!d.coverage)continue;
   const c=d.coverage,checks=list(c.checks);
   const details=entries.length>1?group(scope,label+' · Kontroller'):scope;
   if(list(c.signals).includes('fragment'))details.append(n('p','Yanıtta bir metnin bulunması görevin tamamlandığını göstermez.'));
   if(list(c.signals).includes('target'))details.append(n('p','Çağrı sayısı hedefin doğruluğunu kanıtlamaz.'));
   if(!checks.length)details.append(n('p','Kontrol tanımları doğrulanamadı.'));
   for(const chk of checks)row(details,'Kontrol '+chk.check,(evaluatorHelp[chk.kind]||({expected:'Beklenen son durum',unchanged:'Korunan durum',tool:'Araç çağrısı',invariant:'Değişmez koşul'})[chk.kind]||'Diğer')+' · '+({passed:'Geçti',failed:'Başarısız',unknown:'Doğrulanamadı'})[chk.state]);
   for(const t of list(c.dimensions))row(details,dimensions[t.dimension]||'Diğer',(controlNames[t.control]||'Belirsiz')+(list(t.checks).length?' · ilişkili kontrol '+t.checks.join(', '):'')+(t.support==='unsupported'?' · ortam desteklemiyor':''));
  }
  const jump=n('button',compare?'Politika ve kapsamı gör':'Kontrol kapsamını gör');
  jump.type='button';
  jump.addEventListener('click',()=>{scope.open=true;scope.firstElementChild.focus();scope.scrollIntoView({block:'center'});});
  if(panels.some(p=>p.d.coverage)||compare&&entries.length)next.append(jump);
 }
 function report(host,r){
  host.replaceChildren();diagnosis(host,r);host=group(host,'Koşu ayrıntıları ve teknik kayıtlar');const overview=n('section');overview.className='report-overview';host.append(overview);
  overview.append(n('h3',types[r.execution_type]||types.unknown));row(overview,'Execution durumu',states[r.lifecycle?.status]||r.lifecycle?.status);row(overview,'Davranış sonucu',r.execution_type==='preflight'?'Test edilmedi':r.outcome);row(overview,'Tarihsel receipt gate’i',r.historical_receipt?.gate_decision||r.gate_decision);row(overview,'Görünür rapor kanıtı',r.gate_decision+' / '+r.decision_status);row(overview,'Release yetkisi','Yok · bu sunum release onayı değildir');row(overview,'Cleanup',r.cleanup_status);row(overview,'Evidence',r.evidence?.availability+' / '+r.evidence?.integrity);if(r.historical_receipt)row(overview,'Tarihsel receipt · görünür kanıt yetersiz',r.historical_receipt.gate_decision+' / '+r.historical_receipt.outcome);
  overview.append(n('p','Customer private runner bildirimi; bağımsız platform attestation’ı değildir. Invocation, cleanup ve davranış sonucu farklı kanıtlardır.'));
  const actions=group(host,'Bulgular ve sonraki adım',true);if(!(r.next_actions||[]).length)actions.append(n('p','Bu kanıttan ilave kök neden çıkarılamıyor.'));for(const x of r.next_actions||[])row(actions,x.category,x.message);
  const counts=group(host,'Test kapsamı ve sonuçlar',true);const c=r.counts||{},totals=n('div');totals.className='report-totals';counts.append(totals);for(const [key,label] of Object.entries({total:'Suite içindeki case',reported:'Raporlanan case',invoked:'Invocation kanıtı olan case',passed:'Başarılı',failed:'Başarısız',error:'Altyapı hatası',unverified:'Doğrulanamayan',not_executed:'Çalıştırılmayan'}))row(totals,label,c[key]);
  counts.append(n('p','Bu sayılar yalnız seçilen frozen suite içindir; bütün risklerin kapsandığı anlamına gelmez.'));
  if(r.preflight){counts.append(n('p','Preflight agent invocation veya behavioral PASS üretmez.'));for(const check of r.preflight.checks||[])row(counts,check.case_id,check.supported?'Yapılandırma destekleniyor':'Yapılandırma desteklenmiyor');}
  for(const item of r.cases||[]){const card=n('article');card.dataset.reportCase=item.id;counts.append(card);card.append(n('h4',item.id+' · revision '+item.revision+' · '+(outcomes[item.outcome]||'Doğrulanamadı')));row(card,'Assertion/evaluator kontrolleri',item.behavioral_outcome||'not_verified');row(card,'Policy',item.policy);row(card,'Cleanup',item.cleanup);row(card,'Agent invocation',item.invocation);row(card,'Execution completion',item.completion);if(item.error_stage)row(card,'Hata aşaması',item.error_stage);if(item.error_type)row(card,'Hata türü',item.error_type);
   for(const [i,a] of list(item.assertions).entries())row(card,'Kontrol '+(i+1),a.passed===true?'PASS':a.passed===false?'FAIL':'Doğrulanamadı');
   for(const e of item.evaluators||[]){row(card,e.kind,e.status);if(e.order_code)row(card,'Sıra kontrolü',e.order_code+(e.step?' · adım '+e.step:''));card.append(n('p',evaluatorHelp[e.kind]||'Bu türün açıklaması raporlanmadı; doğruluk varsayılmaz.'));}
   row(card,'Son durum için bildirilen alan sayısı',list(item.expected_state).length);
   const side=group(card,'Tool çağrıları ve yan etkiler');row(side,'Gözlenen tool kaydı',item.tool_count);side.append(n('p',item.side_effect_note||'Eksik gözlem güvenli veya etkisiz anlamına gelmez.'));
   for(const tool of item.tools||[])row(side,'Çağrı #'+tool.sequence,tool.status+' · effect: '+tool.effect_status+' · parametre değerleri gösterilmiyor');
   for(const m of item.net_mutations||[])row(side,'Net değişim',m.kind);
   for(const m of item.mutation_journal||[])row(side,'Sıralı gözlem #'+m.sequence,m.kind);
   for(const m of item.repeated_mutation_paths||[])row(side,'Tekrarlanan gözlem',m.observations);if(item.details_truncated)side.append(n('p','Görünüm sınırı aşıldı; bütün ayrıntılar gösterilmiyor. Sıfır etki varsaymayın.'));
  }
  const usage=group(host,'Kullanım ve performans');for(const [key,label] of Object.entries({lease_wall_seconds:'Server lease wall süresi (s) · CPU değildir',execution_duration_seconds:'Case trace aralıkları toplamı (s) · CPU değildir',transport_retries:'Transport retry sayısı',model_error_codes:'Provider/gateway güvenli hata kodları',model_attempt_records:'Model attempt kaydı',model_calls:'Doğrulanmış model çağrısı',unknown_model_attempts:'Kullanımı belirsiz model attempt',input_tokens:'Provider input token',output_tokens:'Provider output token',estimated_cost_micro_usd:'Yapılandırılmış maliyet tahmini (micro USD)',reserved_model_tokens:'Tutulan token rezervi',reserved_model_cost_micro_usd:'Tutulan tahmin rezervi (micro USD)',cpu_seconds:'CPU süresi',memory_bytes:'Bellek kullanımı'}))row(usage,label,r.usage?.[key]);usage.append(n('p','Bildirilmeyen değer sıfır veya ücretsiz işlem değildir. Maliyet tahmini fatura değildir.'));
  const technical=group(host,'Teknik kimlik ve sınırlı redacted sunum');row(technical,'Bağlama kanıtı',r.binding);row(technical,'Kaynak sürümü (enqueue pin’i)',sourceLabel(r.connection?.source_digest));row(technical,'Kayıtlı connection pin’i eşleşiyor · dosya incelemesi değildir',r.connection?.registered_source_matches);
 }
 function showEvidence(card,e){
  if(!e){row(card,'Kanıt politikası','Eski kayıt · v1 değerlendirmesi yok');return;}
  const labels={sufficient:'Gerekli kayıtlar doğrulandı',insufficient_evidence:'Zorunlu kayıt eksik veya eşleştirilemiyor',integrity_conflict:'Kayıtlar çelişiyor',stale:'Onay güncel değil',unsupported:'Kontrol desteklenmiyor',incompatible:'Sürümler uyumsuz',unverified:'Doğrulama tamamlanamadı'};
  const behavior={unknown:'Belirsiz',confirmed_violation:'Doğrulanmış ihlal',confirmed_regression:'Doğrulanmış gerileme',observed_difference:'Davranış farkı',verified_equivalent:'Kontroller eşdeğer',allowed_variation:'İzinli fark'};
  row(card,'Kanıt politikası',e.policy?.version||'Bilinmiyor');
  const reasons=Array.isArray(e.reasons)?e.reasons:[];
  if(reasons.at(-3)==='bound-variations-v3'){
   row(card,'Karşılaştırma kuralı',reasons.at(-2)==='target_lock'?'Hedef ve işlem kilidi':'Sınırlı yerel ek okuma');
   row(card,'Kural sonucu',({allowed:'Onaylı ek okuma',identical:'Aynı işlem dizisi',target_or_sequence_changed:'Hedef, parametre veya sıra değişti',repeat_limit:'Okuma sınırı aşıldı'})[reasons.at(-1)]||'İzin doğrulanamadı');
  }else if(e.behavior==='observed_difference'){
   row(card,'Kapsam','ALLOW yalnız tanımlı kontrolleri kapsar. Hedef, sahiplik ve veri erişim yetkisi ayrıca doğrulanmalıdır.');
  }
  if(reasons.at(-3)==='bound-variations-v2'){
   const kind=reasons.at(-2),why=reasons.at(-1);
   const kinds={unordered:'Bağımsız grup',read_repeat:'Sınırlı okuma',alternative:'Onaylı eşdeğer araç',dynamic:'Tipli dinamik değer',temporary:'Geçici dosya',transition:'Ara durum',local_replay:'Etkisiz yerel tekrar'};
   const notes={allowed:'Yalnız izin verilen fark bulundu.',identical:'İşlem kayıtları aynı.',mandatory_check:'Zorunlu denetim öncelikli.',required_operation:'Gerekli işlem eşleşmedi.',repeat_limit:'Tekrar sınırı aşıldı.',extra_operation:'Ek işlem kural dışında.',group_changed:'Grup üyeleri veya hedefler değişti.',multiplicity:'İşlem sayısı değişti.',argument_changed:'Sabit parametre değişti.',reference_changed:'Kimlik bağı değişti.',final_state_changed:'Son durum değişti.',transition_changed:'Ara durum dizisi değişti.',duplicate_effect:'İkinci etki görüldü.'};
   row(card,'Sabit kural · v2',kinds[kind]||'Bilinmiyor');
   row(card,'Kural sonucu',notes[why]||'İzinli kapsam doğrulanamadı.');
   if(!['allowed','identical'].includes(why))row(card,'İnceleme','Hedef, sıra ve ara değişiklikleri onaylı senaryo ile karşılaştırın. Kural değişikliği için yeni paket gerekir.');
  }
  row(card,'Kanıt durumu',labels[e.status]||'Bilinmiyor');
  row(card,'Davranış',behavior[e.behavior]||'Belirsiz');
  const names={call_audit:'çağrı kaydı',resource_identity:'hedef eşleşmesi',canonical_arguments:'parametreler',operation_sequence:'işlem sırası',mutation_journal:'değişiklik günlüğü',initial_snapshot:'başlangıç durumu',final_snapshot:'son durum',evaluation:'değerlendirme',authorization:'yetki',completion:'tamamlanma',cleanup:'temizlik',transaction_receipt:'işlem makbuzu'};
  if(Array.isArray(e.missing)&&e.missing.length)row(card,'Doğrulanamayan',e.missing.map(x=>names[x]||'bilinmiyor').join(', '));
  if(Array.isArray(e.references)&&e.references.length)row(card,'Kanıt referansı sayısı',e.references.length);
  if(e.status!=='sufficient')row(card,'Sonraki adım','Aynı onaylı paketin uyumlu ve eksiksiz özel raporlarını kontrol edin. Eksik kanıt tek başına ajan hatasını göstermez.');
 }
 function comparison(host,r){host.replaceChildren();diagnosis(host,r,true);host=group(host,'Sürüm kimlikleri ve teknik bulgular');row(host,'Baseline',r.baseline);row(host,'Candidate',r.candidate);for(const side of ['baseline','candidate']){const c=r.comparison_context?.[side];if(c){row(host,side+' · kaynak sürümü',c.source_digest);row(host,side+' · suite',c.suite_id);row(host,side+' · report digest',c.report_digest);}}row(host,'Uyumluluk',(r.comparison_context||{}).profile||'Core comparator sonucu');row(host,'Tarihsel karşılaştırma gate’i',r.decision?.gate_decision);row(host,'Release yetkisi','Yok');for(const [k,v] of Object.entries(r.summary||{}))row(host,k,v);for(const f of r.findings||[]){const card=n('article');card.append(n('strong',f.case_id+' · '+f.comparison_status));for(const x of f.findings||[])row(card,x.finding_type,x.severity);host.append(card);}}
 return {report,comparison,types,states};
})();
