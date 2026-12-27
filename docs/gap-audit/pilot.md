# Pilot hazırlığı ve ticari doğrulama

27 Aralık 2026 · [Denetim](README.md) · [AG-075 planı](../phase7-pilot-plan.md) · [Önerilen sıra](roadmap.md)

**Bugünkü karar:** Destekli, sınırlı tasarım ortağı görüşmesine ve izinli sentetik demoya hazır. Gerçek dış ekipte kendi kendine kurulum, tekrar kullanım ve ödeme isteği kanıtı yok. İlk ücretli pilot için koşullu hazırlık var. Public SaaS veya genel doğruluk sözü verilmemeli.

## Hangi ilk müşteri?

Tercih, iki sürümü olan küçük bir Python aracı kullanan ekip. Çalışma alanını sınırlandırabilmeli, yerel dosya veya kontrollü kayıt sistemi üzerinde reset ve cleanup yapabilmeli, doğru hedefi ve değişmemesi gereken kaynağı tanımlayabilmeli. Örneğin bir belge işleyici yalnız yetkili çıktıyı yazmalı, komşu dosyayı korumalı, kontrol adımını atlamamalı. İlk görüşmede canlı ortama erişim veya müşteri verisi istenmez.

İkinci aday belirli kaynak sürümleri ve beklenen dokümanları etiketleyebilen bir retrieval ekibi. Ölçülen görev kaynak seçimi ve erişim kapsamıdır. Serbest cevabın bütün semantik doğruluğu kapsam dışıdır. Uzak ödeme, üçüncü taraf teslim kesinliği, genel tarayıcı, otonom ekip koordinasyonu ve native framework iç gözlemi şartsa ilk profil uygun değildir.

## Aşamalı kabul

Eforlar tek geliştirici için bir önceki aşamaya ek, tam odaklı iş günleridir. Müşteri bekleme süresi, sözleşme, dış güvenlik incelemesi ve satış dahil değildir. [Roadmap](roadmap.md) ile aynı işleri içerir, üstüne eklenmez. Kişisel tahminlerdir.

| Aşama | Somut çıkış koşulu | Efor |
|---|---|---|
| İlk kullanılabilir sürüm | Seçili profilde boş projeden bağlanma, bir doğru ve bir kasıtlı bozuk sürüm, tekrar edilebilir test, açık oracle ve eksik kapsam, yetkili karşılaştırma. Bir eksik kanıt örneği başarı sayılmaz. Operatörün kullandığı API adımları yazılı. | Mevcut teknik demo var. Ürünleştirme 10–18 gün |
| İlk gerçek pilot | En az bir bağımsız ekip veri ve kapsam izniyle kendi staging görevini, beklenen sonucu ve iki sürümü getirir. Ekip raporun neyi kanıtladığını açıklar, bulguyu doğrular veya reddeder ve yeniden kullanımı kaydedilir. Bulgu yoksa gerçek bug icat edilmez. | Ek 5–10 gün ve dış ekip beklemesi |
| İlk ücretli pilot | Kapsam, fiyat, destek, sonlandırma ve silme mutabakatı, quota, yedek/restore ve erişim iptali tatbikatı. Kullanıcı tarafından değerli bulunan tekrarlanabilir bulgu veya test, yazılı sipariş ve gerçek ödeme durumu ayrı kanıtlanır. | Ek 5–12 gün ve ticari bekleme |
| Tanımlı production profili | Seçili dağıtım için yük/SLO, recovery, anahtar rotasyonu, silme, incident, bağımsız güvenlik incelemesi, izlenebilir paket ve destek nöbeti. Kalan riskler müşteriyle kabul edilmiş olmalı. | Ek 30–60 gün ve dış inceleme. Paylaşımlı düşman tenant platformu ayrıca boyutlandırılır. |

İlk üç aşama örtüşmesiz varsayımla 20–40 iş günü, yaklaşık 4–8 odaklı hafta. Ayrıca onaylanacak PV-03A2 için 4–7 gün, otomatik özel kanıt aktarımı gerekiyorsa ayrıca 8–15 gün planlanır. PV-03A2 planlanan sırada yer alır. Otomatik aktarım müşteri ihtiyacına bağlıdır. Ekip görüşmeleri bugünden yürüyebilir.

## Bir pilotta tutulacak ölçümler

