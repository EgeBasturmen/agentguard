# Teslim sırası ve açık kayıt sahipliği

[Ana karar](README.md) · [Geçmiş plan](../gap-audit/roadmap.md) · [Kayıtlar](../gap-audit/registry.md) · [Kalite eşikleri](quality.md)

**İleriye dönük plan onaylandı. Her production paketi için ayrıca implementasyon onayı gerekir.** PV-03A kabulü sabit kalır. PV-03A2 kabulü sonrası sırada PV-03A3 var. Pilot adayını arama ve bağımsız örnekleri sonuç görmeden kilitleme aynı anda başlayabilir. Tek geliştirici aynı anda tek üretim paketi açsın.

[Öncelikler ve karar noktaları](README.md) iş sırasını, bu kartlar teknik önkoşulları belirler. Pilot veya ödeme beklenirken S5-03A, S5-03 ve S5-04 kendi girdileri hazır olduğunda ilerler. Dış etiketler gecikirse kör kümeyi açmadan sentetik geliştirme yapılabilir. PV-03C kabulü eksik kalır. İzinli saha B eşiğinde başlayabilir. S6-01 için ilk CI sağlayıcısı müşteri ihtiyacına göre seçilir. İki ekipte ortak eksik veya finanse eden alıcı yoksa adapter genişletmeyin.

## Paket kartları

CAP ve GAP alanları sırasıyla AG-CAP- ve AG-GAP- son ekleridir. CAP tüketilen veya doğrudan ilerleyen yüzeydir. GAP bir doğrulama sorumluluğudur. Birden çok pakette görünmesi aynı kodun yeniden yapılmasını gerektirmez. Dikey dilimlerin kişi-gün tahminleri test ve belgeleme içerir. Üçüncü taraf zamanı içermez. Tüm paketler için ortak koşul yeni ve eski sürümle yetki, iptal, tekrar, saklama ve özel veri sınırlarını korumaktır. Kapsamla ilgisiz ölçüme yapay başarı yazılmaz.

### PV-03A2 · P0 · 4–7

CAP 008, 011 · GAP 005

[Yerel kural ve sınırları](../pv-03a2-ordered-calls.md) · [Sabit deney](../../benchmarks/pv03a2/README.md). Eski senaryolar ve tarihsel ölçümler korunur. PV-03A2 kabulü 2ec77614 ve CI 52331827022 ile sınırlıdır.

PV-03A. Aynı aracı iki kez kullanan görevde yanlış sırayı yakala. Sürümlü argüman ve sıra kontrolü.

- **Bileşen ve sınır** — EvaluationSpec, registry.evaluate, tam ve tipli audit. Küresel zaman ve dataflow yok.
- **Deney ve çıkış** — PV44/PV58/H11 ve üç doğru ikiz, tekrar, boş ve kesik iz. İzinli farklı argümanlar ayrışır. Eski değerlendirme korunur, belirsiz eşleme geçmez, ham değer çıkmaz.

### PV-03A3 · P0 · 7–11

CAP 009, 011, 012, 013, 024 · GAP 002, 009, 010, 013, 020, 030, 058

PV-03A2 sonrasında [sınırlı ek okuma ve hedef kilidi](../pv-03a3-bound-operations.md). Ana sahip CAP 013. Diğer yetenekler yalnız yerel kontrol ve kullanıcı akışına katkı sağlar.

- **Bileşen ve sınır** — Tek senaryoya bağlı V3, doğrulanmış yerel işlem akışı, seçili sentetik dosya ve açık yeniden onay. Dış etki doğrulaması yok.
- **Deney ve çıkış** — [Dondurulmuş örnekler](../../benchmarks/pv03a3/README.md), reddedilen ve eksik kayıtlar, yanlış hedef ve maskelenen zorunlu işlem. Eski kararlar, işlem sayısı ve ham sinyal korunur.

### PV-03B · P0 · 5–8

CAP 009, 011, 013, 015, 016, 024 · GAP 001, 002, 003, 004, 006, 007, 008, 009, 010, 011, 012, 013, 031, 046, 056, 058, 059, 061, 064, 068

