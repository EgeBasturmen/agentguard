# Mevcut roadmap ile uzlaştırma

[Orijinal roadmap](../../ROADMAP.md) aynen korunur. Bu metin 079b6f3 üzerindeki [denetim](README.md) için öneridir. Paket numarası ve efor uygulama yetkisi vermez. Kimlikler [AG-GAP](registry.md) kayıtlarına gider.

## Sıralama

| Sıra | Hedef ve bağımlılık | Sağlayacağı kanıt | Çözmeyeceği konu | Tek geliştirici |
|---|---|---|---|---|
| 0 | Kapsamı sabitle, 015–016, 053. İlk pilotu şimdi aramaya başla | Örnek görev, doğru ve yanlış davranış, izinler, iletişim sahibi | Dış ekibin katılımını garanti etmez | 1–2 gün, dış bekleme ayrı |
| 1 | [PV-03A](pv03a.md), 001–007, 023, 028, 063–064. Önkoşul, var olan revision ve evaluator modelini korumak | Hangi beklentinin nasıl sınandığı veya açıkta kaldığı | Gate, yeni evaluator veya anlamsal doğruluk değişmez | 6–10 gün |
| 2 | PV-03A2 — Argument-Bound Ordered Call Evaluator, AG-GAP-005. Ayrı ve sınırlı paket, implementasyon için ayrıca onay gerekli | PV44, PV58, H11 ve meşru ters kontrollerde ordinal kanıt | Tam dataflow, oturumlar arası küresel zaman | 4–7 gün, ayrıca onaylı |
| 3 | PV-03B, 008–013, 031, 056, 058–061. A kapsamını mevcut kararlarla yan yana koy | Assertion, kanıt, görev kapsamı, davranış ve kapı ayrımı, müşteriye düzeltme adımı | Eksik ledger üretmez. Önceki freeze'e istisna eklemez | 5–8 gün |
| 4 | PV-03C, 015–016, 023, 045. Etiketleme A öncesinde başlayabilir. Ölçüm A/B sürümleri sabitlenince | Bağımsız görevlerde gözden kaçan açıklar, gereksiz uyarılar ve insan yükü | Genel framework veya müşteri başarısı | 5–9 gün ve dış gözden geçirme |
| 5 | İlk gerçek pilot, 020–021, 029–035, 047–053. A/B kullanılabilirken, C ile birlikte | İzinli gerçek görev, düzeltme ve yeniden kullanım | AG-075 tek ekipte kapanmaz | [Pilot eşikleri](pilot.md) |
| 6 | Model deneyi gerekiyorsa 023–025, 065. Önce veri izni ve ölçüt | Deterministik öneriye göre ek yarar ve maliyet | Otomatik beklenen sonuç veya bağımsız güvenlik onayı | 4–8 gün, ayrı izin |
| 7 | S5-03 ve S5-04, 026, 033, 063. A çıktısı ve kararlı öneri kimliği | Riskten taslağa izlenebilir geçiş, fixture ve oracle diff incelemesi | Otomatik insan onayı veya release | Birlikte 10–18 gün |
| 8 | S5-05 yalnız ek değer kanıtı varsa. S5-06 destekli profilde uçtan uca ürün kabulü | Hakem katkısı, düzeltme sayısı ve tekrar edilebilir yolculuk | Müşteri ödemesi veya tam production güveni | 4–8 + 5–9 gün |
| 9 | Sprint 6 ve AG-100–103. Ölçülü talep, güven sınırları ve genişletme maliyeti | Baseline önerisi, yeni entegrasyon veya dağıtım ayrı kararlarla | Otomatik promotion veya sınırsız tenant yetkisi yok | Talep sonrasında boyutlandır |

## Karar noktaları

- **A öncesi** yeni platform işi gerekmiyor. 008, 041, 042, 046 ve 066–068 için kanıtlanmış kontroller regresyon çıkış şartı. Kapıdan önce coverage eksikliği ile zorunlu kanıt eksikliğinin ayrı kalması tasarım önkoşulu. Korumanın gerilediği gösterilirse ilgili küçük düzeltme önce gelir.
- **A ile B** aynı kayıt ve ekran bileşenini kullanabilir. A koşu öncesi kapsamı, B koşu sonrası sonucu yorumlar. Yeni repository yerine scenario snapshot, mevcut assertion kimlikleri, EvidenceAssessment ve kayıtlı raporlar kullanılır. Tek bir model tabanlı güven puanı yok.
- **C öncesi** yeni görevlerin beklenen davranışını, kullanıcı oracle'sını ve karşılaştırma politikasını ayrı kilitle. Önerilen ilk set en az üç profilde 24 yeni görev, yarısı doğru veya meşru varyasyon. Bunları geliştirme ve kör değerlendirme olarak baştan ayır. Aynı şablonun varyantlarını iki tarafa bölme. Kullanıcı/ikinci hakem yoksa bağımsızlık iddiası yok. 36 kaçış, dokuz iyi varyasyon, B10/B23/B25 ve yedi kanıt vakası regresyon setinde kalır.
- Ayrı ölçümler kapsam açığı TP/FP/TN/FN, yanlış eşdeğerlik, zorunlu kanıt yokken izin, yanlış ret, doğrulanmış ihlal, çekimserlik, süre ve manuel düzeltme. Ölçülemeyene boş değer. Destek dışı, altyapı arızası, bilinmeyen ve kararsız tüm vakaların kimlikleri ile toplam ve değerlendirilebilir paydaları yayımlanır. Yeni veri olmadan hedef oran ilan edilmez.

