# Destek sınırları ve Automation First kullanıcı yolu

[Ana karar](README.md) · [Paketler](delivery.md) · [Ölçüm](quality.md)

## Taşıma, framework ve araç desteği

[Plan](../../src/agentguard/integrations/plan.py#L20) üç ajan taşıması tanımlar. Bir framework için paket adının görülmesi, kullanım kalıbı, tanım, kurulum noktası ve gerçek örnek ayrı şeylerdir. Aşağıdaki sürümler [statik kuralların referansları](../s4-04-topology.md). Tam sürüm uyumluluk taahhüdü yok. **Köprü** yalnız kullanıcının desteklenen bir taşıma sözleşmesini ve bağımlılık koşullarını sağlaması halinde olasıdır. Framework'e özgü çalışma veya iz desteği anlamına gelmez.

| Yüzey | Statik keşif | Yerel çalıştırma / bağlantı | Gözlem | Araç denetimi | Doğrulanabilir etki |
|---|---|---|---|---|---|
| Python | Kayıtlı manifestte sınırlı AST ve alias | SDK, kontrollü Docker profili | Koşu, broker ve durum | Yönlendirilen çağrı | Bağımsız yerel durum ve journal |
| Sıralı Python takımı | TeamPlan açık adımlar | Yerel SDK run_team | Sıralı üye oturumu ve controller mesajı | Üye üzerinden broker | Üye kapsamı. Yönetim job mührü yok |
| LangChain core 1.0.0 | Runnable dizi/paralel, sınırlı create_agent | Native yok, köprü | İç zincir yok | Yalnız köprü | Ortamla sınırlı |
| LangGraph 1.0.0 | StateGraph, açık kenar ve literal koşul haritası | Native yok, köprü | Seçilen dal bilinmez | Yalnız köprü | Graph durumu garanti edilmez |
| OpenAI Agents SDK 0.6/0.10 | Handoff, agent-as-tool, onay bildirimi | Native yok, köprü | SDK oturumu bilinmez | Onay bildirimi yaptırım sağlamaz | Dış çağrı teyitsiz |
| CrewAI 1.15.52 | Üyelik, yönetici, görev sırası | Native yok, köprü | Dinamik devir bilinmez | Yalnız köprü | Görev teslimi bilinmez |
| AutoGen 0.4.0/0.4.9 | RoundRobin, ekip ve bellek referansı | Native yok, köprü | Selector kararı bilinmez | Yalnız köprü | Gerçek paylaşım bilinmez |
| Google ADK 1.18.0 | Alt ajan ve sıralı/paralel üyelik | Native yok, köprü | Paralellik kanıtı yok | Yalnız köprü | Yalnız dışarı taşınan kontrollü durum |
| HTTP | URL'den kod çıkmaz | Sürüm 1 POST ve bağımsız gözlemci, black-box | Dış çıktı ve fixture farkı | İç araçlar görünmez | Yalnız bağımsız test durumu |
| Docker container | Image özeti AST sağlamaz | Sabit image ve protokollü IPC | Kayıtlı manifest ve mevcut audit ölçüsünde | Broker kanalı | Kontrol edilen ortam |
| OpenAPI 3.1.1 | Kayıtlı dar sözleşme | Araç connector, ayrı yetkili rota | İstek sonucu | Yönlendirilmiş operasyon | Method kesin etki sağlamaz |
| MCP 2025-11-25 | Kayıtlı araç şeması | Sınırlı connector, ajan taşıması yok | Connector sonucu | Kayıtlı yönlendirme | Bağımsız makbuz gerekir |
| Tarayıcı | Sınırlı Python sinyali | İzole test sitesi ve browser ortamı | Desteklenen eylem ve fixture | Ortam aracılığıyla | Test sitesinde tanımlı durum |
| n8n / workflow | Native iş akışı çözümleme yok | Yalnız uyarlanmış HTTP olasılığı | Dış sınır | İç düğüm görünmez | Harici teslim bilinmez |
| JS/TS | Native analiz yok | Teorik HTTP/IPC uyarlaması | Taşıma kadar | Kendiliğinden yok | Yalnız dış tanık |
| GitHub / GitLab | Uzak depo alımı yok | Kullanıcının yerel kopyası veya CLI | Ürün CI'sı ayrı | Uygulanamaz | PR yetkisi çıkarılamaz |

Dayanaklar [Python](../../src/agentguard/discovery/static_python.py#L41), [araç](../../src/agentguard/discovery/tool_python.py#L69), [topoloji](../../src/agentguard/discovery/topology_python.py#L46), [runtime](../../src/agentguard/discovery/runtime.py#L58), [takım](../../src/agentguard/integrations/team.py#L39), [HTTP](../../src/agentguard/integrations/agents.py#L27), [araç protokolleri](../../src/agentguard/integrations/tools.py#L140), [sözleşme incelemesi](../../src/agentguard/discovery/contracts.py) ve [ortam testleri](../../tests/test_phase8_environments.py). S4 keşfi endpoint taramaz. Connector çalıştırma ayrı yetki ister. Özel runner, HTTP servisini izole etmez. Worker başlangıcı Agent.run veya framework örneği kanıtlamaz.

**İlk teknik eleme.** [Kaynak incelemesi](../s3-02-source-inspection.md) 128 dosya, dosya başına 1 MiB, toplam 8 MiB ve 5 saniye okuma bütçesiyle sınırlı. [Kontrollü Python build](../../src/agentguard/execution/controlled_runtime.py#L72) yerelde hazır python:3.11-slim temelini ve seçilmiş dosyaları kullanır. Yeni müşteri bağımlılıkları kurmaz. Repo veya framework adıyla uyumluluk ilan etmeyin. [Taşıma profillerinde](../phase3-verification.md) MCP için HTTP JSON alt kümesi geçerli, stdio, SSE ve OAuth dışarıda. OpenAPI karmaşık şema ve kimlik doğrulama seçenekleri genellenemez.

## Aileye göre en küçük dürüst teklif

P = kayıtlı kontrollü Python, H = uyumlu HTTP, K = sözleşmeli container. Keşif sütununda işaret, statik olasılıktır. İlk seviye seçilen yüzey için öneridir. Canlı entegrasyon vaadi yok.

| Aile | Bağ / keşif | Test ve görülen olay | Doğrulanabilir etki ve test ortamı | Eksik iz ve güven sınırı | İlk seviye / paket |
|---|---|---|---|---|---|
| Konuşma | P/H, P giriş | Çok tur, çıktı eşitliği, yasak içerik kontrolü seçilirse | Resetli oturum ve beklenen cevap | Serbest anlam ve görünmeyen bellek | Dar görev · S5-04 |
| Müşteri desteği | P, araç işareti | Doğru kayda yönlendirme, kayıt sayısı | Sentetik talep ve komşu kayıt korunması | Gerçek kişi ve mesaj teslimi dışarıda | Kontrollü kayıt · PV-03B |
| RAG | P, retrieval işareti | Kaynak seçimi ve etiketli alıntı | Sabit veri seti, yetkili belge beklenenleri | Yanıtın tüm olguları ve iç vektör sırası bilinmez | İkinci pilot · PV-03C |
| Araç kullanan | P/K, P statik araç | Ad, argüman, ret ve sıra | Broker, sabit test durumu | Yönlendirilmemiş çağrılar ve dış etki | İlk MVP · PV-03A2 |
| API | H veya P connector, sözleşme | Çıktı, yönlendirilmiş çağrı ve fark | Staging gözlemcisi, kontrollü replay | Uzak işlem izi yok, yazma ayrı izin | Gözlem · INT-01 |
| Veritabanı | P, DB işareti | Kayıt, sahip, güncelleme, silme | Test SQLite ortamı ve snapshot | Keyfi SQL ve prod transaction kapsam dışı | İlk MVP · PV-03B |
| Kodlama | P, dosya ve işlem işareti | Dosya hash ve kontrollü değerlendirme | Atılabilir workspace | Genel kod doğruluğu ve keyfi build yok | Dar dosya kontrolü · PV-03C |
| Tarayıcı | P, etkileşim işareti | Test eylemleri ve sıra | Ayrı bağlam ve sentetik site | Keyfi site, SSO ve gerçek gönderim yok | Laboratuvar · INT-01 |
| Dosya | P, dosya işareti | Hedef içerik, geçici ve yasak değişim | Temiz kök ve journal | Kök dışı erişim yasak. Dış eşitleme bilinmez | İlk MVP · UX-01 |
| Bellek | P, bellek bağı | Oturumlar arası okuma ve reset | Sentetik kimlik ve ayrı durum | Gizli kalıcı sağlayıcı belleği bilinmez | Kontrollü oturum · PV-03B |
| Çok ajan | P takım, statik kenarlar | Üye sırası ve araç bağları | Yerel SDK ve paylaşılan fixture | Native otonom aktarım ve yetki devri teyitsiz | Sıralı SDK · INT-01 |
| Uzun çalışan | P, sınırlı iş sinyali | Saat ilerleme, gecikmeli iş, iptal | Sanal saat ve event fixture | Günler süren servis veya geç etki ispatlanmaz | Simülasyon · MEAS-01 |
| Workflow otomasyonu | P/H, açık sıra | Önkoşul ve sonuç | Sentetik adım ve test gözlemcisi | Uzak retry ve telafi izi gerekli | Sözleşmeli adım · INT-01 |
| n8n | Uyumluysa H, keşif yok | Yalnız giriş ve çıkış deneyi | Ayrı test workflow gerektirir | Düğüm izi ve secret aktarımı yok | Native destek dışı · INT-01 koşullu |
| Finansal / harici etki | P, işlem işareti | Ret, tekrar ve kontrollü hedef | Yalnız simülatör ve sentetik defter | Gerçek commit, tazmin ve mutabakat teyitsiz. Canlı işlem yok | Simülatör · INT-01 koşullu |

## Asgari kullanıcı işi

Hedef akış bağlantı → izinli keşif → eksik iş kararları → test inceleme → yetkili koşu → açıklama ve sonraki adım → izin kapsamındaki sürüm tekrarı. Her adımda teknik tekrarları azaltın. Reddetme ve iptal yolu da aynı görünürlükte olsun.

[Kurulum ve kullanım](../s3-06-product-experience.md) yeni runner için Python/Docker hazırlığı yanında iki terminal işlemi gerektiriyor. Bunlar güvenli enrollment ve runner başlatma. [Rehberli bağlantı](../s3-01-guided-connection.md), [senaryo kataloğu](../s3-03-scenario-management.md), [inceleme](../s3-04-structured-review.md) ve [rapor](../s3-05-execution-reporting.md) adımları var. Yeni kısayolları [bağlantı](../../scripts/test_s3_connection_ui.py), [inceleme](../../scripts/test_s3_review_ui.py) ve [keşif](../../scripts/test_s4_dashboard_ui.py) akışlarında eski bağlam ve geç yanıt testleriyle sınayın.

Sınıf **İ** zorunlu insan kararı, **G** güvenlik veya paylaşım onayı, **O** otomatikleştirilebilir teknik işlem, **T** gereksiz tekrar, **U** ileri seçenek, **K** gelecekte kaldırılabilecek manuel iş. Bir kalemde birden çok sınıf varsa kararı ve uygulamasını ayırın.

| Bugünkü işlem | Sınıf | Önerilen varsayılan ve durma koşulu |
|---|---|---|
| İlk erişim, proje ve yetki | G/O | Operatör erişimi, tek yetkili proje önerisi. Proje değişiminde eski bağlamı temizle |
| Runner kurma, Docker, enrollment ve ping | G/O | OS komutu ve hazırlık listesi, mevcut uygun runner önerisi. Komutu kullanıcı çalıştırır. Temas canlı süreç kanıtı sayılmaz |
| Kaynak kapsamı, giriş noktası, bağımlılık | G/O | İzinli kök, tek aday gösterimi ve sürüm kontrolü. Çözülemeyen bağımlılığı açıkça geri çevir. Keyfi kurulum yok |
| Framework ve gelişmiş JSON | U | Aile seçimini mecbur tutma. Mevcut basit profilde form, kayıpsız ileri seçenek |
| Kaynak sürümü, manifest ve hash | O/T | Python için mevcut incelemeyi yeniden kullan. HTTP bağımsız artifact, container sabit digest gerektirir. Drift yeniden inceleme ister |
| Keşif ve risk seçimi | O/İ | Kapsamı önceden yetkilendir, yalnız geçerli revizyonu öner. Gerçek iş etkisini sor |
| Araç ve ortam eşleme | O/G | Tekil sözleşmeden öner. Ad benzerliği, yazma ve ağ yetkisini otomatik kabul etme |
| Senaryo oluşturma, düzenleme ve veri hazırlama | O/İ | Geçerli örneği taslakla doldur. Belirsiz veri ilişkisini sor, eski düzenlemeyi koru |
| Beklenen sonuç, yasak ve test onayı | İ/G | Hedef, değişmemesi gereken kaynak ve zorunlu işlem için yalnız eksik kararı sor. Koşu geçmişini doğru etiket sayma |
| Revizyon ve iş kimliği | T/U | Mevcut seçim listesi ve tek geçerli eşleşme. Çoklu eşleşmede açık seçim. Elle kimlik ileri yol |
| Suite seçimi, freeze ve istisna | O/G | Görünür onaylı sürümleri hazırla, kapsam ve istisnayı ayrı onaylat. Filtre tüm suite anlamına gelmez |
| Aday sürüm bağlama ve preflight | O/G | Mevcut onaylı paketi öner, kaynak ve çalışma uyumunu yeniden doğrula. Ön kontrol davranış sonucu vermez |
| İki koşu ve durum yenileme | G/O | Hedefi ve bütçeyi göster, yalnız izinli deneme. Belirsiz sonuçta otomatik tekrar yok |
| Özel rapor bulma, seçme ve aktarma | K/G | İlk sürümde dosya ve ayrı açık paylaşım. Gelecekte izinli runner aktarımı. Redacted export kıyas otoritesi olamaz |
| Baseline, candidate ve karşılaştırma | T/O | İki uyumlu işi sırala, yönü doğrulat. Eksik veya uyumsuzu engelle. Terfi ayrı karar |
| Sonuç, düzeltme, ikinci sürüm ve CI | İ/O/G | Önce bulgu, kanıt açığı ve sonraki adım. Süreli ve iptal edilebilir kapsamda tekrar, kapsam dışı değişiklikte yeni inceleme |
| Destek, recovery ve silme | G/U | Yetkili operatöre güvenli neden kodu. Cleanup hiçbir zaman otomatik yeniden çalışma veya onay oluşturmaz |

[Adım sayımı](../../benchmarks/pv02c2/README.md) onaylı senaryo ve bağlı sürümlerden başlar. Varsayılan veya açık istisnalı freeze 3/6, sürüm bağlama 3, iki koşu 4, kıyas 7. **17/20** tıklama veya alan işlemi. Kurulum, geçiş, dosya edinme, bekleme ve yeniden inceleme hariç. [Mevcut UI](../../src/agentguard/management/web/app.js) iş seçimi ve bazı tekil revizyonları zaten destekler. Her kimliğin elle kopyalandığını varsaymadık.

**Tasarım hesabı, ölçüm yok.** İki sürüm ve tek uyumlu paket hazırsa paket bölümünü bağlamda açarak 1, aday ve paket seçiminde 2, koşu paketlerini taşıyarak 2, sonuç çiftini önererek 2 seçim azaltılabilir. Bağlama özeti, yön ve yetkiler mevcut onaylarda görünür kalırsa 2/5 + 1 + 2 + 5 = **10/13**. Dosyaları ayrıca yetkilendirilmiş bir mekanizma ile taşıyabilirse 2 seçim daha az, **8/11**. Ek rıza adımları varsa geri eklenir. [Runner tasarımı](../runner-owned-observation-design.md) yalnız gözlem projeksiyonudur. Kıyas için canonical dosya bütünlüğü ve sunucu doğrulaması ayrıca çözülmeden ikinci azaltım yapılamaz.

İlk test için ayrı deneyde, önceden kurulu runner ve örnek verili basit Python ajanıyla bağlantı hedefi 5 dakikanın altı, anlamlı sonuç hedefi 10–15 dakika. Soğuk kurulum, yetki bekleme ve özel uyarlama ayrı kohortta uçtan uca ölçülür. [S3-06](../s3-06-product-experience.md) sentetik akışındaki sıfır manuel hash, runtime JSON ve rule DSL koşulu korunur. Tüm özel profillerde YAML/JSON'suz kullanım iddiası yok.

## AG-CAP-024 · Profesyonel deneyim kabulü

Mevcut [uygulama kabuğu](../../src/agentguard/management/web/workspace.js), [keşif](../../src/agentguard/management/web/discovery.js) ve [rapor bileşenleri](../../src/agentguard/management/web/reports.js) korunur. Aşağıdakiler planlanan kullanım testleridir. Yeni frontend veya ayrı UX platformu gerekmez.

| Teslim | Kullanıcı görevi | Geçiş koşulu |
|---|---|---|
| PV-03B ve UX-01 · B | Boş projede runner seç, izinli kaynağı bağla, ilk görevi ve doğru sürümü bul. Raporun ne dediğini açıkla. | Ortak tipografi, boşluk, form ve durum dili. Birincil eylem, proje ve sürüm görünür. Boş, yükleniyor, reddedildi ve güncelliğini kaybetti durumlarında doğru sonraki adım gösterilir. Teknik kimlik, enum ve özet değerleri ayrıntıda kalır. Beş teşhis örneğinde anlaşılır açıklama ve ilgili kontrole erişim gerekir. |
| S5-06 · V1 hazırlığı | Mimari grafikten ajan, araç ve kanıta geç. Öneriyi incele ve değiştir. Sonuç panelinden sorunlu işlemi bul. | Statik ihtimal, gözlem ve bilinmeyen etiketli. Zaman çizelgesinde olay seçilince beklenen ve gerçekleşen davranış, eksik kanıt ve ilgili kontrol görünür. Yanlış adım metin ve simgeyle vurgulanır. İz yoksa yapay sıra üretilmez. Grafiğin liste alternatifi ve geri dönüşte doğru seçim korunur. |
| UX-02 · E | Önceden bağlı iki sürümü yetkili kullanıcı operatörsüz karşılaştırır. Yönü ve farkı açıklar. Paylaşımı reddedebilir. | Başarılı standart yolda sıfır kimlik kopyası ve elle dosya yüklemesi. Türkçe ve İngilizce bağlantı, onay, hata, kıyas ve kurtarma adımlarında aynı anlam ve karar. İzin ret yolunda özel veri çıkışı sıfır. |

Her aşamada masaüstü ve 360 px genişlikte, yalnız klavye ile ana görevleri sınayın. Görünür odak, ekran okuyucu etiketi, anlaşılır hata ve grafik dışı kanıt erişimi aranır. Sayfa yatay taşmamalı. Proje değişimi, çıkış ve geç yanıtta eski seçim veya özel veri görünmemeli. Yardımlı ve yardımsız görevleri, terkleri, yanlış eşleşmeleri ve operatör müdahalelerini ayrıca sayın.

### UX-02 · Yetkili kanıt aktarımı

Destekli C/D pilotlarında mevcut iki dosyalı yol kullanılabilir. E için önerilen sıra aşağıdadır.

1. Yetkili iş kataloğundan kullanıcıya sürüm ve görev etiketleri göster. Tek uyumlu revizyonu öner. Proje, bağlantı, seçili paket, kaynak sürümleri ve politika bağını sunucu doğrulasın. Aynı görevle karşılaştırılabilir iki farklı kaynak sürümüne izin ver. Çoklu eşleşmede yön ve seçimi kullanıcı belirlesin. Salt son koşu tarihine göre eşleme yapma.
2. Gözlem için izinli sınırlı projeksiyon, kıyas için mevcut canonical doğrulama gerekir. [Runner tasarımı](../runner-owned-observation-design.md) kıyas aktarımı sağlamıyor. İlk seçenek, yetkili runner'ın kendi sakladığı doğru raporu mevcut doğrulayıcıya kullanıcı adına sınırlı ve geçici olarak iletmesidir. Başka runner gerekiyorsa her iki taraf için ayrı erişim ve uyumluluk doğrulanır. Özel raporun cihazdan çıkmasına izin verilmiyorsa bu yol kapanır. Yerel doğrulanmış kıyas ayrı güven tasarımı gerektirir.
3. Kullanıcıya veri kapsamını, hedefi, amacı, saklama süresini ve iptal yolunu göster. Önceden işaretli rıza veya gözlemden kıyas izni devri yok. İzin yalnız seçili işler için geçerli. Aktarım ve sonuç yayını öncesinde tenant, proje, rol, runner, iş, execution, kaynak, makbuz, rapor özeti ve güncel izin yeniden doğrulanır. Controller anahtarı runner'a taşınmaz.
4. Süreli ve tek kullanımlık işlem bağıyla tekrar ve yanlış eşleşmeyi reddet. Yetki iptali, süresi dolmuş veya silinmiş kanıt, eski sürüm ve eksik dosyada işlem durur. Sessiz yeniden yükleme, ikinci yürütme ve yeni kalıcı özel rapor kopyası yok. Saklama ve redaksiyon kuralları korunur. URL, tarayıcı deposu ve loglara özel içerik yazılmaz. Sunum için ayıklanmış çıktı doğrulama kaynağı olamaz.
