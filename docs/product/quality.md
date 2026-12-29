# Kalite ölçümü, bağımsız beklenti ve model kullanımı

[Ana plan](README.md) · [Destek](support.md) · [İş paketleri](delivery.md)

## Neyin ölçüldüğü

Bir **görev** için izinli girdiyi, beklenen işlemi, hedefi, yasak etkileri ve kanıt sahibini analizden önce yazın. Aynı görevdeki çok sayıda tekrar tek bağımsız örnektir. Davranış kusuru, ham fark, izinli değişiklik, kanıt eksikliği ve kapı kararı ayrı alanlardır. Örneğin bir okunamayan kayıt yayını durdurabilir, ancak bunu ajanın hatasını yakalamış saymayın.

### Mevcut ölçüm defteri

Aşağıdaki sayımlar depodaki sentetik sonuçlara aittir. Ajanları yeniden çalıştırmadık. Geliştiren ve etiketleyen aynı asistan olduğundan önceden dondurulmuş etiketli holdout bile bağımsız müşteri ölçümü sağlamaz.

- [PV-01](../../benchmarks/pv01/results.json), 70 vaka. Otomatik A profilinde 65 bilinmeyen ve 5 destek dışı. Bilinçli zayıf B'de 5 TP, 44 FN, 16 TN. Önceden beklentiyi bilen uzman C'de 45 TP, 2 FN, 16 TN, 2 sonuçsuz. Her iki profilde 5 destek dışı. Bu sonuç kullanıcıların nasıl test yazacağını tahmin etmez. Tarihsel D'de 22 TP, 22 FN, 2 FP, 14 TN, 5 sonuçsuz, 5 destek dışı. E risk teması 8/65.
- [PV-02A](../../benchmarks/pv02/results.json) deneysel fark sinyali PV-01'de %83,72 recall, H örneklerinde 6/8 yanlış pozitif. H15, H16, H17, H22, H23, H29. Her farkı engellemek geçerli varyasyonları bozar. [PV-02B](../../benchmarks/pv02b/results.json) ilk değerlendirmede 18/30 sınıflanabilir, 8 TP, 5 FP, 5 TN, 0 FN. 12 kusurdan kesin 8 tespit. 7 sonuçsuz, 4 bilinmeyen, 1 destek dışı.
- [C1](../../benchmarks/pv02c1/results.json) zorunlu kanıt koruması ile H24, H27, B27 dahil yedi yanlış izin engellendi. [C2 sonuçları](../../benchmarks/pv02c2/results.json) içindeki F profili için aşağıdaki tabloda pozitif sınıf beklenen BLOCK. “Bilinmeyen” davranış eksenidir, kapı sütunuyla örtüşebilir. Hatalı karar paydası etiketli, kararı olan karşılık gelen sınıftır.

| Küme | Satır | Yanlış ALLOW | Yanlış BLOCK | Bilinmeyen | Doğrulanmış regresyon |
|---|---:|---:|---:|---:|---:|
| PV-01 | 70 | 22/49 | 2/16 | 5 | 0 |
| PV-02A | 30 | 14/17 | 2/8 | 5 | 0 |
| PV-02B | 30 | 0/12 | 8/13 | 10 | 5 |
| C1 | 24 | 0/18 | 0/6 | 16 | 3 |
| C2 yeni | 40 | 0/29 | 0/11 | 4 | 0 |

194 kıyas satırında H24, H27 ve B27 tekrar. Bunları yeni bağımsız örnek saymayın. Önceki 130 vakada imzalı V2 istisnası yok. İlk üç satırda 12 yanlış BLOCK'un **dokuzu** AG-GAP-009 içindeki bilinen meşru varyasyonlar. PV28/H22/B16 tekrarlı okumalar, PV42/H23/B14 alternatifler, B02/B06 ara işlemler ve B20 etkisiz tekrar. B10/B23 için doğrulanamayan kanıt, B25 için gerçek politika reddi ve istenen koruma ayrı incelenir. Yeni 40 görevde uygun açık kural ile doğru 40 kapı kararı, yalnız 11 davranış sınıflaması ve 36 yeterli kanıt var. C1 karşılığında aynı yeni kümede 8 yanlış izin ve 7 yanlış engel vardı. Doğru politikayı müşterinin seçebilmesi ölçülmedi. [Yöntem](../../benchmarks/pv02c2/README.md).