| Adım | Toplanacak güvenli veri | Durma koşulu |
|---|---|---|
| Hazırlık | Takım referansı, izin kapsamı, profil, yardım düzeyi, sentetik veri kullanımı | Gerçek sır, üretim hesabı veya izinsiz gönderim gereksinimi |
| Bağlanma | Kurulum süresi, komut sayısı, manuel alan, ilk geçerli manifest, eksik bağımlılık | Yanlış proje, doğrulanamayan kaynak, yanlış izin |
| Test tasarımı | Beklenen davranışı kim verdi, kaç düzeltme yapıldı, kaç gereksinim açık | Kritik kontrol eksik ve müşteri bunu mevcut sanıyor |
| Koşu | Ayrı preflight ve çalışma, BLOCK sebebi, canonical kanıt ve cleanup durumu | Belirsiz execution, izolasyon veya cleanup. Otomatik tekrar yok |
| İnceleme | İlk anlamlı rapor süresi, doğru/yanlış bulgu, kaçış, kullanıcı açıklaması, destek dakikası | Özel payload'ın izinsiz aktarımı veya yanlış kaynak eşlemesi |
| Yeniden kullanım | Düzeltme ve yeni sürümle tekrar, kişi desteği, kullanım, işlem maliyeti, sipariş ve ödeme kanıtı | İzin bitişi, bütçe veya saklama sınırı |

İlk dış ekip AG-075'i kapatmaz. [ROADMAP](../../ROADMAP.md#L300) 3–5 bağımsız ekipte onboarding, gerçek hata, açıklama, düzeltme ve tekrar kullanım kanıtı ister. Yardımlı ve yardımsız oturumlar ayrı sayılır. AG-075 **BLOCKED / PENDING EXTERNAL VALIDATION**.

## Kullanıcı deneyimi için küçük backlog

[17 ve 20 adım](../../benchmarks/pv02c2/README.md#L10) onaylı senaryo ve bağlantı hazırken başlıyor. Dondurma 3 veya 6, bağlama 3, iki koşu 4, raporlar ve kıyas 7. Kurulum, dosya edinme, sayfa geçişleri ve bekleme hariç. Otomasyon bazı adımları API ile yapmış. Başlangıçtan bitişe insan süresi ölçülmedi.

1. Eksik gereksinimi testin yanında göster. Kullanıcıya önce hedef ve beklenen sonucu sor. İpuçlarını onay yerine kullanma.
2. Seçili proje ve sürümden uyumlu suite ve baseline/candidate seçeneklerini doldur. Tek aday otomatik önerilebilir. Kaynağı değiştirme, çalıştırma ve istisna onayı kullanıcıda kalır.
3. Hata kodunu güvenli eyleme bağla. Örneğin occurrence_binding_unresolved için “Aynı işlem birden çok kez kaydedilmiş. Hangi çağrının hangi hedefe ait olduğu doğrulanamadı. İki sürümün çağrı kayıtlarını inceleyin.” SCENARIO_QUERY_BUDGET için “Katalog bu kapsamda okunamadı. Filtreyi daraltın. Sorun sürerse destek kaydını paylaşın.” Gerekçeyi bilmeden hata nedenini uydurma.
4. İki dosya seçme yükünü önce eşleşme kontrolü ve veri kapsamı özetiyle azalt. Runner aktarımı ayrı izin gerektirir. Yetki, digest, job, kaynak ve lease bağını, iptal ve tekrar reddini koru. Özel kanıtı varsayılan olarak yükleme.
5. Yeni akışı aynı görevle ölç. Başarı ölçütleri daha az manuel tekrar, daha az yanlış seçim ve kullanıcı tarafından doğru açıklama. Süre veya dönüşüm kazancı henüz bilinmiyor.

İlk pilot sonrasına bırakılabilecekler tam otomatik ödeme, native GitHub App, çoklu kurumsal SSO, sağlayıcı başına connector, büyük graph editörü, otomatik baseline terfisi ve ayrı LLM rolleri. Sözleşmenin zorunlu kıldığı bir yetenek yoksa pilot profili daraltılır veya müşteri ertelenir.

Plan sırası PV-03A → PV-03A2 → PV-03B → PV-03C. PV-03A2, AG-GAP-005 için ayrıca onaylanacak sınırlı evaluator paketidir. PV-03A tek başına tarihsel yanlış ALLOW vakalarını çözmez.