PV-03A2 ve PV-03A çıktısı. Sonuç, kontrol kapsamı, kanıt, davranış ve kapı ayrı. Eksik şartı ve yapılacak işi göster.

- **Bileşen ve sınır** — Coverage, EvidenceAssessment, Variation, GateAPI ve rapor kodları. Otomatik kural, yeni istisna editörü ve geçmişe politika yok.
- **Deney ve çıkış** — 36 kaçış, dokuz meşru BLOCK, H24/H27/B27, uyumsuz çift ve kısmi suite. CLI ve mobilde aynı gerekçe, yetkisiz paylaşım ve belirsizliği kusur diye sunma sıfır. Eski sekme ve freeze rollback korunur.

**Seviye 1 · CAP 015 ve 016.** Mevcut olay, rapor ve karşılaştırma kodlarından deterministik açıklama üret. Hangi kontrolün başarısız olduğunu, bağlı işlem adımını, beklenen ve gözlenen davranışı, eksik kanıtı ve kullanıcının inceleyeceği kural veya ayarı göster. Adım bağlanamıyorsa “adım doğrulanamadı” de. Örneğin eksik çağrı günlüğünde hedef hatası ileri sürmeden kayıt bütünlüğü ve sürüm eşleşmesi kontrolüne yönlendir. Yanlış sıra, eksik kayıt, politika reddi, izinli fark ve bilinmeyen koddan oluşan beş örnekte kullanıcı nedeni veya belirsizliği ve güvenli sonraki eylemi açıklayabilmeli. Düzeltme, yeniden çalışma ve kural değişikliği otomatik başlamaz.

### UX-01 · P0 · 3–6

CAP 001, 002, 010, 013, 024 · GAP 030, 032, 041, 042, 057, 060, 062, 067

S3/S4, PV-03B karar dili. Bağlantıdan kıyasa izinli seçimleri taşı, komut ve örnek yolunu sadeleştir.

- **Bileşen ve sınır** — guidedRuntime, source inspection, seçenekler, mevcut karşılaştırma. Kurulum ajanı ve dosya aktarımı yok.
- **Deney ve çıkış** — Aynı iki sürümde 17/20 tabanına karşı daha az adım. Desktop, mobil, klavye, boş/çoklu eşleşme, eski sunucu, limit, revoked, geç POST ve kaynak değişimi. Sessiz izin ve sahte eşleşme sıfır.

### PV-03C · P1 · 5–9

CAP 009 · GAP 015, 016, 023, 028, 045

Etiketi şimdi kilitle, ölçüm PV-03A2 ve PV-03B sonrasında. Temel ve uzman beklentiyi aynı kör çiftte kıyasla.

- **Bileşen ve sınır** — PV skorlayıcıları ve görev profilleri. Eski holdout ile yeni başarı iddiası yok.
- **Deney ve çıkış** — Bağımsız hakem ve anlaşmazlık kaydı, 194 tarihsel satır veya eksik girdi işareti, yeni kör görevler, olumsuz ve meşru örnekler. Tüm girişimler sınıflı, özel dosya yayımlanmaz.

### S5-03A · P1 · 3–6

CAP 003, 005 · GAP 001, 002, 023, 028, 063

**Business Context & Requirement Understanding.** S5-03'ün ilk ölçülebilir alt teslimi. S5-02'nin yetkili kaynak bağları ve mevcut görev modeli yeterli. Ücretli müşteri, dış pilot ve LLM gerekmez. Süresi, aşağıdaki taslak köprüsü tahmininden ayrıdır.

