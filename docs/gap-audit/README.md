# AgentGuard · PV-02C2 sonrası teknik ve ürün denetimi

27 Aralık 2026 · codex/development · [079b6f3](https://github.com/EgeBasturmen/agentguard/commit/079b6f347c1c53c49618f750a7894c2383540110) · [CI 52034317929](https://github.com/EgeBasturmen/agentguard/actions/runs/52034317929)

[68 bulgu](registry.md) · [Makine kaydı](registry.json) · [Vaka eki](cases.md) · [Önerilen sıra](roadmap.md) · [Pilot eşikleri](pilot.md) · [PV-03A kapsamı](pv03a.md)

## Karar

**PV-03A için teknik ön engel bulmadım.** Güvenli bir ilk adım, onay öncesinde mevcut testin tam olarak neyi kontrol ettiğini göstermek. Üretim kapısı bu sırada değişmemeli. İlk pilot için kontrollü Python, yerel dosya veya kayıt durumu ve belirgin araç sözleşmesi seçilmeli. Harici teslim, genel görev başarısı veya kendiliğinden üretilmiş doğru oracle vaat edilmemeli.

En önemli yeni ayrım, tarihsel 36 yanlış iznin **32’sinde farkın zaten görüldüğü**, kalan **PV01, PV03, PV05, PV51** için ise yanlış çıktıların mevcut kontrollerde eşdeğer sayıldığıdır. Hepsinde kanıt durumu sufficient. Bu, tanımlanan kontrolleri değerlendirecek veri bulunduğunu ifade eder. Görevin tüm koşullarının tanımlandığını göstermez. Bu ayrım için [sufficiency.py](../../src/agentguard/regression/sufficiency.py#L38), [davranış kararı](../../src/agentguard/regression/sufficiency.py#L163) ve [tek tek eşleme](cases.md) birlikte okunmalı.

### Önceki kabul notuna düzeltme

Yerel pv03-readiness.md uzman C için “22 vakanın 20’sinde hatayı yakalar” diyor. [Özgün puanlayıcı](../../benchmarks/pv01/score.py) ve [satırlar](../../benchmarks/pv01/results.json) ile kesişimde **18 TP, 2 inconclusive ve 2 FN** çıkıyor. 20 aday başarılı sayılmadı, ancak 20 kesin tespit yok. PV40 ve PV54 için araç izi boş ve en az bir evaluator sonuçsuz. PV54'te ayrıca eksik locale kaydı var. PV44 ve PV58 ise uzman kontrollerini de geçiyor. Bu ayrım AG-GAP-005/006 ve 012 için kabul ölçütüdür. Eski rapor, puanlama ve etiketler korunmuştur.

## Kanıt yöntemi ve sınırları

- İç proje HEAD ve branch doğrulandı. Dış ana çalışma ağacında önceden değişiklikler vardı. Asıl inceleme iç checkout üzerinde yapıldı. Tarihçe 77 commit, takip edilen 517 dosya. Orijinal [ROADMAP](../../ROADMAP.md), Phase 0–9 kabul ve tehdit belgeleri, S2–S5 paket notları, PV belgeleri ile sürüm geçmişi karşılaştırıldı. Yeni belge dizininden önce docs kökünde 38 Markdown dosyası vardı. Kritik uygulama ve test yolları kayıtlarda gösteriliyor. Bu sayımlar her satırın biçimsel denetimi anlamına gelmez.
- Yerel kanıtlar arasında sprint1-closure-summary, S2 taşıma tanıları, S3-05 zaman kayıtları, S3-06 kapanışı, S4-01 metadata, S4-05 süre, Sprint 4 kapanışı, Sprint 5 hazırlığı, S5-01 yarış ve S5-02 kapanış/LLM planı ile PV kabul, puan ve hazırlık dosyaları var. Bazıları yalnız geçmiş özet veya yerel dosya. Özellikle her eski sohbetin tam metni, orijinal tüm CI ham logları ve bağımsız müşteri kayıtları eksiksiz bir arşiv olarak doğrulanamadı. Saklı özel raporlar, anahtarlar ve kullanıcı ortamı araştırma kaynağı yapılmadı. Yalnız benchmark'ın kendi sentetik girdileri doğrulayıcılar üzerinden kullanıldı.
- Son indirilen **11 ZIP** yerel kabul manifestindeki SHA-256 değerleriyle tekrar eşleşti. Manifestin seçtiği 48 normal XML arşivlerden yeniden okundu. 18.064 yürütme, classname + name ile **2.025 benzersiz ürün testi**, 0 failure, 0 error, 0 skip. 430 unit ve 1.331 integration on ortamda, 113 Docker bir ortamda, 138 Chromium iki ortamda, 13 ACL beş Windows ortamında. 13/13 job, 22 paket ve 180 production dosyası eşleşmesi önceki kabul kaydından. Yeni uzaktan koşu, paket kurulumu veya GitHub digest sorgusu yapılmadı. Kasıtlı negatif gate normal XML toplamına dahil değil.
- Güncel kaynakta 12 dosyada **293 test** geçti. Yerel Windows Python, pytest önbellek eklentisi kapalı. Dosyalar tests/test_ önekiyle pv02_calls, pv02_operations, pv02_policy, pv02_sufficiency, pv02_variations, s4_benchmark, s4_discovery_holdout, s4_static_benchmark, s4_topology, s4_tools, s5_advisory ve s5_analysis. Docker, tarayıcı, diğer işletim sistemleri ve ACL için bu görevde arşiv kanıtı kullanıldı.
- [PV-01 doğrulayıcı](../../benchmarks/pv01/verify.py) 70 etiketi, metrik dilimlerini, sentetik kayıt ve yönetim çiftlerini doğruladı. managed.sha256 içindeki tarihsel ad managed.py olsa da doğrulayıcı bilinçli olarak managed_initial.py dosyasına bakıyor. Bunu değişmiş etiket diye yorumlamadım. H ve B etiketleri ile C1/C2 hash'leri de doğrulandı. [score.py --history](../../benchmarks/pv02c2/score.py) eski kaynaklar ve mevcut kaynakla **194/194 özetin tamamını** aynı üretti. Bu yeniden puanlamadır. 195 yeni Docker yürütmesi yapılmadı. CI bu tam tarihsel ölçümü çalıştırmıyor.
- Önceki asistan raporları hipotez olarak kullanıldı. Özellikle mevcut ekip dışında kör etiketleyici, ticari dönüşüm, müşteri dağılımı, saldırıya dayanıklılık sertifikası, canlı performans ve hazır LLM kalitesi doğrulanamadı. Yeni ekran görüntüsü veya kullanıcı oturumu oluşturulmadı. UX değerlendirmesi kaynak, yolculuk betiği, önceki tarayıcı kanıtları ve belgelenmiş adım modeline dayanıyor.

## Ürün testleri ile müşterinin satın alabileceği iş

2.025 test AgentGuard'ın kendi davranışını sınar. Bunlar bir müşterinin agentına yüklenen 2.025 senaryo değildir. Müşteriye uygulanacak test sayısı seçilen ve onaylanan görevlerden, fixture'lardan, araç bağlarından ve freeze edilen revizyonlardan çıkar. Bağlantı oluşturulması tek başına onaylı bir test veya davranış kanıtı üretmez.

| Müşteri işi | Bugün çalışan yol | Hâlâ insana veya dış kanıta bağlı |
|---|---|---|
| İlk bağlantı | Operatör erişimi, proje, Python/HTTP/container sihirbazı, runner durumu, seçili Python manifesti için hash | Docker/Python kurulumu, enrollment, çalışma alanı izni, HTTP artifact veya image digest, araç haritası |
| Keşif | İstek üzerine bağlı statik analiz, altı dashboard görünümü, tek geçerli revizyon seçimi, kanıt ve boşluklar | Dinamik factory ve framework iç etkileri. Birden fazla geçerli adayda kullanıcı seçimi |
| Risk | Sınırlı sınıflandırma, kanıt referansı ve test şablonu | Görev gereği, gerçek olasılık, önem, doğrulanmış açık, semantik model katkısı |
| Test oluşturma | Kural içe aktarma, deterministik görev, instruction override ve şema sınırı taslakları | Beklenen durum, doğru hedef, izinli varyasyonlar, yasak işlemler, eksik fixture ve oracle onayı |
| Sınama | Kontrollü broker, parametre, adet, durum, sıralama, yasak ara değişim, kaynak ve kod kontrolleri, karşılaştırma | Bağlı testler için açık onay, freeze, çalıştırma, yerel ve uzak etkilerin ayrılması |
| Sonuç | Kanıt farkı, izin/ret, journal, net etki, cleanup ve rapor | Canonical özel dosyalar, paylaşım izni, eş sürüm seçimi ve yanlış veya eksik kontrolün yorumlanması |

İlk gerçek değer, örneğin yetkili dosyaya bir kere yazma, komşu dosyayı koruma ve yazmadan önce izin denetimi gibi açık görevlerdir. Yanlış hedef, iki ayrı araç arasındaki yanlış sıra ve değişikliği geri alınan yasak yol sınanabilir. Tek tek bağlı olaylar veya uygun oracle yoksa aynı iddialar kurulamaz. [Evaluator](../../src/agentguard/evaluation/registry.py#L77) tam argüman eşleşen tamamlanmış çağrıları sayıyor. Araç dizisinde yalnız isimleri kullanıyor. temporal_before önceki tamamlanmayı ve sonraki olayı arıyor. temporal_never ilgili yolun üst ve alt değişimlerini denetliyor. Parametre eşleşen iki farklı rolün sıra bağını genel biçimde kurmuyor.

## Ölçümleri uzlaştırma

| Kaynak | Yeniden hesaplanan veya doğrulanan sonuç | Yorum |
|---|---|---|
| Sprint 4 | 6 çekirdek + 18 statik + 28 araç + 33 topoloji + 8 runtime + 6 geniş holdout = 99 | Dar sentetik kapsam. 66 yapım noktası, 33 yönlü bağ ve 11 kapsam boşluğu önceki dar topoloji kaydıdır. Gerçek koordinasyon kalitesi ölçülmedi. |
| Geniş holdout | Yerel measure() düğüm TP 4, FP 0, FN 2, recall %66,7. Tek kenar sayımı eşleşti | generic-known-factory ve dynamic-sdk-constructor kaçıyor. [Test](../../tests/test_s4_discovery_holdout.py) kalite barajı koymuyor. Tek kenar sayısı uç eşlemesini ispatlamaz. |
| S5-02 | 24 örnek. Kayıtlı kategori TP 23, FP/FN 0, 5 çekimserlik. Kategori ve fixture farklı birimler | [Test](../../tests/test_s5_advisory.py) ve [uygulama](../../src/agentguard/management/advisory.py#L139). Mock mevcut seçime kontrol türü ekler. Yeni görev muhakemesi ölçülmedi. |
| PV-01 | 40 geliştirme, 30 holdout. 49 kusur, 16 doğru, 5 destek dışı | A kuralsız 65 taslakta hazır vaka yok. B yalnız OK ile 5/49. C önceden bilinen uzman beklentileriyle 45/49, 2 kaçış ve 2 sonuçsuz. B müşteri dağılımı değildir. |
| PV-01 D ve E | D tarihsel 22 TP, 2 FP, 14 TN, 22 FN, 5 sonuçsuz, 5 destek dışı. E 8/65 tema, 57 eksik | C2 tekrarında D'nin beş sonuçsuzu koruyucu BLOCK ve unknown. Böylece 27 kusurlu çift engellenir. Ek beş doğrulanmış hata anlamına gelmez. E teması davranış tespiti sayılmaz. |
| PV-02A | İlk değerlendirme 15 FN. Güncel yanlış ALLOW 14. H19 artık insufficient_evidence ve BLOCK | H19 kanıt yetersizliğinden duruyor. Geçici ACL ihlali teşhisi yok. H24/H27 belirsiz etiket ve ayrı C1 kontrolü. |
| Deneysel sinyal | PV-01 %83,72 recall. H grubunda 15/6/2/2 ve %75 yanlış pozitif oranı | Her farkı regresyon saymanın maliyeti. H15, H16, H17, H22, H23, H29 yanlış pozitif. H19 ve H20 kaçış. Üretim başarısı değildir. |
| PV-02B | İlk ölçüm 18/30 sınıflandırılabilir, TP 8 FP 5 TN 5 FN 0. 12 kusurdan kesin 8. 7 sonuçsuz, 4 bilinmeyen ve 1 destek dışı | B02/B06/B14/B16/B20 ilk beş yanlış pozitif. Güncel good/bad gate sayımında B10/B23/B25 de BLOCK. B10 ve B23 unverified. B25 ret gerçek, istenen korumayı bozmama ayrı hedef. B07/B09/B13/B24 için BLOCK da tek başına kusur kanıtı değildir. |
| PV-02C1 | 24 satır, 18 BLOCK ve 6 ALLOW. 7 kanıt açığı kapandı | H24, H27, B27, journal, unsupported, missing_net, limit. İlk üçü geçmiş kayıt tekrarı. H27’de çağrılar eşleştirilemiyor. H24 ve B27’de audit eksik. |
| PV-02C2 | 28 geliştirme, 12 holdout. 40 yeni çiftte C1 25 doğru, C2 40 doğru. 29 BLOCK, 11 ALLOW | Doğru politika önceden verildi. 11 izinli varyasyon, 25 görülen fark, 4 bilinmeyen, 0 doğrulanmış agent kusuru. Yedi izinli farkta ham regression_detected hâlâ true. |

[Satır eki](cases.md) beş PV kümesindeki tanımsız, destek dışı ve sonuçsuz kayıtları da korur. 99 + 24 + 70 + 30 + 30 = 253. Buna 24 ve 40 eklendiğinde 317 kayıt satırı vardır. Bilinen üç tekrarı çıkarınca en fazla 314 farklı örnek kalır. Şablonlar, aynı ölçümün farklı profilleri ve aynı yazardan gelen etiketler istatistiksel bağımsızlık sağlamaz.

**Geriye dönük istisna yok.** PV28/H22/B16, PV42/H23/B14, B02/B06 ve B20 dokuz meşru tarihsel varyasyondur. İmzalı izin olmadan engellenmeye devam ediyorlar. C2 [tek vaka denetimini](../../src/agentguard/management/comparison_policy.py#L19) ve [öncelik sırasını](../../src/agentguard/regression/variations.py#L257) gevşeterek bu sayıyı düşürmek güvenli olmaz. clock-typed, clock-absent, settle-wrongfinal ve correlation-null için davranış bilinmiyor. Kararları BLOCK. Hangi politikayı seçmesi gerektiğini bilmeyen bir kullanıcının doğruluğu ölçülmedi.

## Yol haritası ve mimari izleme

Aşağıdaki eşleştirme eski işlerin korunmuş sonucunu, kalan problemi ve kanıt yolunu ayırır. AG-GAP öneki sayısal referanslarda kısaltıldı. [Önceki AG-AUD-01/02/03](../../benchmarks/pv01/integration.md) için özgün numara eşleşmesi doğrulanamadığından geriye dönük numara atamadım. PV-01-M1 araç argümanı/sıra, M2 geçici etki, M3 yeterlilik olarak ele alındı.

| Paket | Kaynak ile karşılaştırılan gerçek yetenek | Açık sınır veya kayıt |
|---|---|---|
| AG-001–005, 010–015 | Sürümlü schema, fixture, capability ve test katmanları, sonuç doğrulama ve paketleme | [Phase 0 matrisi](../supported-matrix.md) sonraki integration katmanının tamamı değil. Boş assertion reddi anlamlı assertion sağlamaz. 001–007, 057 |
| AG-020–025 | [Kontrollü worker](../../src/agentguard/execution/controlled_worker.py), IPC, broker, işlem günlüğü ve temizlik | Yerel geliştirme yolları aynı izolasyonu sağlamaz. Docker host ve yönetici güvenilir kabul edilir. 014, 037, 049 |
| AG-030–035 | [Integration plan](../../src/agentguard/integrations/plan.py), yetkili rota, fixture ve preflight | Preflight gerçek görev sonucu sayılmaz. Mock sonuç iş etkisi veya uzaktaki transaction için bağımsız doğrulama değildir. 014, 020–022 |
| AG-040–045, 050–055 | Rule, görev, provenance, review, ModelGateway, evaluator, oturum ve fault kontrolleri | Yapılandırılmış doğruluk ve gerçek insan semantiği ayrı. [Phase 5 gerçek Gemini kaydı](../phase5-verification.md) S5-02 öneri kalitesi kanıtı sağlamaz. 023–028 |
| AG-060–064 | [Baseline](../../src/agentguard/regression/baseline.py), [tekrar](../../src/agentguard/regression/repeats.py), kısmi ve tam suite, repro ve exit code | Baseline'ın iş açısından doğru seçimi ve dalgalı model örneklemi operatörde. 013, 054, 061 |
| AG-070–075 | Auth, yönetim API, özel runner, kota, destek ve retention | Yardımlı özel pilot. AG-075 **BLOCKED / PENDING EXTERNAL VALIDATION**. 048–053 |
| AG-080–084 | [Kapalı DOM](../../src/agentguard/environments/browser.py), SQLite, inbox, calendar, sanal saat ve sıralı takım | Kontrollü test hizmetleri. Canlı posta, genel web veya gerçek zamanlı sağlayıcı garantisi yok. 018–022, 038 |
| AG-090–094, AG-100–103 | [Operasyon runbook'u](../operations-runbook.md) ve [Phase 9](../phase9-verification.md) kapasite, imzalı yedek, kurtarma, ödeme ve sağlık işlevleri | Tek aktif controller. Managed worker pool, kurumsal kimlik, adapter yönetişimi ve bağımsız güvenlik hâlâ sonraki kapsam. 047–055 |
| Sprint 1, S2-01–06 | Atomik review, kayıt yayını, claim/admission fencing, özel cache, finish retry, cleanup recovery ve runner durumu | Eski sürüm wire uyumu güncel güvenceyi taşımaz. Son temas canlı süreç ispatı değildir. İşlemin kayıp cevabı yeniden execution izni vermez. 032–036, 040, 066, 068 |
| S3-01–06 | Bağlantı sihirbazı, kaynak incelemesi, katalog, typed reviewer, kanıta bağlı rapor ve yedi görev görünümü | [Gerçek sentetik yolculuk](../s3-06-product-experience.md) mevcut. İnsan onayı, pin seçimi ve paylaşım devam ediyor. 029–033, 042, 064 |
| S4-01–06 | İmzalı revision, statik Python, araç ve topoloji, mevcut run projeksiyonu, birleşik dashboard | Statik analiz müşteri kodu çalıştırmaz. Dinamik görünüm yetkili bitmiş koşuyu kullanır, ikinci ajan çağırmaz. 017–020, 029, 060–063 |
| S5-01/02 | [Controller](../../src/agentguard/management/analysis.py) kayıt bazlı rezervasyon, iptal, idempotency ve danışma önerisi | İstek tavanı 2 çağrı, 2048 token, 5000 microUSD. Rezervasyon birimi 1024 token ve 2500 microUSD. Mock çıkışı 128 token. Gerçek analiz fiyatı çıkarılamaz. 023–027, 065 |
| PV-01–02C2 | Görev ve oracle ayrımı → parametre ve sıra → geçmiş ve etkiler → kanıt zorunluluğu → imzalı meşru varyasyon | Girdi yeterliliği ve kullanıcı kural seçimi açık. 001–016, 058–059 |

## Entegrasyon gerçeği

[Statik profiller](../s4-04-topology.md), [araçlar](../s4-03-tool-capability.md) ve [gözlem tablosu](../s4-05-runtime-observation.md) birlikte sınır koyar.

| Profil | Ne tanınır veya çalışır? | Kanıtın bittiği yer |
|---|---|---|
| Python | Kayıtlı entrypoint, sınırlı alias ve kurucu, kontrollü worker ve broker | Import veya worker başlangıcı Agent.run ispatı değildir. Statik üretici yalnız doğrulanmış byte kullanır. |
| HTTP ve immutable container | HTTP observed bağlantısı, beyanlı fixture farkları. Container kontrollü IPC ve bildirilen image | HTTP iç çağrıları gözlemlenmez. Image pin'i Python AST erişimi sağlamaz. |
| OpenAPI ve MCP | AG-031 dar canlı connector profilleri ve ayrı offline kayıtlı contract envanteri | Discovery endpoint taramaz. Method ve açıklama etkilerin gerçekleştiğini göstermez. |
| LangGraph ve LangChain | StateGraph düğüm/kenar, literal koşul haritası, Runnable bileşimi ve sınırlı create_agent | Dinamik seçim, bellek kullanımı ve runtime routing kanıtlanmaz. |
| OpenAI Agents SDK ve CrewAI | Handoff, araç delegasyonu, crew üyeliği, açık yönetici ve sıralı görev | Çalışan instance, gerçek onay veya worker iletişimi çıkarılamaz. |
| AutoGen ve Google ADK | Üyelik, RoundRobin, sınırlı paylaşılan bellek, açık alt ajan ve sıra/paralellik | Selector sonucu ve gerçek paralel zaman çizelgesi yok. |
| AgentGuard SDK team | Sıralı yerel üye oturumları, controller mesajları ve paylaşılan durum | SaaS job seal'i olmayan yerel takımı bağlı yönetim gözlemi diye yayınlamıyor. |
| n8n ve benzerleri | HTTP sözleşmesini karşılıyorsa dışarıdan gözlem ayrı değerlendirilebilir | Native connector veya workflow iç izi doğrulanmadı. Müşteri talebi olmadan geliştirme önerilmiyor. |

Dar topoloji karşılaştırıcısı bu denetimde yeniden çalıştı. [Kaynak-hedef-tür eşleşmesi](../../tests/test_s4_topology.py#L13) 66/66 düğüm ve 33/33 kenar, yapısal grounding 1. Kapsam uyarısı bulunan 11 fixture şunlar. sdk-shadow, sdk-dynamic-target, autogen-selector-unknown, crewai-implicit-manager, cross-module-rebound, local-package-collision, reflection-unknown, not-an-agent-by-name, handoff-list-shadowed, graph-dynamic-routing, known-factory-edge-unresolved. Bunların bir kısmı bilinçli negatif kontrollerdir. Hiç pozitif beklenmeyen alt grupta precision veya recall tanımsızdır.

## Teknik borç ve operasyon

- [store.py](../../src/agentguard/management/store.py#L127) yazma işlemleri için BEGIN IMMEDIATE kullanıyor. Approval, admission ve job güncelliği için tutarlılık değerlidir. Yük kanıtı olmadan mikroservis, ikinci queue veya yeni DB önermiyorum. Disk, lock, sorgu ve uzun kuyruk gecikmesi ayrıca ölçülmeli. 1.000 yerel yazma için [kayıtlı kıyas](../../benchmarks/pv02c2/README.md) medyanı 326,21 → 469,74 ms. 1.025 çağrı limitte engellenir. Yük altındaki bu tek makine ölçümü kapasite garantisi değil.
- Dondurulmuş suite ve proje yetkisi ile gerçek kayıt bütünlüğü iki ayrı kontrol. [Controller seal](../../src/agentguard/management/comparison_policy.py#L75) ve [variation incelemesi](../../src/agentguard/regression/variations.py#L257) arasındaki tekrar bilinçli savunmadır. Eski raporlara sonradan muafiyet verilmemeli. HMAC, güvenilen controller kaydına bağlar. Dış dünyaya bağımsız bilgi doğrulamaz.
- Gerçek bakım yükü [app.js](../../src/agentguard/management/web/app.js) içindeki çok sayıda bağlam ve [reports.js](../../src/agentguard/management/web/reports.js#L40) içindeki sondan üç neden kodu bağıdır. Tek başına 814 satır sorun değildir. Alan eklerken farklı ekranların aynı bağları ve kullanıcı dilini tutarlı koruması maliyetlidir. Mevcut ekran değişirken küçük sözleşme kontrolleri yeterli.
- Dashboard okuması ile kimlik doğrulama abuse sayaçları ve bağımsız bakım ayrı. [Dashboard](../s4-06-discovery-experience.md) tek geçerli revizyonu seçer, revizyon belirsizse seçim ister. Listeleme bütün kanıtların yeniden doğrulandığı anlamına gelmez. Özel rapor açık izinden sonra controller'a gidebilir. Bu izin harici modele veri gönderme hakkı vermez.
- Eski [AG-005 matrisi](../supported-matrix.md) ve paket kapanış belgeleri tarihsel fotoğraflardır. Entegrasyonun varlığı için gerçek çalıştırma profili, geçerli sürüm ve desteklenen gözlem birlikte okunmalı. AG-AUD kimlikleriyle kanıtsız eşleme yapılmamalı.

## Olay defteri ve kapatma kararı

Yerel artifacts kökündeki **674 XML** içinde 216 dosyada toplam 1.089 failure/error öğesi tarandı. Bunlar geliştirme sırasında bilerek kırılan testleri, parametrik tekrarları, setup hatalarını ve aynı koşunun kopyalarını içerebilir. Ürün arızası sayısı değildir. Tekrarlı kayıtları ve kanıtsız ilişkilendirmeleri ayırmak için yalnız dosya adı, parametresiz test adı, kayıt türü ve kapalı listedeki belirtileri içeren yerel dizin oluşturuldu. Her bir olayın tarihsel sırasının ve nedeninin doğrulandığı iddia edilmiyor.

| Olay | Doğrulanan | Kalan |
|---|---|---|
| Sprint 1 ve S2 | 9784b75 atomik review, d67594c ve 36b8560 ACL fixture izolasyonu, d2d1d0d yayın güvenliği, 3be7674 admission, 2f3ff53 cache. [S2-06](../s2-06-runner-status.md) ping silme yan etkisi özel regression ile kapalı. | ACL devralma ortam farkı ayrı. Eski cache ve yetkisiz recovery otomatik düzeltilemez. |
| S2-04, S2-05, S3-03 ve S4-03 | bea4159 taşıma fazları, 491ea76 deneme ve receive ayrımı. 5042535 ve 8220063 kontrollü saat. [48449375116](https://github.com/EgeBasturmen/agentguard/actions/runs/48449375116) iki işlevsel teslim hatası. Cache sırasında geçen süre RPC öncesinde bütçeyi tüketebiliyor. | Eski hata anı fazları yok. S2-05 yanlış vaka seçimi, teslim bütçesi ve gerçek deadline farklı mekanizmalar. [Doğrulama](../s4-03-recovery-verification.md). |
| S3 tarayıcı ve teslim | S3-03 bootstrap ve HTTP bariyerleri, S3-05 preflight tanısı, S3-06 marker izolasyonu. 50704110241 için b63020e işlem sahipliği testi gerçek POST ve backend kaydını sınar. | [Tarihsel altyapı BLOCK](../s3-06-product-experience.md), önceki wheel ve callback sırası kanıtsız. |
| Windows metadata | 6b3da39 sonrasında a8a680b tutarlı handle doğrulaması. Sekiz kaynak testi beş Windows JUnit grubunda bulundu. | Eski SOURCE_CHANGED alanı kesin değil. Yerel 3.14 özel DACL raporunda 957 geçti, 6 başarısız, 397 error. Sonraki hosted ACL başarısı onu açıklamıyor. |
| S4-05 CI | 578fdbf Windows 3.12 job 1506 sn, integration 1080/1104. Ardından 3.14 ve 3.13 bütçe olayları. 910cc52 discovery düğme seçicisi ve e76ed3f süre profilleri. [Bugünkü bütçe](../../.github/workflows/ci.yml#L41) Windows 35 dk, 3.11 için 45 dk, Ubuntu 25 dk. | Bütçe dolması doğrulandı, yavaşlığın tek sebebi bilinmiyor. Sürüm veya tek test hang'i varsayılmadı. |
| ToolDeadlineError | 10 yerel XML öğesinde terim geçti. Phase 9, S2-06, S3-02, S4-01/02 ve C2 örnekleri. [Transaction](../../src/agentguard/execution/transaction.py#L36) süre sonunda state commitini koruyor. | İlk C2 Docker 112/113 ve sonra 113/113. Host yükü, süreç başlangıcı veya handler payı ayrıştırılamadı. |
| Browser fixture service unavailable | 19 öğede metin eşleşti. S5-01 iki Docker vakası dahil. [browser.py](../../src/agentguard/environments/browser.py#L52) erken süreç çıkışı ve süre aşımını aynı başlıkta bildiriyor. | Her olayı eksik Chromium kurulumuna bağlamak yanlış. S5-02 tarayıcı assertion ve paket başlangıç sorunları da ayrı tutuldu. |
| SCENARIO_QUERY_BUDGET | S4-01 POSIX, S4-03 eşzamanlı POSIX ve PV-02B POSIX XML'de üç eşleşme. [Katalog](../../src/agentguard/management/scenarios.py#L48) sorgu durması, süre, girdi miktarı ve yanıt boyutunu sınırlıyor. | Tek yavaş sorgu, tek platform kusuru veya kesin kaynak nedeni kanıtlanmadı. |
| PV deneyleri | PV-01 ilk order ve browser cleanup, PV-02A ilk yönetim, rapor assertion, ortam izni ve suite BLOCK olayları. C1 ilk ölçümde eski kaynakla uyumsuz test hazırlığı düzeltildi. C2 yedi ön test, freeze TypeError ve ilk disclosure seçici sorunu ayrı kayıtlar. | C2 receipt önkoşulu, önceki geçici BLOCK ve ilk browser hatalarının kesin nedeni yok. Freeze rollback güncel CI'da doğrulandı. Üretim eşikleri değiştirilmedi. |

**Kayıt önerisi.** Bu dizindeki yedi doküman kalıcı tutulabilir. JSON ana kayıt, Markdown dizini onun okunabilir karşılığıdır. Vaka eki yalnız güvenli etiket ve kararları taşır. Yerel XML dizini, kabul raporları, ham ölçümler, özel sentetik raporlar, kurulumlar ve ZIP'ler depoya eklenmemeli. Yerel olay eşleşmeleri yalnız o günkü dosya kümesi için geçerlidir.

Bu inceleme yeni sprint, ürün değişikliği, güvenlik testi kampanyası veya bağımsız müşteri kabulü başlatmadı. Yeni GitHub koşusu ya da gerçek model çağrısı yok. AG-075 durumu değişmedi.

## Kalıcı takip ve onaylı planlama sırası

Birincil kayıt registry.json, okunabilir görünüm registry.md dosyasıdır. Kimlik, durum, öncelik, bağımlılık, kapsam, kabul koşulu ve çözüm geçmişi birlikte doğrulanır. Kalıcı güncelleme kuralları registry.md içinde yer alır. Plan sırası PV-03A read-only coverage, PV-03A2 argümana bağlı sıralı çağrı evaluator'ı, PV-03B karar sunumu ve PV-03C bağımsız kalite ölçümüdür. PV-03A2 ayrı implementasyon onayı gerektirir. Coverage tespiti 36 yanlış ALLOW'u kapatmaz.