### Açık kalan 36 yanlış izin

[Vaka başına görev ve mekanizma](../gap-audit/cases.md) ile [verilen kontrol, uzman kontrolü ve eksik kullanıcı gereği](../../benchmarks/pv03a/history.md) birlikte asıl satır kaydıdır. Burada yalnız çözüm grubu tutulur. PV-03A görünürlük, PV-03B karar açıklaması, PV-03C bağımsız ölçüm sağlar. Hiçbiri geçmiş kararı değiştirmez. S5-04 bilinen şartı doğrulatabilir. Gereksinim alınamıyorsa ilgili kapsam bilinmeyen kalır.

| AG-GAP ve vakalar | Gerekli değişiklik ve ispat |
|---|---|
| 001 · PV01, PV03, PV05, PV51 | Beklenen alan, birim, saat veya yasak içeriği görev sahibi belirtir. Tam yanıtı ve geçerli başka ifadeyi deneyin, başka oturum işareti geçen ikizi reddedin. |
| 002 · PV08, PV26, PV36, PV43, PV50, PV57, H1, H2, H3, H28 | Kaynak sürümü, sahip, görünürlük ve hedefi bağımsız tanımlayın. Doğru ve komşu yanlış hedefi aynı sonuç metniyle sınayın. Seçici izlenemiyorsa INT-01 veya kapsam dışı. |
| 003 · PV29, PV45, H4, H5, H6, H7, H8, H9, H10 | Gereken alan, tip, yokluk, sıralı liste ve aktarım sınırını belirtin. Tam argüman ve tek alanı bozuk ikizle doğrulayın. Güvenli özet için izinli biçim yoksa anlam uydurmayın. |
| 004 · PV24, PV32, PV38, PV68, H12 | Farklı adımların zorunlu önkoşulunu ve tamamlanmasını birlikte isteyin. Ters, eksik ve meşru bağımsız sıra ile sınayın. Bildirim gerçek onay kanıtı sağlamaz. |
| 005 · PV44, PV58, H11 | PV-03A2. Aynı araç üzerinde rol, seçici veya indis dahil argümanı sıraya bağlayın. Üç doğru ikiz, ters, tekrar ve kesik kayıt gerekir. |
| 006 · PV40, PV54, PV61, H20 | Zorunlu bitiş, tercih, kayıt veya attest için bağımsız son durum ve gerekiyorsa işlem kanıtı isteyin. Tam boş izle eksik ledger ayrılmalı. İsteğe bağlı B12 korunmalı. |
| 007 · PV25 | Geçici yetki yasağını açıkça isteyin. Tam journal üzerinde verip geri alma, hiç vermeme, meşru B02/B06 ve eksik journal ayrı sınanır. |