## Model karar deneyi

Eski gerçek Gemini deneyi provider bağlantısını gösteriyor. Mevcut advisory.v1 yalnız bağlı bir risk için iki kontrol türünden seçim istiyor. Aynı cevabı gerçek modelden almak semantik katkıyı sınamaz. Deney için önce deterministik kartların gerçek kullanıcının hangi işini eksik bıraktığı belirlenmeli.

1. PV-03C sonrasında veya ayrı kör etiketler hazır olduğunda tek sentetik snapshot için kural tabanı, mock ve ayrı izinli gerçek model kolunu karşılaştır. S5-03 için gerçek servis zorunlu değil. Kural tabanından draft köprüsü değer veriyorsa model beklenmez.
2. Ayrı deney sözleşmesi aynı kanıt kimliklerinden gerekçe ve test hedefi seçebilir. Uydurulmuş özne, kaynak, yetki, confidence ve oracle reddedilir. Kaynak metni, açıklama, endpoint, kullanıcı çıktısı, credential ve özel rapor yok. Gizlilik için yalnız sentetik allowlist, enjeksiyon canary ve gönderim öncesi açık inceleme. Sağlayıcı ve saklama profili ayrı onaylı.
3. Yerel kontrollü planın aday tavanı 12 tek çağrı, istek başı 2048 toplam ve 128 çıktı token, kampanya için en çok 24576 token ve 60000 microUSD. Bunlar fiyat veya uygulanabilirlik taahhüdü değildir. İstek içi 1024 token rezervasyon adımı, sağlayıcı tokenizer'ı, fiyat, gerçek çıktı boyu ve toplam bütçe sınırı ayrıca kontrol edilmeli. Sığmayan istek durur. Sessiz limit artırımı, fallback veya tekrar yok.
4. Kör değerlendiriciye öneri kaynağını göstermeden yeni doğru ayrım, uygulanabilir test, uydurma oranı, kaçan ve fazla öneri, insan düzeltmesi, gecikme ve maliyet ölç. İlk 12 çağrı fizibilite sağlar. İstatistiksel üstünlük iddiası yok. Desteksiz kritik öneri, izin dışı veri ya da bütçe ihlalinde deney durur. Ölçülebilir yarar yoksa deterministik yol korunur.

## Ayrı paketler ve ertelenebilir işler

| Sınır | Tetikleyici | Küçük ilk adım |
|---|---|---|
| 029 özel kanıt akışı | Pilotun güvenlik veya manuel iş yükü sorunu | [Mevcut tasarımı](../runner-owned-observation-design.md) kullan. Önce uygun çift öner, sonra ayrı izinle kısa ömürlü runner aktarımı. Controller onayı provider onayı sayılmaz. |
| 036–045 güvenilirlik | Aynı hata güncel sürümde yeniden oluşur veya pilotu durdurur | Ayrı faz süreleri, redakte hata kodu, tekil kimlik. Otomatik rerun veya eşik artırma yok. |
| 014 dış etki | İş kararı gerçekten uzak commit gerektirir | Yalnız izinli staging ve bağımsız receipt. Tüm sağlayıcılara genelleme yok. |
| 017–022 kapsam | İkinci gerçek ekip aynı destek açığını bildirir | Tek framework için bağlama prototipi. n8n, tam routing veya altı adapter topluca yapılmaz. |
| 047–055 platform | Ölçülen kapasite veya imzalı müşteri şartı | CLI şablonu, manuel mutabakat ve tatbikat önce gelir. GitHub App, SSO, managed pool ve otomatik ödeme sonraya kalabilir. |

**Durdurma kuralı.** Bir açık kayıt seçilen müşteri profilinin doğruluğunu, mahremiyetini veya çalışabilirliğini etkilemiyorsa gelişimi durdurmaz. Sözleşme dışında kalan davranış açıkça hariç tutulur. P0 karar veya veri sınırı ihlali kapsam içinde yeniden üretildiğinde ilgili pilot durur. Bu belge ROADMAP.md dosyasını veya mevcut release kapısını değiştirmez.

Plan sırası PV-03A → PV-03A2 → PV-03B → PV-03C. PV-03A2, AG-GAP-005 için ayrıca onaylanacak sınırlı evaluator paketidir. PV-03A tek başına tarihsel yanlış ALLOW vakalarını çözmez.
