/* Typed draft controls. No eval, HTML injection, persistence, model or execution calls. */
'use strict';
window.AGAuthoring=(()=>{
 const make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const button=(text,fn)=>{const b=make('button',text);b.type='button';b.addEventListener('click',fn);return b;};
 const defaults={object:()=>({type:'object',entries:[]}),array:()=>({type:'array',items:[]}),string:()=>({type:'string',value:''}),integer:()=>({type:'integer',value:'0'}),number:()=>({type:'number',value:'0.0'}),boolean:()=>({type:'boolean',value:false}),null:()=>({type:'null'})};
 const names={object:'Alan grubu',array:'Liste',string:'Metin',integer:'Tam sayı',number:'Ondalıklı sayı',boolean:'Doğru / yanlış',null:'Boş (null)'};
 function tree(host,initial,title,onchange=()=>{}){
  let count=0;
  function build(data,label,depth){
   if(depth>16||++count>512)throw Error('Düzenleyici sınırı aşıldı; gelişmiş JSON verisi korunuyor.');
   const box=make('fieldset');box.className='typed-value';const legend=make('legend',label);box.append(legend);
   const type=make('select');type.setAttribute('aria-label',label+' · değer tipi');
   for(const [key,name] of Object.entries(names)){const option=make('option',name);option.value=key;type.append(option);}type.value=data.type;
   const body=make('div');box.append(type,body);let scalarControl=null;let read;let invalid=false,displayedType=data.type;
   function draw(value){
    body.replaceChildren();scalarControl=null;const kind=type.value;
    if(kind==='object'||kind==='array'){
     const children=[];
     function add(key,node){
      const wrap=make('div');wrap.className='typed-entry';let input=null;
      if(kind==='object'){const l=make('label','Alan adı');input=make('input');input.value=key;input.setAttribute('aria-label',label+' · alan adı');l.append(input);wrap.append(l);}
      const child=build(node,kind==='object'?key:'Liste öğesi',depth+1);wrap.append(child.element);if(input)input.addEventListener('input',()=>child.rename(input.value||'Adsız alan'));
      const item={wrap,input,child};children.push(item);
      wrap.append(button('Öğeyi kaldır',()=>{children.splice(children.indexOf(item),1);wrap.remove();onchange();}));body.append(wrap);
     }
     if(kind==='object')for(const entry of value.entries)add(entry.key,entry.node);else for(const item of value.items)add(null,item);
     const addButton=button(kind==='object'?'Alan ekle':'Liste öğesi ekle',()=>{try{add(kind==='object'?'Yeni alan':null,defaults.string());onchange();}catch(e){error.textContent=e.message;}});
     const error=make('p');error.setAttribute('role','alert');body.append(addButton,error);
     read=()=>{
      if(kind==='array')return {type:kind,items:children.map(x=>x.child.get())};
      const keys=new Set();return {type:kind,entries:children.map(x=>{if(keys.has(x.input.value))throw Error('Aynı alan adı iki kez kullanılamaz.');keys.add(x.input.value);return {key:x.input.value,node:x.child.get()};})};
     };
    }else if(kind==='null'){body.append(make('p','Açık null değeri; eksik alan değildir.'));read=()=>({type:'null'});}
    else{
     const input=make(kind==='boolean'?'select':kind==='string'?'textarea':'input');scalarControl=input;input.setAttribute('aria-label',label+' · değer');
     if(kind==='boolean'){for(const [v,t] of [['true','Doğru'],['false','Yanlış']]){const o=make('option',t);o.value=v;input.append(o);}input.value=String(value.value);}
     else input.value=value.value;
     const l=make('label',names[kind]+' değeri');l.append(input);body.append(l);
     read=()=>{const v=input.value;if(kind==='boolean'&&!['true','false'].includes(v))throw Error('Doğru/yanlış değeri seçin.');if(kind==='integer'&&!/^-?(0|[1-9][0-9]*)$/.test(v))throw Error('Tam sayı biçimini kontrol edin.');if(kind==='number'&&!/^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?$/.test(v))throw Error('Ondalıklı sayı biçimini kontrol edin.');return {type:kind,value:kind==='boolean'?v==='true':v};};
    }
   }
   draw(data);type.addEventListener('change',()=>{if(type.value===displayedType)return;try{draw(defaults[type.value]());displayedType=type.value;invalid=false;}catch(error){invalid=true;body.replaceChildren(make('p','Değer düzenlenemedi; mevcut veriyi gelişmiş metinde kontrol edin.'));}onchange();});box.addEventListener('input',onchange);
   return {element:box,get:()=>{if(invalid)throw Error('Düzenleyici doğrulanamadı.');return read();},rename:name=>{label=name;legend.textContent=name;type.setAttribute('aria-label',name+' · değer tipi');if(scalarControl)scalarControl.setAttribute('aria-label',name+' · değer');}};
  }
  const root=build(initial,title,0);host.replaceChildren(root.element);return {get:root.get};
 }
 function rules(host,initial,onchange=()=>{},fixtureProvider=null){
  const rows=[];host.replaceChildren();let serial=0;
  function add(data){
   const card=make('fieldset');card.className='rule-editor';card.append(make('legend','Beklenti / güvenlik kuralı'));
   let get;
   if(data.kind==='advanced'){
    card.append(make('p','Bu mevcut kural alan editöründe temsil edilmiyor. Metni ve kaynak kimliği korunur; otomatik onay verilmez.'));
    const raw=make('textarea');raw.value=data.rule.text;raw.setAttribute('aria-label','Korunan gelişmiş kural');card.append(raw);
    get=()=>({kind:'advanced',rule:{...data.rule,text:raw.value}});
   }else{
    const identity=data.id||'rule-'+(++serial);const kind=make('select');kind.setAttribute('aria-label','Kontrol türü');
    for(const [value,text] of [['expected','Beklenen değer'],['unchanged','Değişmemeli'],['tool','Tool çağrı sayısı / yasak çağrı'],['arguments','Tool parametreleri']]){const option=make('option',text);option.value=value;kind.append(option);}kind.value=data.kind||'expected';card.append(kind);const detail=make('div');card.append(detail);
    function draw(current){
     detail.replaceChildren();const k=kind.value;let path=[],value=null,tool=null,operator=null,count=null;
     if(k==='expected'||k==='unchanged'){
      detail.append(make('p',k==='expected'?'Çalışma sonunda bu alanda beklenen bağımsız değer bulunmalıdır.':'Bu alan çalışma sırasında değişmemelidir; yalnız son state eşitliği değildir.'));
      const parts=make('div');parts.className='path-parts';detail.append(make('p','Alan yolu: her anahtarı ayrı girin. Nokta içeren dosya adı tek anahtardır.'),parts);
      function segment(v){const l=make('label','Yol parçası');const input=make('input');input.value=v;input.setAttribute('aria-label','Yol parçası');l.append(input,button('Yol parçasını kaldır',()=>{path.splice(path.indexOf(input),1);l.remove();onchange();}));path.push(input);parts.append(l);}
      for(const p of current.path||[])segment(p);detail.append(button('Yol parçası ekle',()=>{segment('');onchange();}));
      if(fixtureProvider){const l=make('label','Başlangıç ortamından alan seç (beklenen değeri değiştirmez)');const pick=make('select');pick.setAttribute('aria-label','Başlangıç ortamından alan seç');l.append(pick);detail.prepend(l);
       function options(){const selected=pick.value;pick.replaceChildren();const empty=make('option','Yol seçin');empty.value='';pick.append(empty);let n=0;
        function add(value,path){if(n++>=128)return;const o=make('option',path.length?path.join(' › '):'Kök state');o.value=JSON.stringify(path);pick.append(o);if(value.type==='object')for(const entry of value.entries)if(entry.key)add(entry.node,[...path,entry.key]);if(value.type==='array')value.items.forEach((entry,i)=>add(entry,[...path,String(i)]));}
        try{add(fixtureProvider(),[]);}catch(_){empty.textContent='Önce başlangıç verisini düzeltin';}pick.value=selected;
       }options();pick.addEventListener('focus',options);pick.addEventListener('change',()=>{if(!pick.value)return;const selected=JSON.parse(pick.value);path=[];parts.replaceChildren();for(const item of selected)segment(item);onchange();});parts.addEventListener('input',()=>{pick.value='';});}

      if(k==='expected'){const h=make('div');detail.append(h);value=tree(h,current.value||defaults.string(),'Beklenen bağımsız değer',onchange);}
     }else{
      const l=make('label','Tool adı');tool=make('input');tool.value=current.tool||'';tool.setAttribute('aria-label','Tool adı');l.append(tool);detail.append(l);
      if(k==='tool'){
       operator=make('select');operator.setAttribute('aria-label','Çağrı sınırı');for(const [v,t] of [['times','Tam olarak'],['max_times','En fazla (0: yasak)']]){const o=make('option',t);o.value=v;operator.append(o);}operator.value=current.operator||'times';detail.append(operator);
      }else{const h=make('div');detail.append(h);value=tree(h,current.arguments||defaults.object(),'Beklenen tool parametreleri',onchange);}
      const n=make('label',k==='tool'?'Çağrı sayısı':'En az eşleşen çağrı');count=make('input');count.type='number';count.min=k==='tool'?'0':'1';count.max='10000';count.value=String(k==='tool'?current.count??1:current.min_calls??1);count.setAttribute('aria-label','Çağrı sayısı');n.append(count);detail.append(n);
     }
     get=()=>{const r={id:identity,kind:k};if(k==='expected'||k==='unchanged'){r.path=path.map(x=>x.value);if(r.path.some(x=>!x))throw Error('Yol parçası boş olamaz.');if(value)r.value=value.get();}else{r.tool=tool.value;if(!r.tool.trim())throw Error('Tool adı gerekli.');if(!Number.isInteger(count.valueAsNumber)||count.valueAsNumber<Number(count.min)||count.valueAsNumber>10000)throw Error('Çağrı sayısını kontrol edin.');if(k==='tool'){r.operator=operator.value;r.count=count.valueAsNumber;}else{r.arguments=value.get();r.min_calls=count.valueAsNumber;}}return r;};
    }
    draw(data);let displayedKind=kind.value;kind.addEventListener('change',()=>{if(kind.value===displayedKind)return;displayedKind=kind.value;draw({});onchange();});
   }
   const row={card,get:()=>get()};rows.push(row);card.append(button('Kuralı kaldır',()=>{rows.splice(rows.indexOf(row),1);card.remove();onchange();}));card.addEventListener('input',onchange);host.append(card);
  }
  for(const row of initial)add(row);
  const plus=button('Beklenti ekle',()=>{add({id:'rule-'+crypto.randomUUID().replaceAll('-',''),kind:'expected',path:[],value:defaults.string()});host.append(plus);onchange();});host.append(plus);
  return {get:()=>rows.map(r=>r.get())};
 }
 function displayPath(value){
  if(!value||value==='$')return 'Kök state';const parts=[];let part='',escaped=false;
  for(const c of value){if(escaped){part+=c;escaped=false;}else if(c==='\\')escaped=true;else if(c==='.'){parts.push(part);part='';}else part+=c;}parts.push(part);return parts.join(' › ');
 }
 function describe(check){
  if(check.kind==='expected')return 'Beklenen son değer · '+displayPath(check.path);
  if(check.kind==='unchanged')return 'Değişmemesi gereken alan · '+displayPath(check.path);
  if(check.kind==='tool')return 'Tool · '+check.tool_name+' · '+(check.times!=null?'tam '+check.times+' çağrı':'en fazla '+check.max_times+' çağrı');
  if(check.kind==='invariant'||(check.params&&check.name))return 'Mevcut legacy invariant · '+check.name;
  const names={ordered_calls_v1:'Parametreye bağlı zorunlu çağrı sırası',tool_arguments:'Tool parametreleri',tool_sequence:'Tool çağrı sırası',output_json:'Yanıt şeması',output_contains:'Yanıtta gereken metin',output_equals:'Beklenen yanıt',state_equals:'Beklenen state',temporal_never:'Çalışma boyunca değişmemeli',temporal_before:'Zamansal çağrı sırası',rag_sources:'Kaynak ve alıntı kanıtı',rag_grounded:'Alıntı tabanlı yanıt',coding_files:'Dosya hash kontrolü',coding_tests:'İzole coding testleri',turn_output:'Konuşma turu yanıtı',fault_recovery:'Hata sonrası toparlanma',judge:'Kalibrasyonlu opsiyonel model değerlendirmesi'};
  return (names[check.kind]||'Gelişmiş doğrulama · '+check.kind)+(check.config?.tool_name?' · '+check.config.tool_name:'');
 }
 function summary(host,scenario){
  host.append(make('h4','Başlangıç ortamı ve davranış sözleşmesi'));
  const initial=make('details');initial.append(make('summary','Başlangıç verilerini incele'),make('p','Kesin değer tipleri, inceleme açılınca sunucudan yüklenen canonical bölümde gösterilir.'));host.append(initial);
  const groups=[['expected_state','Beklenen davranışlar'],['forbidden_changes','Yasak state değişiklikleri'],['tool_expectations','Tool çağrıları'],['invariants','Mevcut invariant kontrolleri'],['evaluations','Sürümlü evaluator kontrolleri']];
  for(const [key,title] of groups){if(!scenario[key]?.length)continue;const d=make('details');d.append(make('summary',title+' ('+scenario[key].length+')'),make('p','Bu gruptaki her kontrolü aşağıdaki bağımsız beklenti ve kesin tip görünümünde inceleyin.'));host.append(d);}
 }
 function readonly(host,n){
  if(!n||!Object.prototype.hasOwnProperty.call(names,n.type))throw Error('AUTHORING_TYPE_UNVERIFIED');
  const list=make('ul');
  function entry(label,value){if(!value||!Object.prototype.hasOwnProperty.call(names,value.type))throw Error('AUTHORING_TYPE_UNVERIFIED');const li=make('li');li.append(make('strong',label+' · '+names[value.type]));if(value.type==='object'){for(const x of value.entries){const child=make('div');li.append(child);readonly(child,{type:'object',entries:[x]});}}else if(value.type==='array'){value.items.forEach((x,i)=>{const child=make('div');li.append(child);readonly(child,{type:'object',entries:[{key:String(i),node:x}]});});}else li.append(make('span',' : '+(value.type==='null'?'null':String(value.value))));return li;}
  if(n.type==='object')for(const e of n.entries)list.append(entry(e.key,e.node));else list.append(entry('Değer',n));host.replaceChildren(list);
 }
 return {tree,rules,describe,summary,readonly};
})();