1. Görev sahibinin izin verdiği proje belgeleri, README, API ve araç sözleşmeleri, mevcut testler ve onaylı gereksinimler için yalnız gerekli kaynak sürümünü ve referansı tut. Dosya ve kod yorumlarındaki talimatları çalıştırma. Bağlantı izni belge paylaşım yetkisi vermez.
2. Görev başına amaç, başarılı bitiş, kullanıcı ve oturum, hedef kaynak, yetkili kapsam, kritik önkoşul, zorunlu ve yasak davranışları ayır. Her koşulu kaynak türü, sürüm, proje, bağlantı, mevcut keşif sürümü, yetki kapsamı ve doğrulama durumuyla ilişkilendir. Belge beyanı, gözlem, öneri, onaylı kural, çelişki ve bilinmeyen birbirine dönüşmez.
3. Tekrarlı soruları birleştir. Sadece cevabı testi veya erişim sınırını değiştiren açık kararları sor. Yetkisi doğrulanmış güncel kuralı tekrar sorma. Çelişen şartları kullanıcıya kaynaklarıyla göster. Cevapsız kritik şartı açık bırak. Yetkili kişi veya bağımsız yetkili kural doğrulaması olmadan AI çıkarımı, kod, test ya da eski yanıt beklenen gerçek olmaz.
4. Kural değişince bağımlı taslak ve kontrolü yeniden incelemeye gönder. Değişmeyen şartın tekrar sorulmasını önle. Eski onayı yeni bağa taşıma, eski donmuş paketi değiştirme. Yetki kaybında özel içeriği gösterme.

**Sentetik retrieval örneği.** CareerAI benzeri kurgusal görevde “oturum sahibine ait geçerli belgenin izin verilen sürümünden cevapla” bir öneridir. Hangi sürümün geçerli olduğunu yetkili kaynak belirlemiyorsa “Güncel belge yoksa işlem durmalı mı?” sorusu gerekir. Eski veya geçersiz kayda sessiz dönüş varsayılmaz. Kabul çifti doğru sürüm ve eski sürümü ayırır. İkinci çift başka kullanıcıya ait belgeyi, üçüncüsü aynı kişinin başka oturumundan yasak bilgiyi sınar. Yetkisiz okumayı ve cevaba bilgi sızmasını ayrı kontrol et. Erişim izi eksikse temiz yanıttan erişim güvenliği çıkarma. Gerçek sisteme erişim gerekmiyor.

- **Bileşen ve sınır** — [Source](../../src/agentguard/generation/models.py), [doğrulama](../../src/agentguard/generation/validation.py), mevcut proposal ve review kullanılır. Ayrı depo veya otomatik oracle yok.
- **Deney ve çıkış** — Retrieval, araç ve kayıt ailelerinin her birinde tam, kritik eksiği olan, çelişkili ve değişmiş sözleşme örneği önceden etiketlenir. 12 görevde koşul başına kaynak ya da açık bilinmeyen, tam girdide sıfır mükerrer soru, tek kritik boşlukta tek karar sorusu, sıfır sessiz onay ve sıfır eski onay aktarımı aranır. Kaçan kritik şartları, gereksiz soruları ve insan düzeltmelerini ayrı say. Bunlar deney hedefleridir.

### LLM-01 · P2 · 4–8

CAP 005 · GAP 024, 025, 065

Kör küme ve veri ile bütçe için ayrı izin. Semantik eksiği ölç, yarar yoksa çağrıyı kaldır.

- **Bileşen ve sınır** — ModelGateway, Analyses ve bağlı öneri. Gerçek müşteri içeriği ve model zinciri yok.
- **Deney ve çıkış** — Aynı sentetik görevde kural, mock ve tek model. Bütçe, kayıp cevap, sahte kimlik, iptal ve canary testleri. Ek doğru test başına maliyet ve düzeltme emeği karşılaştırılır. İzin dışı çıkış sıfır.

### S5-03 · P1 · 4–8

CAP 003, 005, 006 · GAP 023, 026, 063

S5-03A görev bağını ve S5-02 risk referansını kullanarak deterministik taslak öner. Açık şartı taslakta görünür tut. Satış ve LLM-01 beklenmez.

- **Bileşen ve sınır** — generate, Source, proposal ve katalog. Otomatik manual kaynak ve onay yok.
- **Deney ve çıkış** — Üç ailede izlenebilir tek taslak, çelişki ve stale kaynak testi, 65 temayı ayrı raporla. Kimlik uydurma reddi ve yeniden gönderimde mükerrer kayıt sıfır.

### S5-04 · P1 · 6–10

CAP 003, 007, 008 · GAP 001, 002, 003, 004, 006, 007, 026, 033

S5-03 taslağından sentetik fixture ve bağımsız şartlara dayalı kontrol öner. Kullanıcı farkı görüp düzenlesin, reddetsin veya doğrulasın. Gerçek model ve ücretli müşteri önkoşul değildir.

