# AgentGuard · Ürün vizyonu ve ana yol haritası

28 Aralık 2026 · **Onaylanmış ileriye dönük plan** · codex/development · [bdc5e92](https://github.com/EgeBasturmen/agentguard/commit/bdc5e92da97a33ecad01769d027566ff550f9242)

[26 yetenek ve kanıtları](capabilities.json) · [Paketler ve 68 kaydın takibi](delivery.md) · [Destek ve kullanıcı yolu](support.md) · [Kalite, 36 vaka ve AI](quality.md)

## Ürün kararı

**Ürün hedefi.** Kullanıcı ajanı az işlemle bağlar. AgentGuard yetkili teknik yapıyı keşfeder, iş amacını ve eksik beklentileri netleştirir. Ajanın kendi görevine uygun senaryolar, sentetik başlangıç verisi ve beklenen davranış kontrolleri önerir. Kullanıcı kritik kararları doğrular. Sistem testi izole çalıştırır, doğru cevap arkasındaki yanlış işlemi kanıtıyla açıklar ve uygulanabilir bir sonraki adımı gösterir. Sonraki sürümlerde yalnız önceden yetkilendirilmiş kapsamı tekrarlar. Aynı akış araç, belge ve iş akışı profillerine uyarlanır. İlk pilot, geniş vizyonun tek bir kullanım alanını sınar.

**İlk satılabilir iş** iki sürümü olan bir ekibin belirli bir görev için “Aynı yetkili girdide doğru kaynağa, doğru sırada, yalnız izinli değişiklikleri yaptık mı?” sorusunu tekrar cevaplaması. İlk görüşmede ekibin son kaçan hatasını, bugünkü testini, yeniden üretim süresini ve verisini nerede tutması gerektiğini sorun. Aynı hata için yeni kanıt veya daha ucuz tekrar sağlanıp sağlanmadığını ekiple karşılaştırın. İlk gösterim için iki belgeli bir klasör kullanın. Ajan yalnız seçili belgeyi değiştirsin, önce kontrol yapsın, diğerine geçici olarak da dokunmasın. Sonuç ekranında hedef, sıra, yasak değişiklik ve gözlenemeyen dış teslim ayrı görünsün. Bu örneğin iş kurallarını çekirdeğe koymayın. Aynı yapı kayıt, oturum ve araç çağrısına taşınabilir.

Uzun vadeli ürün, AI destekli ajan kalite mühendisliği, test, davranış doğrulama ve regresyon platformudur. Bağlantı ve yetkili keşiften iş bağlamına, riskten senaryo ve başlangıç verisine, bağımsız beklentiden kontrollü koşuya, işlem ve durum doğrulamasından sürüm kıyasına ilerler. Sonraki sürümlerde maliyet ve değişkenlik ölçümü, kanıta bağlı hata açıklaması, öneri ve izinli tekrar eklenebilir. **Automation First — Zero Unnecessary Manual Work** ilkesi, zaten bilinen teknik bilgiyi sistemin taşımasını ve doğrulanmamış iş kararının sahibine sorulmasını gerektirir.

[İlk yol haritası](../../ROADMAP.md) bu amacın kontrol ve izolasyon temelini karşılıyor. Bugün kullanıcıya bu zincirin tümünü teslim etmiyor. Özellikle uygulamanın amacı, kullanılabilir bir test taslağı, kanıtın yeterliliği ve tekrar maliyeti arasındaki geçişler zayıf. Ayrı teslim ve kabul tanımı eksik alanlar arasında iş bağlamı diyaloğu, nedensel teşhis, düzeltme danışmanı ve izinli üretim izleme var. GitHub/GitLab kurulumu, model seçim deneyi, otomatik test bakımı ve çift dil eşliği için de genel plan maddeleri tek başına yeterli değil. Bunların tümü aynı öncelikte değil.

### Kaynakların önceliği

- [ROADMAP.md](../../ROADMAP.md) tarihsel AG kimlikleri ve faz kabulü için asıl kayıt. 001–103 aralığında numarası verilmiş **60** madde var. Aralardaki boşluklar kayıp iş anlamına gelmez. İlk hafta önerilerini güncel sıra saymayın. Bu dosya ileriye dönük sıra ve ürün çıkış koşullarının kaynağıdır. Plan kabulü production implementasyon yetkisi vermez. Çakışmada yayımlanmış kabul kapsamı korunur. Kök dosyanın girişindeki [Güncel ürün yol haritası](../../ROADMAP.md) bağlantısı bu plana yönlendirir. Tarihsel metin aynı kalır.
- [AG-GAP defteri](../gap-audit/registry.json) eksiklik ve çözüm geçmişinin otoritesi. [İnsan görünümü](../gap-audit/registry.md), [vaka eki](../gap-audit/cases.md) ve [eski öneri](../gap-audit/roadmap.md) kendi referanslarında okunmalı. Örneğin 2.025 ürün testi eski denetim anına aittir. [PV-03A](../gap-audit/pv03a.md) kabulü sonrasında 001–004 kısmen ele alındı, 005 açık. 68 kaydın 7'si dar kapsamında doğrulanmış, 7 açık, 26 kısmi, 6 incelemede, 16 kabul edilmiş sınır, 5 ertelenmiş, 1 dış doğrulamaya bağlı.
- [Kabul koşusu](https://github.com/EgeBasturmen/agentguard/actions/runs/52190233836) ve önceki yerel kabul özetinde 13/13 iş, 48 normal JUnit, 2.055 benzersiz test, 181 üretim dosyası var. [CI](../../.github/workflows/ci.yml) ürünün test, paket, tarayıcı, ACL, Docker ve örnek kapı doğrulamasıdır. Müşteri CI kurulumu, tam tarihsel yeniden ölçüm veya bağımsız müşteri deneyi sayılmaz. Bu incelemede yeni koşu yok.
- [Yetenek defteri](capabilities.json) kapsam için asıl AG-CAP kaydıdır. Alttaki dizin kısa okuma içindir. Test ve kaynak alanları repo köküne göredir. Komşu altyapı referansı eksik bir özelliği doğrulamaz. Boş benchmark doğrudan eşleşme atanmadığını gösterir. AG alanı en yakın tarihsel ilişkiyi, roadmap uygulanmış temeli, packages sonraki işi gösterir. Birden çok paket aynı temeli tüketebilir.

## Kaynakla uzlaştırma

| Tarihsel kayıt | Bugünkü dayanak ve teknik sınır |
|---|---|
| AG-001–005, 010–015 | Sözleşme, senaryo, yollar, hata ve paketleme. [Phase 0 matrisi](../supported-matrix.md) eski adapter sürümlerini anlatır. HTTP ve container için güncel yetkiyi [IntegrationPlan](../../src/agentguard/integrations/plan.py) ve [SDK](../../src/agentguard/sdk.py) belirler. |
| AG-020–025, 030–035 | [Docker runtime](../../src/agentguard/execution/controlled_runtime.py), [broker](../../src/agentguard/execution/tool_broker.py), [connector](../../src/agentguard/integrations/tools.py) ve [ön kontrol](../../src/agentguard/integrations/sdk.py). Kontrol edilen sınır dışına dair güvence yok. |
| AG-040–045, 050–055 | [Taslak](../../src/agentguard/generation/generator.py), [doğrulama](../../src/agentguard/generation/validation.py), [değerlendirici](../../src/agentguard/evaluation/registry.py), [gateway](../../src/agentguard/model_gateway/gateway.py). Örnek veri, iş gerçeği veya tam görev kapsamı sağlamaz. |
| AG-060–064 | [RepeatRunner](../../src/agentguard/regression/repeats.py#L107), [baseline](../../src/agentguard/regression/baseline.py), [gate](../../src/agentguard/regression/gate.py#L74) mevcut. Sprint 6 bunlara tetikleme ve bağlama eklemeli. |
| AG-070–075, 080–084, 090–094 | [Pilot](../../src/agentguard/management/pilot.py), [ortamlar](../../src/agentguard/environments), [operasyon](../../src/agentguard/management/operations.py), [çalıştırma kılavuzu](../operations-runbook.md). Tek aktif controller. AG-075 **BLOCKED / PENDING EXTERNAL VALIDATION**. AG-100–103 koşullu genişleme. |
| Sprint 1, S2-01–06 | [Review ve freeze](../../src/agentguard/generation/repository.py), [tutarlılık testi](../../tests/test_sprint1_consistency.py), [yayın](../../tests/test_s2_publication.py), [kabul](../s2-02-dispatch-admission.md), [özel cache](../s2-03-private-cache.md), [teslim](../s2-04-transport-recovery.md), [kurtarma](../s2-05-operator-recovery.md), [durum](../s2-06-runner-status.md). Teslimin tekrarı işin yeniden yürütülmesi değildir. |
| S3-01–06 | [Giriş](../phase7-onboarding.md), [ürün akışı](../s3-06-product-experience.md), [web](../../src/agentguard/management/web/app.js), [CLI](../../src/agentguard/management/cli.py) ve [sentetik yolculuk](../../scripts/check_s3_product_ui.py). Manuel işlemler destek matrisinde. |
| S4-01–06 | [Envanter](../../src/agentguard/discovery/models.py), [statik Python](../s4-02-static-python.md), [araç](../s4-03-tool-capability.md), [topoloji](../s4-04-topology.md), [gözlem](../s4-05-runtime-observation.md), [görünüm](../s4-06-discovery-experience.md). Kaynak kodunu çalıştırmadan çıkarım ile önceki koşudan gözlemi ayırır. |
| S5-01/02 | [Bağlı öneri](../s5-01-bound-analysis.md), [risk](../s5-02-grounded-advisory.md), [uygulama](../../src/agentguard/management/analysis.py#L80). İlk Sprint 5 hazırlığında eksik görülen kalıcı rezervasyon ve kimlik bağı artık var. Semantik katkı kanıtı yok. |
| PV-01, PV-02A/B/C1/C2, PV-03A | [Ölçüm ve hata yolları](quality.md). Parametre, işlem geçmişi, zorunlu kanıt, açık varyasyon ve koşu öncesi açıklama ayrı katmanlar. Yeni kapsam okuması eski karşılaştırmaları düzeltmedi. |

## İleriye dönük geliştirme sırası

Sıra ürün değerini, [paket kartları](delivery.md) gerçek teknik bağımlılıkları gösterir. Her zaman tek üretim paketi açık tutulur. Görüşme, etiketleme ve saha hazırlığı geliştirme sırasını kilitlemez.

| Aşama | Önerilen sıra | Paralel hazırlık ve karar |
|---|---|---|
| 1 · Davranış doğruluğu | PV-03A2 → PV-03A3 → PV-03B → UX-01 → PV-03C | Bağımsız görevleri sonuçlardan önce ayır. Müşteri görüşmelerine ve izinli iç pilot hazırlığına erken başlanabilir. PV-03B temel teşhisi içerir. |
| 2 · Akıllı test otomasyonu | S5-03A → S5-03 → S5-04 → S5-06 | S5-03A iş gereksinimlerini bağlar. LLM-01 yalnız ölçülmüş açık ve ayrı izin varsa. S5-05 yalnız ek fayda gösterilirse S5-04 sonrasında. Deterministik senaryo, veri ve kontrol önerileri ödeme, müşteri edinimi veya sağlayıcı onayı beklemez. |
| 3 · Ticari hazırlık | UX-02 ve profesyonel deneyim kabulü, PILOT-01, OPS-01, S6-01 ve S6-02 | Destekli saha B'den itibaren, OPS-01 ücret öncesi. UX-01 ile başlayan ürün tasarımı S5-06 ve UX-02 içinde doğrulanır. S6-01 sabit test ve açık tekrar yetkisiyle, S6-02 değişim geçmişi ve insan incelemesiyle ilerler. |
| 4 · İleri platform | INT-01, MEAS-01, DIAG-01, MON-01, AG-100–103 | Kanıtlanmış ihtiyaca göre yalnız ilgili dilimi seç. Native çalışma, geniş veri erişimi veya ortak hosting ayrı güven kararı gerektirir. |

**İki kabul yolu var.** Destekli pilotta müşteriyle birlikte test hazırlamak erken öğrenme sağlar. Kendi kendine kullanılabilen ticari sürümde kullanıcı göreve özel önerileri inceleyebilmeli ve operatör aracılığı olmadan yeni sürümü karşılaştırabilmeli. Teknik V1 denemesi satıştan önce yapılabilir. Ticari doğrulama ayrıca gerçek kullanım ve gelir kanıtı ister.

## Yetenek dizini

23 geniş hedefte çalışan bir alt yüzey var. Üçünde yalnız komşu sistemler bulunuyor. IMPLEMENTED_VERIFIED yalnız sınırı belirtilmiş alt işlev içindir. PARTIALLY_IMPLEMENTED geniş hedefin bir bölümünü kapsar. MOCK_ONLY sentetik yanıt, DESIGN_ONLY tasarım, ROADMAP_ONLY plan, NOT_IMPLEMENTED ürün işlevi yok, BLOCKED_EXTERNAL dış kanıt bekleniyor, NOT_APPLICABLE ilgili profilde uygulanamaz demektir. P0 seçilen yolun güveni, P1 ilk kullanım veya gelir, P2 talebe bağlı büyüme, P3 ertelenmiş seçenek. Harf ve öncelik ilk dilime aittir. JSON'daki `first_slice` kabul hedefini, `conditional_horizon` talep ve kanıta bağlı uzun vadeyi gösterir. Bir dilim tamamlanınca yalnız doğrulanan alt kapsam güncellenir. 015 ve 016'da P0, PV-03B rehberliğine aittir. İleri AI aşaması P3 kalır. Eforlar örtüşür.

| Kimlik | Yetenek | Bugünkü geniş kapsam | İlk dilim ve ilişkili paketler |
|---|---|---|---|
| AG-CAP-001 | Universal Agent Connectivity | Kısmi | P0 · B · UX-01 |
| AG-CAP-002 | Automatic Agent Discovery | Kısmi | P1 · B · UX-01, INT-01 |
| AG-CAP-003 | Business Context & Requirement Understanding | Kısmi | P1 · E · S5-03A, S5-03, S5-04 |
| AG-CAP-004 | Multi-Agent Intelligence | Kısmi | P2 · F · INT-01 |
| AG-CAP-005 | Automated Risk Analysis | Kurallar var, model mock | P1 · E · S5-03A, S5-03, LLM-01 |
| AG-CAP-006 | Automated Scenario Generation | Kısmi | P1 · E · S5-03, S5-05, S5-06 |
| AG-CAP-007 | Automated Fixture Generation | Kısmi | P1 · E · S5-04 |
| AG-CAP-008 | Oracle Intelligence | Kısmi | P0 · B · PV-03A2, S5-04 |
| AG-CAP-009 | Test Sufficiency | Kısmi | P0 · B · PV-03A3, PV-03B, PV-03C |
| AG-CAP-010 | Isolated Execution | Kısmi | P0 · C · UX-01, PILOT-01, OPS-01 |
| AG-CAP-011 | Behavioral Verification | Kısmi | P0 · B · PV-03A2, PV-03A3, PV-03B |
| AG-CAP-012 | Side Effect Verification | Kısmi | P2 · F · PV-03A3, INT-01 |
| AG-CAP-013 | Regression Intelligence | Kısmi | P0 · B · PV-03A3, PV-03B, UX-01, UX-02 |
| AG-CAP-014 | Statistical Reliability | Kısmi | P2 · F · MEAS-01 |
| AG-CAP-015 | AI Root Cause Analysis | İleri AI yok | P0 · B · PV-03B, DIAG-01 |
| AG-CAP-016 | AI Fix Recommendations | İleri AI yok | P0 · B · PV-03B, DIAG-01 |
| AG-CAP-017 | Performance Analysis | Kısmi | P2 · F · MEAS-01 |
| AG-CAP-018 | Cost Intelligence | Kısmi | P1 · D · OPS-01, MEAS-01 |
| AG-CAP-019 | Model Comparison | Kısmi | P3 · F · MEAS-01 |
| AG-CAP-020 | Continuous Testing | Kısmi | P2 · E · S6-01 |
| AG-CAP-021 | Production Monitoring | Yok | P3 · G · MON-01 |
| AG-CAP-022 | Self-Improving Test Suite | Kısmi | P2 · E · S6-02 |
| AG-CAP-023 | Integration Ecosystem | Kısmi | P2 · F · INT-01 |
| AG-CAP-024 | Automation First UX | Kısmi | P0 · B · PV-03A3, PV-03B, UX-01, S5-06, UX-02 |
| AG-CAP-025 | SaaS Infrastructure | Kısmi | P1 · D · OPS-01, PILOT-01, UX-02, AG-075 |
| AG-CAP-026 | Enterprise Readiness | Kısmi | P3 · G · AG-100, AG-101, AG-102, AG-103 |

## Sürüm eşikleri

Harfler satış sözü veya takvim değildir. Her satır öncekinin güvenlik kontrollerini devralır. Efor odaklı tek geliştirici iş günü, aşamaya ek tahmindir. Paket tablosuyla toplanmaz. Bekleme, bağımsız değerlendirme, satış ve destek nöbeti hariçtir. Bir aşama için koşullar karşılanmazsa kapsam daraltılır veya geçiş durur.

| Aşama ve bağımlılık | Satılabilir veya gösterilebilir en küçük iş, otomasyon ve destek | Güvenlik, kabul deneyi ve kullanıcı çıkışı | Dış kanıt, erteleme ve efor |
|---|---|---|---|
| A · DEMO READY · mevcut kabul | Operatör kurulu özel runner, sentetik Python aracı, tekrar kurulabilen küçük sabit örnek. Bugün destekli gösterim mümkün. | Temiz proje, doğru ve bozuk görev, engelli ön kontrol ve eksik kanıt. İzleyici hangisinde ajanın çalıştığını ayırır. Özel dosya paylaşılmaz. | Dış kanıt gerekmez. Baştan kurulum otomasyonu beklemez. Gösterimi prova etmek 1–2. |
| B · FIRST USABLE MVP · A, PV-03A2, PV-03A3, PV-03B karar görünümü, UX-01 | Bir ekip, iki sürüm, dosya veya denetimli SQLite, tek görev ve aksi örnek. Sihirbazla bağlama, mevcut veriden doldurma, insan kuralı ve açık yetkili kıyas. Operatör yalnız kurulum desteği verir. | Ters sıra, yanlış hedef, beklenen doğru sonuç, eksik kanıt ve izinli fark. Yetkisiz erişim yok. Kullanıcı sonucu açıklayıp yeniden kıyaslayabilir. Manuel API işlemi kaldıysa kaydedilir. | İç gözlem yeter. Bağımsız doğruluk iddiası, harici makbuz, AI ve tam dosyasız akış bekler. 12–21. |
| C · FIRST EXTERNAL PILOT · B ve izinli ekip | Ekip kendi iki sürümünü ve beklenen/istenmeyen davranışı getirir. Aynı profil. Önceden etiketli veri varsa sınırlı belge seçimi ayrı kol. Destekli ve tek başına adımlar kaydedilir. | İzole staging, runner iptali, silme, dar kapsam, aynı testle tekrar. Ekip bulguyu doğrular veya reddeder, raporu açıklar ve ikinci oturumu kayda girer. Bulgu çıkmayabilir. | En az bir bağımsız ekip. PV-03C sonuçları ticari doğruluk iddiasından önce gerekli. Native entegrasyon bekler. 5–10 saha + ayrı 5–9 ölçüm. |
| D · FIRST PAID PILOT · C ve OPS-01 | Tek ekip ve sınırlı süre, kullanım ve destek kotası. Tekrar kullanılabilen değerli kontrol veya doğrulanmış hata. Operatör planı ve manuel faturalama yeterli. | Yetki iptal, yedek, geri yükleme, silme, kota ve olay tatbikatı. Kapsam, sınırlama, fiyat ve çıkış yazılı. Teslimi kullanıcı doğrular. | Sipariş ile tahsilat ayrı kanıt. Ücret alınmadan gelir iddiası yok. Otomatik ödeme ve SSO bekler. 5–12. |
| E · COMMERCIAL V1 · S5-06, UX-02, işletim ve saha kabulü | Seçili profilde kullanıcı bağlantıdan öneriye, veri ve kural incelemesinden kıyasa kendi ilerler. Operatör teknik kimlik veya dosya taşımaz. | İki dilde kullanılabilir temel yol, mobil ve klavye, hata adımı ve güvenli aktarım. İkinci sürümde dosya ve kimlik kopyalama sıfır. İzin yoksa kıyas durur. Ücretli pilot tek başına bu eşiği sağlamaz. | Teknik deneme için ödeme şartı yok. Ticari çıkış için D, AG-075 kriterleri, destek maliyeti ve tekrar gelir kanıtı ayrıca aranır. Kalan otomasyon için aşağıdaki tahmine bakın. |
| F · ADVANCED V2 · E ve tekrarlanan talep | Tek seçili yeni connector veya maliyet/tekrar paketi. Kurumun onaylı otomatik kıyasları, manuel terfi. | İz kimliği, bütçe, iptal, tekrar yan etkisi ve sürüm farkı deneyleri. Kullanıcı farkı doğrular, maliyeti görebilir. | İki ekibin aynı darboğazı veya finanse eden alıcı. Yaygın adapter seti bekler. İlk dilim 15–35. |
| G · EXTENDED V3 · kanıtlı talep, kapasite ve veri izni | Ayrı dağıtım, izinli monitoring veya teşhis alanlarından yalnız biri. Kurum desteği ve otomatikleştirilmiş denetim kayıtları. | İzolasyon, çıkış izni, saklama, silme, arıza tatbikatı ve bağımsız inceleme. Kurum kendi kabulünü imzalar. | Satın alma engeli belgelenmeli. Tüm kurumsal kapsamın bitişi öngörülemez. İlk dilim 20–50+, denetim ayrıca. |

**Takvim kararı.** Mevcut demodan B'ye 12–21, C ve kalite deneyi dahil D'ye toplam 27–52 odaklı iş günü. Haftada 3 odaklı gün varsayımıyla yaklaşık 9–18 hafta geliştirme. Pilot bulma süresi için veri yok. [Eski 10–18 günlük MVP tahmini](../gap-audit/pilot.md) yerine A2, karar ekranı ve kıyas akışının testleri ayrı bütçelendi. Ücretli pilotla satış görüşmesi bugün başlayabilir. Ürünün hazır olduğu, satış yapıldığı veya AG-075'in kapandığı sonucu çıkmaz.

**V1 otomasyon bütçesi.** Destekli pilot tahmini otomatik taslak üretimini ve özel kanıt aktarımını içermez. S5-03A (3–6), S5-03 (4–8), S5-04 (6–10), S5-06 (5–9) ve UX-02 (6–12) toplam 24–45 gün. İki dil, grafik, zaman çizelgesi ve erişilebilirlik için bu paketlerde ayrıca 6–12 gün ayırın. Toplam 30–57 günlük planlama aralığı önceki dar V1 tahmininin yerini alır. Pilot öncesi biten işleri yeniden saymayın. Gerçek model, critic, müşteri CI ve ileri entegrasyonlar bu toplama dahil değildir. Otomatik tekrar hedefi S6-01'de ayrıca kabul edilir.

**CareerAI seçeneği.** Ayrı izin verilirse sahibinin getirdiği yapay aday kayıtları ve yerel sahte araçlarla doğru belge seçimi, başka oturumdan veri taşımama ve değişmeyen komşu kayıt ölçülebilir. Önce desteklenen giriş ve reset doğrulanır. Yoksa deneyi durdurun. Gerçek CV, hesap, model veya servis gerekmez. Geliştiricinin bildiği ürün olması hazırlık süresini iyimser gösterir. Bu çalışmada erişilmedi. Dış müşteri, gelir veya AG-075 kanıtı olamaz.

## Mimari ve ticari itirazlar

1. **Mimari dar profil için yeterli.** [ControlPlane](../../src/agentguard/management/service.py) 15 tabanın yetki, nesne ve saklama davranışını birleştiriyor. [Store](../../src/agentguard/management/store.py), [kuyruk](../../src/agentguard/management/queue.py) ve [kabuller](../../src/agentguard/management/results.py) tek aktif otoritede çalışmaya uygun. Bu yapıdan yatay yazma kapasitesi veya düşman kodların ortak altyapıda güvenli olduğu çıkarılamaz. Önce kuyruk beklemesi, disk, geri yükleme ve destek süresini ölçün. Ayrı servis veya veritabanı dönüşümünü yalnız gözlenen sınır gerektirirse açın.
2. **Otomasyonun üç teknik engeli** bağımsız iş kuralı eksikliği, tutarlı kimlikli ve paylaşım izni olan işlem kanıtı eksikliği, farklı sürümlerde güvenle tekrarlanabilir ortam ve yetki bağının maliyeti. Bir LLM bunların hiçbirini tek başına çözemez. [Authoring](../../src/agentguard/management/authoring.py) ile [regression](../../src/agentguard/regression/sufficiency.py) aynı soruyu yanıtlamıyor. İkisini tek yeşil etikete indirmeyin.
3. **Üç ürün sorunu** ilk değer öncesinde teknik kurulum, doğru kuralı yazma sorumluluğu, sonucu yorumlayıp ikinci sürüme taşıma güçlüğü. [app.js](../../src/agentguard/management/web/app.js) aynı dosyada oturum, form sahipliği, freeze ve özel rapor seçimi taşıyor. Yeni bir uygulama yerine değişen akışın durumunu küçük sınırlar içinde test edin. Çok sayıda karar kodu, politika ve kısmi kanıt kullanıcıya teknik ayrıntı olarak yansıyor. Her duruma bir sonraki izinli adım ekleyin.
4. **Yanlış öncelik riski.** AG-075 beklerken altı framework daha tanımak, ikinci hakem eklemek veya istisna editörünü genişletmek satın alma nedenini ölçmez. Sıfırdan başlasaydım önce bir bağımsız ekibin kaçan hatasını, doğru ikizini, gizlilik kısıtını ve bir sonraki sürümünü sabitlerdim. Bugünkü broker, değişmez geçmiş ve kaynak bağını korurdum. Geçmiş CI geçişi AG-GAP-037–040, 044–045 için kök neden kanıtı sağlamaz.
5. **Ticari hipotez.** Çıktı doğru görünürken yapılan yanlış işlemi, geçici ihlali ve kanıt eksikliğini birbirinden ayırıp aynı görevle yeniden göstermek farklılaştırabilir. Elle rapor verme, kurulum maliyeti, veri çıkışı endişesi, yanlış engeller ve hatalı güven ödemeyi durdurabilir. Müşterinin var olan testine göre ek bulunan gerçek hata, ikinci kullanım ve ücretle sınayın. Hiç ek değer yoksa özellik listesini büyütmeyin.
6. **Sınır ve unutulan ihtiyaçlar.** Sınırsız ortamda eksiksiz keşif, sonlu koşuyla genel güvenlik ispatı, dış makbuz olmadan kesin teslim, tek izden kesin kök neden veya kullanıcı niyetini kendiliğinden öğrenme vaat edilmemeli. Otomatik kural onayı, sessiz veri gönderimi ve fark gördüğünde otomatik baseline terfisi yapılmamalı. Veri taşınabilirliği ve müşteri ayrılışı (OPS-01), adapter ömrü ve sürüm sonu (AG-102), test sahibinin belirlenmesi ve itiraz süreci (PILOT-01), kullanıcı başına destek ekonomisi (OPS-01) mevcut kayıtlara bağlanmalı. Yeni üst yetenek açmak için ayrı tekrar eden ihtiyaç arayın.

## Her paket için standart teslim koşulu

1. Başlangıçta ilgili AG-CAP dilimini, tarihsel AG maddelerini, AG-GAP kayıtlarını ve ölçülecek kullanıcı işini belirleyin. Aynı görev için mevcut adım, düzeltme ve operatör yükünü kaydedin.
2. Sonunda aynı yöntemle tekrar ölçün. Etki ölçülmediyse açıkça belirtin. Görünürlük, gerçek davranış düzeltmesi ve bağımsız doğrulamayı ayrı kaydedin. Eski ölçümü, kanıtı ve sürüm geçmişini koruyun.
3. Kaynak, test, benchmark paydası ve kabul commit'ini güncelleyin. Yetki, sürüm bağı, saklama, redaksiyon, insan onayı, özel veri aktarımı ve yayın sınırları korunmadan kabul vermeyin.
4. [AG-GAP kuralları](../gap-audit/README.md) uyarınca yeni eksikleri kaydedin. [Birincil kayıt](../gap-audit/registry.json) ve [insan görünümü](../gap-audit/registry.md) tutarlı kalır. Kabul kanıtı olmadan kayıt kapanmaz. Çözülen kayıt silinmez, kapsam değişirse kabul edilmiş sınır yeniden değerlendirilir.
5. Yalnız değişen satırları güncelleyin. README ileri sıra ve vizyonu, capabilities.json yetenek durumunu, delivery.md bağımlılıkları, support.md kullanım sınırlarını, quality.md ölçüm ve AI değerlendirmesini taşır. AG-CAP kimlikleri kalıcıdır, yeni kayıt sıradaki kullanılmamış numarayı alır. Çift yönlü paket ve kaynak bağlarını doğrulayın. Yeni takip sistemi gerekmiyor.

**29 Aralık ek kararı.** [PV-03A3](../pv-03a3-bound-operations.md) P0 olarak A2 ile B karar sunumu arasına alındı. Yukarıdaki tarihsel süreler A3 eklenmeden önceki tahminlerdir. A3 için ayrı 7–11 odaklı gün planlandı. Dış doğrulama ve diğer paketler için onay anlamına gelmez.

### PV-03B · Karar açıklaması

[Kanıtla bağlı deterministik teşhis](../../benchmarks/pv03b/README.md) AG-CAP-009, 011, 013, 015, 016 ve 024 için sınırlı yerel işlevdir. Rapor, çalıştırma ve kontrol kapsamını, kanıt eksikliğini, ilk hatayı ve sonraki inceleme adımını ayırır. Karar kuralları ve tarihsel kaçışlar korunur. İleri yapay zekâ teşhisi ve otomatik düzeltme yoktur.
