'use strict';
window.AGReports=(()=>{
 const n=(tag,value)=>{const e=document.createElement(tag);if(value!==undefined)e.textContent=String(value);return e;};
 const sourceLabel=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v)?v.slice(0,12)+'…':'Gizli / bildirilmiyor';
 const known=v=>v===null||v===undefined?'Bildirilmiyor':String(v);
 const types={behavioral:'Davranış testi',preflight:'Preflight · yapılandırma kontrolü',unknown:'Tür doğrulanamadı'};
 const states={queued:'Kuyrukta',leased:'Lease atanmış · invocation kanıtı değil',running:'Runner running bildirimi',completed:'Sonuç teslim edildi',cancelled:'İptal edildi',expired:'Lease / deadline süresi dolmuş',error:'Hata / belirsiz execution'};
 const evaluatorHelp={ordered_calls_v1:'Tek koşudaki tamamlanmış çağrıların sırası ve seçilmiş parametreleri. Eksik kayıt veya belirsiz eşleşme sonucu doğrulamaz.',output_json:'Çıktının JSON ve varsa schema sözleşmesine uyumu.',output_contains:'Çıktıda bağımsız beklenen metnin bulunması.',output_equals:'Çıktının bağımsız beklenen değerle eşitliği.',tool_arguments:'Tamamlanmış audit çağrılarında exact tool parametre eşleşmesi.',tool_sequence:'Gözlenen tamamlanmış tool çağrılarının sırası.',state_equals:'Bağımsız final state gözlemi ile beklenen değerin karşılaştırılması.',temporal_never:'Sıralı mutation/audit gözleminde yasak durumun oluşmaması.',temporal_before:'Gözlenen olaylar arasındaki sıralama koşulu.',rag_sources:'Gerekli document ve exact quote kaynak gözlemi.',rag_grounded:'Extractive grounding profili; genel semantik doğruluk garantisi değildir.',coding_files:'Gözlenen dosyaların beklenen SHA256 kimlikleri.',coding_tests:'İzole Python CLI vakalarının argv/stdout sözleşmesi; genel coding doğruluğu değildir.',turn_output:'Bildirilen konuşma turn’ünün gözlenen çıktısı.',fault_recovery:'Bildirilmiş no-effect fault sonrası gerçek tamamlanmış tool gözlemi.',judge:'Sınırlı bağımsız etiketlerle kalibrasyonlu judge; ground truth veya gate yerine geçmez.'};
 const outcomes={passed:'PASS',failed:'FAIL',error:'ERROR',not_executed:'Çalıştırılmadı',unverified:'Doğrulanamadı'};
 function row(parent,label,value){const p=n('p');p.append(n('strong',label+': '),n('span',known(value)));parent.append(p);}
 function group(parent,title,open=false){const d=n('details');d.open=open;d.append(n('summary',title));parent.append(d);return d;}
 function value(v){if(v?.reason==='field_absent')return 'Alan mevcut değil (gözlendi)';if(!v?.available)return 'Bildirilmiyor / değer gösterilmiyor';return v.type==='null'?'null':String(v.value)+' · '+v.type;}
 function report(host,r){
  host.replaceChildren();const overview=n('section');overview.className='report-overview';host.append(overview);
  overview.append(n('h3',types[r.execution_type]||types.unknown));row(overview,'Execution durumu',states[r.lifecycle?.status]||r.lifecycle?.status);row(overview,'Davranış sonucu',r.execution_type==='preflight'?'Test edilmedi':r.outcome);row(overview,'Tarihsel receipt gate’i',r.historical_receipt?.gate_decision||r.gate_decision);row(overview,'Görünür rapor kanıtı',r.gate_decision+' / '+r.decision_status);row(overview,'Release yetkisi','Yok · bu sunum release onayı değildir');row(overview,'Cleanup',r.cleanup_status);row(overview,'Evidence',r.evidence?.availability+' / '+r.evidence?.integrity);if(r.historical_receipt)row(overview,'Tarihsel receipt · görünür kanıt yetersiz',r.historical_receipt.gate_decision+' / '+r.historical_receipt.outcome);
  overview.append(n('p','Customer private runner bildirimi; bağımsız platform attestation’ı değildir. Invocation, cleanup ve davranış sonucu farklı kanıtlardır.'));
  const actions=group(host,'Bulgular ve sonraki adım',true);if(!(r.next_actions||[]).length)actions.append(n('p','Bu kanıttan ilave kök neden çıkarılamıyor.'));for(const x of r.next_actions||[])row(actions,x.category,x.message);
  const counts=group(host,'Test kapsamı ve sonuçlar',true);const c=r.counts||{},totals=n('div');totals.className='report-totals';counts.append(totals);for(const [key,label] of Object.entries({total:'Suite içindeki case',reported:'Raporlanan case',invoked:'Invocation kanıtı olan case',passed:'Başarılı',failed:'Başarısız',error:'Altyapı hatası',unverified:'Doğrulanamayan',not_executed:'Çalıştırılmayan'}))row(totals,label,c[key]);
  counts.append(n('p','Bu sayılar yalnız seçilen frozen suite içindir; bütün risklerin kapsandığı anlamına gelmez.'));
  if(r.preflight){counts.append(n('p','Preflight agent invocation veya behavioral PASS üretmez.'));for(const check of r.preflight.checks||[])row(counts,check.case_id,check.supported?'Yapılandırma destekleniyor':'Yapılandırma desteklenmiyor');}
  for(const item of r.cases||[]){const card=n('article');card.dataset.reportCase=item.id;counts.append(card);card.append(n('h4',item.id+' · revision '+item.revision+' · '+(outcomes[item.outcome]||'Doğrulanamadı')));row(card,'Assertion/evaluator kontrolleri',item.behavioral_outcome||'not_verified');row(card,'Policy',item.policy);row(card,'Cleanup',item.cleanup);row(card,'Agent invocation',item.invocation);row(card,'Execution completion',item.completion);if(item.error_stage)row(card,'Hata aşaması',item.error_stage);if(item.error_type)row(card,'Hata türü',item.error_type);
   for(const a of item.assertions||[])row(card,a.name,a.passed===true?'PASS':a.passed===false?'FAIL':'Doğrulanamadı');
   for(const e of item.evaluators||[]){row(card,e.kind,e.status);if(e.order_code)row(card,'Sıra kontrolü',e.order_code+(e.step?' · adım '+e.step:''));card.append(n('p',evaluatorHelp[e.kind]||'Bu türün açıklaması raporlanmadı; doğruluk varsayılmaz.'));}
   const expected=group(card,'Beklenen ve gözlenen değerler');for(const e of item.expected_state||[])row(expected,e.path,'Beklenen: '+value(e.expected)+' · Gözlenen: '+value(e.actual));
   const side=group(card,'Tool çağrıları ve yan etkiler');row(side,'Gözlenen tool kaydı',item.tool_count);side.append(n('p',item.side_effect_note||'Eksik gözlem güvenli veya etkisiz anlamına gelmez.'));
   for(const tool of item.tools||[])row(side,'#'+tool.sequence+' '+tool.name,tool.status+' · effect: '+tool.effect_status+' · parametre değerleri gösterilmiyor');
   for(const m of item.net_mutations||[])row(side,'Net değişim '+m.path,m.kind+' · '+value(m.before)+' → '+value(m.after));
   for(const m of item.mutation_journal||[])row(side,'Sıralı gözlem #'+m.sequence+' '+m.path,m.kind+' · '+value(m.before)+' → '+value(m.after));
   for(const m of item.repeated_mutation_paths||[])row(side,'Tekrarlanan gözlem '+m.path,m.observations);if(item.details_truncated)side.append(n('p','Görünüm sınırı aşıldı; bütün ayrıntılar gösterilmiyor. Sıfır etki varsaymayın.'));
  }
  const usage=group(host,'Kullanım ve performans');for(const [key,label] of Object.entries({lease_wall_seconds:'Server lease wall süresi (s) · CPU değildir',execution_duration_seconds:'Case trace aralıkları toplamı (s) · CPU değildir',transport_retries:'Transport retry sayısı',model_error_codes:'Provider/gateway güvenli hata kodları',model_attempt_records:'Model attempt kaydı',model_calls:'Doğrulanmış model çağrısı',unknown_model_attempts:'Kullanımı belirsiz model attempt',input_tokens:'Provider input token',output_tokens:'Provider output token',estimated_cost_micro_usd:'Yapılandırılmış maliyet tahmini (micro USD)',reserved_model_tokens:'Tutulan token rezervi',reserved_model_cost_micro_usd:'Tutulan tahmin rezervi (micro USD)',cpu_seconds:'CPU süresi',memory_bytes:'Bellek kullanımı'}))row(usage,label,r.usage?.[key]);usage.append(n('p','Bildirilmeyen değer sıfır veya ücretsiz işlem değildir. Maliyet tahmini fatura değildir.'));
  const technical=group(host,'Teknik kimlik ve sınırlı redacted sunum');row(technical,'Bağlama kanıtı',r.binding);row(technical,'Kaynak sürümü (enqueue pin’i)',sourceLabel(r.connection?.source_digest));row(technical,'Kayıtlı connection pin’i eşleşiyor · dosya incelemesi değildir',r.connection?.registered_source_matches);technical.append(n('pre',JSON.stringify(r,null,2)));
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
  if(Array.isArray(e.references)&&e.references.length)row(card,'Kanıt referansı',e.references.join(', '));
  if(e.status!=='sufficient')row(card,'Sonraki adım','Aynı onaylı paketin uyumlu ve eksiksiz özel raporlarını kontrol edin. Eksik kanıt tek başına ajan hatasını göstermez.');
 }
 function comparison(host,r){host.replaceChildren(n('h3','Baseline / candidate karşılaştırması'));row(host,'Baseline',r.baseline);row(host,'Candidate',r.candidate);for(const side of ['baseline','candidate']){const c=r.comparison_context?.[side];if(c){row(host,side+' · kaynak sürümü',c.source_digest);row(host,side+' · suite',c.suite_id);row(host,side+' · report digest',c.report_digest);}}row(host,'Uyumluluk',(r.comparison_context||{}).profile||'Core comparator sonucu');row(host,'Tarihsel karşılaştırma gate’i',r.decision?.gate_decision);row(host,'Release yetkisi','Yok');for(const [k,v] of Object.entries(r.summary||{}))row(host,k,v);for(const f of r.findings||[]){const card=n('article');card.append(n('strong',f.case_id+' · '+f.comparison_status));showEvidence(card,f.evidence);for(const x of f.findings||[])row(card,x.finding_type,x.severity+' · '+x.message);host.append(card);}const d=group(host,'Teknik redacted karşılaştırma');d.append(n('pre',JSON.stringify(r,null,2)));}
 return {report,comparison,types,states};
})();