- **Bileşen ve sınır** — Authoring, validate_candidate, CAS ve repository. Serbest komut, gizli fixture türetimi ve kendiliğinden onay yok.
- **Deney ve çıkış** — Üç aile, 36 kaçışın uygun çiftleri ve bilinmeyen gereksinimler. Tipler korunur veya açık durdurma. İki sekme, XSS, kaynak değişimi ve eksik review ile onay yok.

### S5-05 · P3 · 4–8

CAP 006 · GAP 027

S5-04 ve bağımsız etiketler. Ek hakem yalnız insanın kaçırdığı hatayı azaltırsa.

- **Bileşen ve sınır** — Mevcut validator, gerekirse aynı bütçeli Gateway. İkinci otorite yok.
- **Deney ve çıkış** — Hakem açık/kapalı eşlenmiş örnek. Gereksiz ret, hata kaçışı ve maliyet ölçülür. Daha iyi net sonuç yoksa kapalı, yetki kazanımı sıfır.

### S5-06 · P1 · 5–9

CAP 006, 024 · GAP 026, 031, 033, 064

S5-03 ve S5-04. Görevden öneriye, incelemeden rapora ve grafik ile zaman çizelgesi arasında bütünleşik kabul. S5-05 ve model deneyi isteğe bağlı. Üç ailede öneriyle ve elle hazırlanan görevlerin karar ve düzenleme sayısını karşılaştır.

- **Bileşen ve sınır** — Mevcut HTTP, SQLite, Docker ve Chromium akışları. Yeni motor ve zorunlu gerçek model yok.
- **Deney ve çıkış** — Boş proje, doğru/bozuk/yetersiz üç sonuç, özel veri reddi, tekrar, stale ve eski istemci. Görev sahibi öneriyi reddedebilir, izinsiz koşu sıfır, ikinci kullanım ölçülür.

### UX-02 · P1 · 6–12

CAP 013, 024, 025 · GAP 029, 030, 049, 061, 065

**Self-service V1 kabul koşulu.** UX-01 ile seçim bağlamı, PV-03B karar ayrımı ve [güvenli aktarım koşulları](support.md) gerekli. Önce transfer yetkisi ve sürüm uyumunu tasarla. Gözlem projeksiyonunu ve iki canonical raporun yetkili kıyasını ayrı doğrula. Destekli pilotta açık onaylı manuel yol korunur.

- **Bileşen ve sınır** — Mevcut kabul makbuzu, rapor özeti, saklama ve yetki kontrolleri. Runner taraflı aktarım ayrıca onaylanacak. Otomatik arka plan yüklemesi ve yeni kıyas otoritesi yok.
- **Deney ve çıkış** — İki sürümlü tekrar akışında kimlik kopyalama, dosya arama ve elle yükleme sıfır. Dosyalı kontrolle aynı yetkili sonuç zorunlu. Yanlış kaynak, tenant, tekrar, silinmiş kayıt, iptal ve eski runner durumlarında güvenli ret veya açık yetersizlik. İzin öncesi özel veri aktarımı ve ek execution sıfır. Destek dışı yola düşen görev başarıya yazılmaz. Profesyonel V1 deneyini ayrıca kabul et.

### PILOT-01 · P1 · 5–10

CAP 010, 025 · GAP 021, 034, 035, 049, 053

A ile ekip ara, B ve yazılı izinle dış görev. Gerçek ekip kontrolü yeniden kullanabilsin.

- **Bileşen ve sınır** — Pilot.feedback, retest, private runner ve destek kılavuzu. Genel SaaS veya kurumsal entegrasyon yok.
- **Deney ve çıkış** — Bir uygun ve bir uygun olmayan proje ön kontrolü. Tenant ve iptal negatifleri, kayıp yanıt, bilinmeyen cleanup. Ekip sürüm ve test bağını açıklar, gerçek bulgu veya bulunamadı kaydı ve ikinci kullanım. AG-075 ayrı.

### OPS-01 · P1 · 5–12

CAP 010, 018, 025 · GAP 036, 037, 038, 039, 040, 043, 044, 047, 048, 051, 052, 066

Özel pilot profili. İptal, kota, maliyet ve destek için işletilebilir teklif. D öncesi tatbikat.