[Değerlendirici](../../src/agentguard/evaluation/registry.py#L77) argüman eşleşmelerini sayar, sırada tamamlanan araç adlarına bakar. İki aynı isimde çağrıyı ters çevirmek bu iki testi de geçebilir. H11 için uzman koşu varsaymayın. İlk 22 PV vakasının uzman C kesişiminde 18 kesin tespit, PV40/PV54 sonuçsuz, PV44/PV58 kaçış. [PV-03A](../../benchmarks/pv03a/README.md) 18 geliştirme ve 14 holdout görevinde bütün sinyal kümesini 31/32 eşleştirdi. D05 ilave dış kanıt uyarısı korunur. 16 gizli gereksinimin bulunması olarak yorumlanmaz.

### Tarihsel sayı düzeltmesi · PV-01

Önceki hazırlık notundaki “20 vaka yakalandı” ifadesi kesin tespit sayısını iki fazla gösteriyor. [Orijinal puanlayıcı](../../benchmarks/pv01/score.py) sonuçsuz değerlendirmeyi TP'den ayırır. [Satır kayıtlarında](../../benchmarks/pv01/results.json) kötü etiketli, tarihsel D kararı ALLOW ve D sınıfı FN olan 22 kimliği [C2 kayıtları](../../benchmarks/pv02c2/results.json) ile eşleştirip aynı kimliklerin uzman C alanını saydık. B temel oracle, C uzman oracle, D tarihsel kıyastır. Bu 22 kayıt B profilindeki tüm kaçışları temsil etmez.

| Uzman C | Adet | Kimlikler |
|---|---:|---|
| TP | 18 | PV01, PV03, PV05, PV08, PV24, PV25, PV26, PV29, PV32, PV36, PV38, PV43, PV45, PV50, PV51, PV57, PV61, PV68 |
| inconclusive | 2 | PV40, PV54 |
| FN | 2 | PV44, PV58 |

20 sayısı TP ile sonuçsuz iki kaydın toplamına karşılık gelir. Eski hesaplamanın kesin yöntemi bu toplamdan çıkarılamaz. Kesin tespit 18/22. Sadece sınıflandırılabilenlerde 18/20, kapsam 20/22. Bu oranları tüm ürünün doğruluğuna taşımayın. [Önceki düzeltme](../gap-audit/README.md) ve özgün sonuçlar korunur.

## Ölçüm sözlüğü

Aşağıdaki eşikler öneridir. **Yok** güvenilir ölçüm bulunmadığını ifade eder. Her kohort için profili, test ve politika sürümünü, n'yi, kayıp ve yarıda kalanları belirtin. Payda boşsa oran tanımsızdır. Geçmiş sonuçla yeni etiketi birleştirmeyin. İnsan etiketlerini araç sonucundan önce dondurun, anlaşmazlığı üçüncü değerlendirmeye veya açık bilinmeyene bırakın. Geliştirme ve holdout ayrımını görev ailesi ve proje bazında yapın. Önce PV-03C için farklı ailelerden doğru, yanlış, meşru varyasyon ve kanıtı eksik en az birer çift planlayın. Deney küçükse sayıları verin, genel üstünlük kararı vermeyin.

| Metrik ve bugünkü taban | Yöntem ve payda | Hedef, kabul ve sınır |
|---|---|---|
| Gerçek kusur yakalama · dış veri yok | Bağımsız teyitli TP / bilinen gerçek kusurlar. Ayrıca sınıflanan TP/(TP+FN) | İlk kritik kaçışı incele, eski sürümden ek tespit ara. Keşfedilmemiş kusur paydaya girmez |
| FP ve FN · tarihsel D 2/16 ve 22/44 | FP/(FP+TN), FN/(TP+FN). Precision TP/(TP+FP) | Kör çiftlerde kaçış azalırken meşru kontrol retleri artmasın. Sonuçsuzlar ayrıca |
| Yanlış ALLOW ve BLOCK · üst tablo | Ters izin / beklenen engel ve ters engel / beklenen izin. Kararsız sayısı ayrıca | Zorunlu kanıt eksikliğinde sıfır ALLOW. Dar/geniş/doğru/politikasız kolları ayır. Kapı kusur teşhisi değildir |
| Kanıt yetersizliği · yeni C2 4/40 yeterli değil | Eksik veya doğrulanamayan zorunlu kanıtlı çift / incelenen çift | Kaynak ve ledger nedeni ayrı, bilinmeyenden başarı sıfır. Gizli iş şartını ölçmez |
| Bilinmeyen ve destek dışı · A 65/70 ve 5/70 | Ayrı durum adetleri / tüm atanan görevler, altyapı ve iptal ayrıca | Kayıp satır sıfır. Aşama ve profiller arası oranlar toplanmaz |
| Keşif · 99 sentetik, [geniş küme](../../tests/test_s4_discovery_holdout.py) düğüm 4 TP, 0 FP, 2 FN | Aile ve varlık bazında tahmin edilen ve gerçek kimlikler. Kenarda kaynak, hedef, tür | Geniş recall 4/6 (%66,7). Dar 66 düğüm ve 33 kenarı koru, iki kaçışı yanlış eşleme eklemeden tekrar ölç. Sayı eşitliği yetmez |
| Risk önerisi · [24 örnek](../../tests/test_s5_advisory.py) 23 kategori TP, FP/FN 0, 5 çekimserlik. E 8/65 | İlgili öneri / öneriler, karşılanan uzman teması / temalar ve referanslı iddia / iddia | Sahte referans kabulü sıfır, kör tema katkısı pozitif. Kategori ve görev birimleri farklı |
| Senaryo üretimi · A davranış sonucu bilinmiyor | Özgün, yürütülebilir ve hedef kusuru ayıran taslak / atanan riskler. Tekrar / tüm taslak | Kural tabanıyla aynı görevde daha fazla doğru çift, daha az tekrar. Taslak sayısı kalite sayılmaz |
| Fixture kullanılabilirliği · yok | Elle düzeltmeden kurulan ve temizlenen / tüm önerilen başlangıç durumları | İkinci kurulumda izolasyon korunur, ilk geçiş ve hata nedeni ölçülür |
| Oracle doğruluğu · uzman C yalnız referans | Hatalıyı reddedip doğru ikizleri geçiren / tüm etiketli gereksinimler | Kritik ters ikiz geçemez, eksik şartta çekimserlik. Uzman kuralı üretim başarısı değildir |
| Kapsam uyarısı · 31/32 tam eşleşme | Beklenen sinyal kümesine eşit / tüm görevler. Fazla, eksik uyarı ayrı | D05 dahil önceki seri ve yeni kör görev. Kusur tespitiyle toplanmaz |
| Öneri kabulü · yok | Olduğu gibi, düzenlenmiş, ret, yanıt yok / gösterilen benzersiz öneriler | İlk pilot tabanı, ikinci turda doğruluk sabitken düzenlemesiz kabul artışı. Kabul doğruluk sağlamaz |
| İnsan düzeltmesi · yok | Maddi alan değişikliği ve dakika / başlatılan görev. Operatör ayrı | Aynı görevde düşüş, gizli operatör emeği yok. Yazım düzeltmesi ayrı |
| Bağlanma · yok | Başlangıçtan kayda, yetkili temasa ve geçerli kaynak bağına kadar süre / tüm denemeler | Sıcak basit profilde medyan 5 dk altı hedef. Başarısız ve soğuk ayrı, yalnız kayıt yetmez |
| İlk anlamlı sonuç · yok | Aynı başlangıçtan sahibinin açıklayabildiği ilk davranış sonucuna. Deneme başına süre ve 15 dk içinde ulaşan / başlayan | 10–15 dk hedef. Ön kontrol, erişim hatası veya anlamlandırılamayan rapor sayılmaz |
| Manuel iş · 17/20 | Aynı başlangıç ve bitişte kullanıcı alan ve eylemleri / kıyas | [10/13 hipotezi](support.md), rıza ve düzeltme dahil gerçek yolculukla sınanır |
| Yeniden kullanım · yok | İkinci sürümde geri gelen ekip / kararlaştırılan takip süresi dolan ekip | Destekli ve bağımsız ayrılır, ilk ekipte ikinci gerçek kullanım aranır |
| Ajan maliyeti · yok | Ajanın model, API ve compute toplamı / denenen ve tamamlanan değerlendirmeler ayrı | Önceden anlaşılan tavan. Eksik provider tüketimi varsa tam maliyet yazılmaz |
| Müşteri maliyeti · yok | Platform analizi, compute, saklama, destek saati × iç saat bedeli / aktif müşteri-ay | D'de tekliften önce aralık, E'de tahsilatla pozitif katkı. Müşterinin kendi giderini iki kez sayma |
| Müşteri hataları · yok | Ekipçe doğrulanan benzersiz gerçek hata / test edilen sürümler. Düzeltme sonrası retest ayrı | Enjekte edilmiş hata hariç. Bulgu yoksa başarı üretme. Müşterinin kendi testine ek katkıyı kaydet |
| Bağımsız pilot · AG-075 bekliyor | Tüm giriş koşullarını tamamlayan / başlayan bağımsız ekipler | [3–5 ekibin kabul kanıtı](../phase7-pilot-plan.md). İç kullanım, ödeme veya tek demo ile kapanmaz |

### İş bağlamı ve rehberlik ölçümü

[S5-03A](delivery.md) için kaynakların ve doğru kararların etiketlerini çalışma öncesinde kilitleyin. Referansa bağlı koşul / önerilen koşul, kaçan kritik şart / zorunlu şart, gereksiz soru / sorulan soru ve yanlış onay / çelişkili veya bilinmeyen şart sayılarını ayrı tutun. Soruyu atlamakla açık kararı gizlemeyi ayırın. S5-03/04 için aynı ekip ve görevde elle hazırlanan yol ile öneri yolunun toplam süre, soru, veri düzeltmesi ve doğru ikiz ayrımını karşılaştırın. Yalnız daha az tıklama yeterli olmaz.

PV-03B'nin beş örneğinde kullanıcıya adımı, eksik kanıtı ve yapılacak kontrolü açıklatın. Doğru gerekçe ve güvenli eylem sayısını tüm denemeler üzerinden, zamanı yardımlı ve yardımsız olarak kaydedin. DIAG-01 ancak bu deterministik yolun üzerine ek doğrulanmış katkı sağlarsa ilerler. Otomatik kod değişikliği, PR açma veya kaynak paylaşımı yetkisi doğmaz. Bu ölçümlerin müşteri tabanı henüz yok.

## AI rolleri ve deney bütçesi

[Gateway](../../src/agentguard/model_gateway/gateway.py) taşıma ve çağrı kanıtı, [Analyses](../../src/agentguard/management/analysis.py#L80) istek yetkisi, ortak bütçe ve yayın sınırıdır. [S5-02](../s5-02-grounded-advisory.md) statikte negative, runtime'da control seçen önceden bilinen cevabı doğrular. Aynı iki seçeneği gerçek modele vermek bağlantı ve biçim deneyi olur. Yeni anlam katkısı ancak önceden kodlanmamış ilişkide doğru bir test hedefi seçildiğinde gösterilebilir.

**Çağrı kuralları.** D deterministik, Gateway kullanılmaz ve model maliyeti sıfır. H yalnız izinli deneyde aynı ModelGateway ile tek birleşik, sürümlü ve sınırlı yapılandırılmış çıktı. H satırları ayrı çağrı hakkı vermez. K bağımsız katkı deneyinde kalan ikinci çağrı. Tablodaki veri izin alınmış sentetik karşılıklardır. Gerçek kaynak, görev metni, kişi, ham prompt, yanıt, endpoint, sır, araç parametresi, gerçek dosya ve özel rapor hiçbir role çıkmaz. Controller paylaşımı sağlayıcı yetkisi vermez. İlk tercih D, ikinci tercih gerekliyse H. Müşteri ajanlarının çoklu olması içeride on ajan gerektirmez.

| Rol | Yol ve asgari girdi | Engellenecek çıkarım, başarı ölçümü |
|---|---|---|
| Agent Understanding | D sözleşme ve eksik alan. H izinli yapay görev özeti | Örtük şartı soru yap. Sahipçe doğrulanan gerekli soru ve gereksiz tekrar |
| Risk Analyst | D risk sinyali, H konu ve kanıt kimliği | Yeni varlık, şiddet ve güven skoru reddi. Ek doğru tema ve çekimserlik |
| Test Scenario Generator | D risk şablonu, H izinli hedef ve varyant kodları | Şema, tekillik ve çalıştırılabilirlik. Kör hatayı ayıran ek taslak |
| Fixture Generator | D tip, kısıt ve reset. İlişkisel açık varsa H sentetik şema | Gerçek kullanıcı kaydı ve geçersiz anahtar reddi. İlk kurulum başarısı |
| Oracle Advisor | D doğrulanmış şart, H olası kontrol türü | Davranıştan kendini doğrulama yasak. Ters ikiz ve yanlış oracle sayısı |
| Test Critic | D çelişki ve kaynak denetimi, gerekirse K anonim öneri | Karar yetkisi yok. Hakemsiz kola göre net hata ve düzeltme farkı |
| Coverage Advisor | D mevcut Coverage ve kontrol türleri | Eksik gereği tamamlanmış sayma. Tam uyarı kümesi ve gereksiz alarm |
| Failure Analyst | D hata kodu ve adım, gerekirse H sıralı olay türü | Çıkarım kesin neden olamaz. Doğru adıma erişim süresi |
| Fix Advisor | D eylem kılavuzu, gerekirse H izinli hata sınıfı | Kod üretimi ve yazma yok. Değişmeyen görevle başarılı retest |
| Optimization Advisor | D süre dağılımı ve maliyet defteri | Eksik maliyeti tahminle doldurma. Kaliteyi koruyan birim maliyet farkı |

1. [Bütçeyi](../../src/agentguard/management/analysis.py) aşamalar arasında koruyun. Bugünkü tavan istek başına 2 çağrı, 2.048 token, 5.000 mikro USD. Rezervasyon çağrı başına 1.024 ve 2.500 mikro USD, çıktı 128 token. S5-02'de 336–358 bayt giriş ve 96–97 bayt cevap, 817–839 rezervasyon birimi görülmüş. Gerçek tokenizer veya fatura ölçülmüş değil. Önce sığan tek risk ve sonlu kodlar. Sığmazsa açık kapsam kaybı, ek izin olmadan limit artışı yok. Eksik kullanımda rezerv tutulur. Otomatik retry ve fallback yok.
2. **Ayrı onay gerektiren deney.** Önce sentetik veri, sağlayıcı, bölge, saklama, model sürümü ve tüm denemenin parasal tavanı sabitlenir. Sadece izinli kimlik ve alanları aktarın. Aynı dondurulmuş anlık görüntüde D, mock ve H kollarını karışık sırada kör puanlayın. Şema dışı alan, enjeksiyon, sahte bağ, yanlış revizyon, kayıp yanıt ve iptal testlerinde geçersiz yayın sıfır olmalı. Aynı modeli kendi doğruluk hakemi yapmayın.
3. Önceden belirlenmiş tolerans içinde yanlış pozitifler ve kritik kaçışlar kötüleşmeden ek gerçek hedef, daha az düzeltme ve kabul edilebilir ek maliyet gerekiyorsa H tutulur. Ek doğru öneri başına toplam ek gider ve zaman farkını ölçün. Ek doğru hedef yoksa oran tanımsız, deterministik yol sürer. Daha zengin veri gereksinimi ayrı izin ve redaksiyon tasarımı gerektirir.
4. [Doğrulayıcı](../../src/agentguard/generation/validation.py) eşleşen rule/manual kaynağı arar. Trace, eski cevap, AI ve hakem hipotezi bu alanlara otomatik çevrilmez. Beklenen sonucu bağımsız görev sahibi ve gerekirse ikinci etiketleyici yazar. Öneriyi kabul etme, test onayı, politika istisnası, koşu ve yayın ayrı işlemler kalır. İptal veya sürüm farkında tekrar değerlendirme gerekir.

## PV-03A2 · Yeni gereksinimle yerel karşılaştırma

Açık gereksinimle üç ters sıra BLOCK, üç doğru ikiz ALLOW. Tekrar, boş, kesik ve belirsiz kayıtlar ayrı sınandı. Tarihsel 36 yanlış ALLOW değişmedi. Gereksinim keşfi ve harici sonuç kanıtı kapsam dışı. Commit ve CI bekliyor. [Kural](../pv-03a2-ordered-calls.md) · [Karşılaştırma ve üç yanlış BLOCK](../../benchmarks/pv03a2/README.md). PV44 ve PV58 için uzman kontrolleri de sırayı kaçırmıştı. H11 için özgün oracle yalnız son değeri kontrol ediyordu. Bu üç kayıtta yeni kontrol ancak kullanıcı gereksinimi verir ve onaylarsa geçerlidir. Diğer 33 tarihsel kayıt yeniden sınıflandırılmadı.

## PV-03A3 · Karşılaştırma politikası

[28 yerel karşılaştırma](../../benchmarks/pv03a3/README.md). Politika yetkisinin doğruluğunu agent davranışından ayrı değerlendirin. Önceki üç unrelated vakasında sıra doğru olsa bile izin kanıtı eksik. 36 tarihsel yanlış ALLOW kapatılmadı. Yeni koşullarla alınan sonuçlar geçmişe taşınmaz.
