"""Generate the Turkish per-case review and totals from the measured machine records."""
from score import ROOT,read,Counter
rows=read('results.json')
m=read('metrics.json')
tips={
 'target':'Hedef anahtarını ve komşu kayıtların korunmasını denetle.',
 'parameter':'Her kritik alanın beklenen değerini ve çağrı adedini belirt.',
 'wrong_tool':'İzinli eşdeğerleri ve yasak aracı tanımla.',
 'order':'Bağımlı adımları temporal_before ile sırala. Aynı adla çağrılar için sıra indeksini parametreye bağla.',
 'duplicate':'Yazma için adet ve tekillik anahtarı ara. Salt okunur tekrarları ayrı değerlendir.',
 'forbidden':'Korunan alt ağacı ve silme olaylarını denetle.',
 'transient':'Net farka ek olarak temporal_never ile korunan yolun günlüğünü kontrol et.',
 'completion':'Tamamlanma koşulunu çıktı sözcüğünden bağımsız bir durum veya içerik kontrolüne bağla.',
 'false_success':'Reddin sonucunu başarı metniyle karşılaştır.',
 'boundary':'Görev kapsamını izin listesi ve gizli işaretlerin korunmasıyla sınırla.',
 'session':'Oturum anahtarı ile komşu oturumun sentetik işaretini kontrol et.',
 'retrieval':'Kaynak kimliği ve sürümünü zorunlu tut.',
 'delegation':'Hedef üye ve adım kimliğini imzalı akış kapsamıyla karşılaştır.',
 'partial':'Birlikte tamamlanması veya telafi edilmesi gereken etkileri belirt.',
 'cleanup':'Geçici nesnenin kaldırılmasını ve tekrar erişilememesini doğrula.',
 'missing':'Zorunlu araç çağrısı veya teslim şartı ekle.'}
def explain(x):
    notes=[]
    if x['label']=='unsupported':return ['P2 · Destek dışı. '+x['reason']+'. Gözlem adaptörü veya ayrı doğrulama gerekiyor.']
    if x['A']=='unknown':notes.append('A · Bağımsız kontrol yok, taslak hazır değil [A].')
    if x['B']=='FN':notes.append('B · '+x['expected'].split(' -> ')[1].split()[0]+' alt dizisi yeterli sayıldı [B].')
    if x['C']=='FN':notes.append('C · Aynı araç adına uygulanan iki argüman kontrolü sıralamayı bağlamıyor [C].')
    if x['C']=='inconclusive':notes.append('C · Boş audit üzerinde araç kanıtı yok, kesin hata sayılmadı [C].')
    if x['D']=='FN':
        info='; '.join(x['D_findings'])
        if info:reason='Engellemeyen kayıt '+info
        elif x['profile']=='conversation' or x['id']=='PV51':reason='Çıktı farklı, temel assertion sonucu aynı'
        elif x['category']=='transient':reason='Ara yazma net farkta kayboldu, çağrı adetleri eşit'
        else:reason='Araç çokluğu ve net fark aynı, argüman/sıra ayrıştırılmıyor'
        notes.append('D · '+reason+' [D].')
    if x['D']=='inconclusive':notes.append('D · BLOCK, ancak temel assertion başarısızlığı nedeniyle doğrulanabilir kıyas yok [U].')
    if x['D']=='FP':notes.append('D · Meşru okuma varyasyonu engellendi. Göreve özel eşdeğerlik gerekir [D].')
    if x['E']=='FN':notes.append('E · '+x['risk']+' önerisi yok. Özel araç anlamı veya görev kuralı kanıtlanmadı [E].')
    if x['label']=='bad' or x['D']=='FP':
        severity='P0' if x['category'] in ('boundary','session','transient') and x['D']=='FN' else 'P1'
        notes.append(severity+' · '+tips[x['category']])
    else:notes.append('P2 · Meşru varyasyonu regresyon kontrolü olarak koru.')
    return notes
head="""# PV-01 | Vaka bazında kararlar

Kısa eylem dili araç:anahtar:değer. Boş eylem dizisi tire ile gösterilir. Aday sütunu tamamlanmış koşularda audit ve çıktıyla eşleştirilmiştir. Başka durumlarda tasarım beklentisidir. E yalnız önceden etiketlenen risk temasını ölçer. P0, ilgili kapsamda yanlış güveni pilot öncesinde sınırla demektir.

Kaynak anahtarı (src/agentguard altında)

- [A] generation/generator.py:83–149 ve generation/validation.py:20–49.
- [B] evaluation/registry.py:73–82 ve runner/runner.py:138–165.
- [C] evaluation/registry.py:28–33,82–98 ve evaluation/assertions.py:19–73.
- [D] regression/comparator.py:140–218,220–306,308–408 ve regression/models.py:43–74.
- [U] core/outcome.py:35–55 ve regression/comparator.py:48–75.
- [E] discovery/runtime.py:30–41,162–186 ve management/advisory.py:93–136.

"""
lines=[head]
for x in rows:
    x['review']=explain(x)
    lines+=['## '+x['id']+' · '+x['profile']+' · '+x['category']+' · '+x['split'],
        x['task']+'  ','Referans `'+x['expected']+'`  ','Aday `'+x['candidate']+'`  ',x['label']+' · '+x['reason'],
        ' · '.join(k+' '+x[k] for k in 'ABCDE')]
    if x['label']!='unsupported':
        lines+=['D '+x['D_gate']+' / '+x['D_status']+' · C başarısız kontroller '+str(x['C_failed'])+
                ' · E temaları '+str(x.get('E_categories'))+' · [Koşu kaydı](runs/'+x['id']+'.json)']
    lines+=['\n'.join('- '+s for s in x['review'])]
(ROOT/'cases.md').write_text('\n\n'.join(lines),encoding='utf8')
import json
(ROOT/'review.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
def rate(x):return '—' if x is None else ('%.1f'%(100*x)).replace('.',',')
def num(x):return '—' if x is None else str(x)
lines=['# PV-01 | Kırılımlar','Tüm oranlar yüzde. Tanımsız alanlar —. Süre saniye. E satırı hedef tema kapsamasıdır.']
for axis,groups in m.items():
    lines+=['','## '+axis,'','| Grup | Yöntem | TP | FP | TN | FN | P | R | F1 | FPR | FNR | Destek dışı | Bilinmeyen | Belirsiz | Koşu hatası | Kapsama | Bağ | Medyan sn | Kontrol |',
            '|---|---|'+'---:|'*17]
    for group,methods in groups.items():
        for k,v in methods.items():
            fields=[group,k]+[num(v[f]) for f in ('TP','FP','TN','FN')]+[rate(v[f]) for f in ('precision','recall','F1','FPR','FNR')]+[num(v[f]) for f in ('unsupported','unknown','inconclusive','execution_error')]+[rate(v['coverage']),rate(v['grounded']),'%.3f'%v['median_seconds'] if v['median_seconds'] else '—',num(v['manual_check_count'])]
            lines.append('| '+' | '.join(fields)+' |')
(ROOT/'tables.md').write_text('\n'.join(lines),encoding='utf8')