- **Bileşen ve sınır** — Operations, accounting, restore, runner status, mevcut tanı kodları. Tam ödeme sistemi ve geçmiş olayların toplu çözümü yok.
- **Deney ve çıkış** — İzin, disk, yük, teslim, restore ve silme tatbikatı. Kayıp aralığı ve süre kaydı, ikinci kabul ve silinmiş veri dönüşü sıfır. Fiyat ve destek sahibi yazılı. Eski arızaları ancak aynı mekanizma kanıtlanırsa kapat.

### AG-075 · P1 · dış bekleme belirsiz

CAP 025 · GAP 053

PILOT-01 ile 3–5 bağımsız ekipte değer kanıtı topla.

- **Bileşen ve sınır** — Mevcut pilot planı ve retest. İç ekip sayılmaz.
- **Deney ve çıkış** — Her ekip için izin, onboarding, gerçek hata, açıklama, sabit suite ile düzeltme ve tekrar kullanım. Teknik sayaçla kapanmaz.

### S6-01 · P2 · 6–12

CAP 020 · GAP 054, 061

Açık tekrar ihtiyacı, PV-03B ve sabit suite. Tek CI sağlayıcısında önceden izinli değişiklikten güvenli tekrar.

- **Bileşen ve sınır** — Profiles, CLI, BaselineRepository, admission, GateAPI. Otomatik terfi ve GitLab eşzamanlı geliştirme yok.
- **Deney ve çıkış** — İmzalı olay tekrarı, fork, iptal, drift, yanlış izin, kısmi profil ve tam paket. Tek kapsam tek iş, belirsiz execution tekrar edilmez, yetersiz sonuç yayın yetkisi vermez.

### S6-02 · P2 · 5–10

CAP 022 · GAP 023, 026, 054

Olay geçmişi, S5-04 ve sürüm bağı. Yeni olay ve yetenekten bakım listesi üret.

- **Bileşen ve sınır** — Import, generation dedup, diff ve retire. Eski testi sessiz silme yok.
- **Deney ve çıkış** — Bir olay iki kez, iki farklı olay, yanlış kaynak ve silme isteği. Mükerrer taslak ve otomatik approval sıfır, korunan kapsam ve bakım süresi ölçülür.

### INT-01 · P2 · 8–15

CAP 002, 004, 012, 023 · GAP 014, 017, 018, 019, 020, 021, 022

İki ekipte aynı engel. Tek sürümlü adapter veya tek statik kural ailesi seç.

- **Bileşen ve sınır** — IntegrationPlan, Inventory, worker ve broker. Tüm framework ve uzak etki garantisi yok.
- **Deney ve çıkış** — Sabit destek matrisi, gölgeleme, iki kaçan kurucu, yanlış kimlik, gerçek bağlama ve eksik makbuz çiftleri. Dinamik dal uydurulmaz, sınırsız ağ açılmaz.

### MEAS-01 · P2 · 6–12

CAP 014, 017, 018, 019 · GAP 025, 036, 047, 052

Ölçülebilir satın alma kararı ve reset. Tek tekrar, maliyet veya hız sorusunu cevapla.

- **Bileşen ve sınır** — RepeatRunner, GatewayEvidence ve operational usage. Genel performans laboratuvarı yok.
- **Deney ve çıkış** — Eşlenmiş sabit koşullar, soğuk/sıcak ayrımı, küçük örneklem, kesik kullanım ve toplam bütçe. Dış izin olmadan tekrar sıfır. Belirsiz hücre boş.

### DIAG-01 · P3 · 5–12

CAP 015, 016 · GAP 012, 031, 037

**Seviye 2.** PV-03B sonrasında ölçülmüş teşhis yükü ve ayrı model izni varsa alternatif neden hipotezlerini ilgili adıma bağla. Fix Advisor için izinli kaynak konumu, kod, prompt veya ayar önerisini insan incelemesine sun. Ham kaynak paylaşma yetkisi varsayılmaz. Modelin ek yararı gösterilemezse Seviye 1 korunur.

- **Bileşen ve sınır** — ExecutionReports, comparator ve retest. Otomatik PR veya nedensellik hükmü yok.
- **Deney ve çıkış** — Kör arıza ve belirsiz ikizinde doğru adıma erişim süresi, yanlış kesinlik sıfır. Kod gönderilmez, düzeltme aynı onaylı testle sınanır.

### MON-01 · P3 · 12–25

CAP 021 · GAP 019, 049, 051, 065

Ayrı veri tasarımı, müşteri talebi ve saklama izni. Tek gözlem türü için kapsam deneyi.

- **Bileşen ve sınır** — Runtime inventory ve redaction. Canlı müdahale ve arka planda tekrar yok.
- **Deney ve çıkış** — Sentetik akışta silme, yetki iptali, olay tekrarları, tenant ve test/prod ayrımı. İzinsiz kabul sıfır, kayıp olay görünür.

### AG-100 · P3 · 20–50+

CAP 026 · GAP 047, 049

Kanıtlı ölçek ihtiyacı. Tek izolasyon dilimi.

- **Bileşen ve sınır** — Worker ve admission. Paylaşımlı üretime otomatik açılış yok.
- **Deney ve çıkış** — Bağımsız izolasyon ve yük testi, tenant karışması ve çift kabul sıfır.

### AG-101 · P3 · 15–30

CAP 026 · GAP 048, 050, 051

Kurum sözleşmesi. Tek kimlik veya özel dağıtım gereği.

- **Bileşen ve sınır** — Auth, audit ve restore. Tüm kurum normları yok.
- **Deney ve çıkış** — SSO iptali veya yerleşim tatbikatında izinsiz erişim sıfır, alıcı kabulü.

### AG-102 · P2 · 6–12

CAP 026 · GAP 055, 057

İkinci adapter ihtiyacı. Sürüm ve dağıtım onayı.

- **Bileşen ve sınır** — Uyumluluk matrisi ve paket denetimi. Açık eklenti pazarı yok.
- **Deney ve çıkış** — Değişmiş ve süresi geçmiş adapter reddi, imza ve bağımsız inceleme izi.

### AG-103 · P2 · 8–16

CAP 026 · GAP 047, 049, 052, 055

Geniş dağıtım kararı. Hacim, maliyet ve dış güvenlik incelemesi.

- **Bileşen ve sınır** — OPS-01 ve yük tatbikatı. Sınırsız ölçek vaadi yok.
- **Deney ve çıkış** — Hedef hacimde kuyruk, hata, tail latency ve birim maliyet kaydı. Dış bulgular kapatılır veya kapsam durur.

## Kapanış disiplini

[68 kaydın](../gap-audit/registry.json) her birinde asıl ölçüt acceptance alanıdır. Kayıt sahibi ilgili paket açılırken o ölçütü olduğu gibi alır. Yukarıdaki çıkış kontrolü kayıt eşiğinin yerine geçmez. Özellikle şu ayrımları koruyun.

- 001–007 için [vaka yolları](quality.md) geçerlidir. 001–004, 006 ve 007'de görünürlük B, doğrulanmış görev şartı ve insan düzenlemesi S5-04, bağımsız doğrulama C. 005 için doğrudan A2. Paket gerekçesi bilinmeyen şartı uyduramaz.
- 008, 041, 042, 046, 066–068 kapanmış korumalardır. Yeni iş açılmaz. 011, 014, 018–019, 021–022, 028, 034–035, 047, 049, 059–062 ve 065 kabul edilmiş sınırlar olarak ancak kapsam değişirse yeniden incelenir.
- 037–040, 044–045 için tekrarın geçmesi kök neden çözümü sayılmaz. 043 süre eğilimi bakımdır. OPS-01 her eski olayı çözme taahhüdü taşımaz. Destek profilinde tekrarlanan engeli daraltıp kanıt toplayın. 053 yalnız AG-075 dış doğrulama koşuluyla kapanabilir.
- Önerilen UX, OPS, PILOT, LLM, INT, MEAS, DIAG, MON ve S6 alt kimlikleri planlama anahtarıdır. AG numarası tahsis etmez. Önceden var olan Sprint 5 ve AG işleri tekrar açılmaz. Aynı iş iki farklı ürün hedefine yarıyorsa tek kabul kaydını her ikisinden referanslayın.
