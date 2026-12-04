# S3-06 — Birleşik ürün deneyimi

**4 Aralık 2026: S3-06 implementasyonu ve yerel kabul doğrulamaları tamamlandı.**
Referans `68d628b40035899c60cc462e3fdb1b39b8a336a3`, dal `codex/development`.
Commit/push ve yeni GitHub Actions koşusu yapılmadı; yayın/CI kabulü bekliyor.

AgentGuard operatör tarafından ilk erişimi sağlanan bir private-pilot ürünüdür.
Herkese açık signup, sıfır yapılandırmalı framework discovery, otomatik AI oracle
ve sürekli test execution bu paketin kapsamı değildir. AG-075 bağımsız dış ekip
doğrulaması beklemeye devam eder.

## Görev odaklı çalışma alanı

Genel bakış, Agent’lar, Senaryolar, Test koşuları, Regresyon, Runner’lar ve
Ayarlar/destek ayrı görünümlerdir. URL yalnız görünüm adını taşır; proje, token,
lease ve özel kanıt browser history/storage içine kaydedilmez. Reload yeniden
kimlik doğrulama gerektirir. Oturum ve proje değişikliği eski özel sunumları,
seçimleri ve gecikmiş yanıtları geçersiz kılar.

Genel bakış tek yetkilendirilmiş, sınırlandırılmış readonly snapshot kullanır.
Senaryo repository doğrulanamazsa sayılar bilinmiyor olur; sıfır varsayılmaz.
En son beş koşu bütün test kapsamını temsil etmez. Runner son teması canlı process
garantisi değildir. Authentication abuse sayaçları bağımsız veritabanına yazılabilir;
normal server maintenance ayrıca çalışır. Görünüm GET işlemi claim, reconciliation,
purge, recovery, approval veya execution başlatmaz.

## Desteklenen kullanıcı yolu

1. Operatörün sağladığı erişimle giriş yapın ve proje oluşturun.
2. Agent bağlantı sihirbazında Python, HTTP veya immutable container profilini seçin.
3. Runner yoksa Runner’lar ekranındaki Windows/POSIX komut şablonlarını kendi
   terminalinizde uygulayın. Her runner ayrı credential/cache kullanır. Enrollment
   yalnız gizli terminal girdisi veya açık güvenli stdin yoluyla yapılır.
4. Desteklenen Python kaynaklarında yetkili runner’ı seçip kaynak incelemesini
   açıkça başlatın. Hash hesaplama/kopyalama gerekmez. Kod import edilmez;
   kaynak incelemesi davranış testi veya bağımsız remote attestation değildir.
5. Senaryolar ekranından yeni taslak hazırlayın. Desteklenen fixture değerleri ve
   kurallar alan editörüyle girilebilir; advanced JSON/DSL yolu korunur.
6. Başlangıç ortamını, her kritik beklentiyi ve sınıflandırmayı bağımsız inceleyin.
   Review kaydedildikten sonra güncel sürümü açıkça onaylayın. Kullanıcı adına
   otomatik confirmed veya approval üretilmez.
7. Geçerli onaylı sürümleri seçip bir test paketinde dondurun.
8. Test koşularında paketi seçin. Ön kontrol ve gerçek davranış testi ayrı işlemlerdir.
9. Kimliği eşleşen raporu açın; davranış, policy, altyapı, cleanup ve kanıt
   durumlarını ayrı inceleyin. Tarihsel ALLOW release authorization değildir.
10. Uyumlu yeni agent sürümünü aynı onaylı testlere bağlayabilirsiniz. Bu işlem
    yeni execution üretmez; backend runtime/oracle/pin doğrulaması korunur.
11. Regresyonda iki açıkça seçilmiş koşuya ait canonical private dosyaları seçin.
    Dosyalar yetkili controller’a gönderilir; paylaşım sınırını kabul etmeden
    yükleme başlamaz. Redacted export canonical comparison authority değildir.

Proje/enrollment/sürüm bağlama sırasında yanıt kaybı başarı kabul edilmez.
Tarayıcı intent koruması kalıcı distributed exactly-once garantisi değildir.
Belirsiz execution için otomatik redispatch yoktur. S2 bounded finish delivery,
job-bound cleanup recovery ve cache muhafaza sözleşmeleri değişmez.

## Sprint 4/5 için sınırlar

Canonical source manifest, runner inspection revision, connection fingerprint,
generation identity, provenance, typed fixture/oracle ve human review sözleşmeleri
gelecekte discovery ve AI önerilerini bağlamak için kullanılabilir. OpenAPI/MCP
mevcut sözleşme keşfi native Python framework detection değildir. Python/HTTP/
container ve sıralı Python multi-agent profilleri genel framework topology veya
handoff discovery iddiası taşımaz.

Framework detection, capability/tool inventory, multi-agent topology ve risk
analysis henüz ek çalışma gerektirir. ModelGateway ve provenance üzerinden
öneri üretilebilmesi tasarım sınırıdır; öneri authoritative oracle olmaz.
Discovery, Security, Behavior, Side Effect, Scenario, Fixture/Oracle, Performance
ve Critic ayrı agent olmak zorunda değildir; ayrıştırma ölçülebilir faydayla
kararlaştırılmalıdır. Critic veya ikinci model ground truth değildir.

Manuel fixture/oracle hazırlama nihai ticari ürünün varsayılan hedef deneyimi
değildir. Gelecekte AI önerileri aynı kompakt review arayüzüne bağlanabilir;
human approval ve deterministik gate korunmalıdır. Policy-based approval,
otomatik baseline promotion ve continuous execution bu pakette uygulanmaz.

## Kabul kanıtı

Yeni workspace/overview regresyonları gerçek HTTP, SQLite ve Chromium kullanır.
`scripts/check_s3_product_ui.py` geçici private state, gerçek CLI enrollment,
ayrı runner process ve Docker execution ile tamamlandı. İlk erişim operatör
tarafından verilen yeni kullanıcı ve boş projeden başlandı. Kaynak inceleme,
configuration registration, structured fixture/oracle, review, approval, freeze,
preflight, gerçek execution, evidence delivery ve private regression karşılaştırması
tarayıcı üzerinden doğrulandı. Başarılı sentetik ürün yolculuğu bağımsız müşteri
pilotu sayılmaz; ücretli/gerçek LLM çağrısı yapılmadı.

| Son doğrulama | Sonuç | Yerel kanıt |
| --- | --- | --- |
| Windows geniş unit/integration | 1277 geçti; 409 unit + 868 integration | `artifacts/s3-06-windows-frozen.xml` |
| Linux/POSIX geniş unit/integration | 1277 geçti | `artifacts/s3-06-posix-frozen.xml` |
| Gerçek Docker E2E/security | 105 geçti | `artifacts/s3-06-docker-frozen.xml` |
| Gerçek Chromium current/legacy ve yeni UX | 87 geçti | `artifacts/s3-06-chromium-frozen.xml` |
| Native Windows ACL | 13 geçti | `artifacts/s3-06-native-acl.xml` |
| Sentetik restore | Integrity/schema/review/source/frozen pin korundu | `artifacts/s3-06-restore-frozen.json` |
| Current/legacy review smoke | Reload, tekrar save, CAS ve approval invalidation geçti | `artifacts/s3-06-sprint1-review-attempt-3.json` |
| Önceki Phase 7/9 ürün yolculukları | Gerçek Docker/Chromium; sentetik plan/iptal/silme geçti | `artifacts/s3-06-current-journey.json`, `artifacts/s3-06-operations-journey-final.json` |
| İzole sdist → wheel, temiz runtime-only kurulum | Checkout dışında bütün eski/yeni probe'lar, Docker ve Chromium geçti | `artifacts/s3-06-wheel-accepted.json` |
| Test kimlikleri | Önceki 1452 korundu; 30 yeni, toplam 1482 | `artifacts/s3-06-test-identity-audit.json` |
| Workflow lint / diff | actionlint ve `git diff --check` başarılı | Yerel kontrol; yeni CI koşusu başlatılmadı |

Son JUnit kayıtlarında failure/error/skip yoktur. Windows/POSIX'te aynı kimliklerin
tekrar çalıştırılması toplam benzersiz test sayısını iki katına çıkarmaz. İlk geniş
Windows koşusundaki 1276 pass / 1 collection fixture hatası tarihsel olarak korunur;
confcutdir düzeltmesinden sonraki tüm 1277 test geçti. İlk paket/UI denemelerindeki
eski summary toggle varsayımı da gerçek probe ile yeniden üretildi; sabit connection
ID, inventory initialization ve gerçek disclosure durumu beklenerek düzeltildi.
Timeout artırımı veya skip/xfail kullanılmadı.

İlk ürün koşularındaki cached boş Overview görüntüsü nihai kabul kanıtı sayılmaz.
Son koşu üç connection ve dört job kaydını açıkça assert eder; yalnız `*-verified`
ürün görüntüleri ve `*-frozen` test kayıtları bu raporun son kabulüne bağlanır.

| Gerçek ürün koşusu | Sonuç | Cleanup | Sınır |
| --- | --- | --- | --- |
| Preflight | BLOCK / davranış test edilmedi | not_required | Behavioral PASS kanıtı yok; core gate unverified/ERROR olabilir. |
| Pozitif: bağımsız oracle `done`, agent `done` yazar | PASS / ALLOW | verified | Seçilen tek case ve kaynak sürümü için tarihsel kanıt. |
| Negatif: aynı oracle, agent `reviewed` yazar | FAIL / BLOCK | verified | Assertion mismatch; infrastructure error yok. |
| Kontrollü worker RuntimeError | ERROR / BLOCK | verified | Execution error sınıflandırması; gerçek dış servis outage iddiası değil. |
| Pozitif → negatif private karşılaştırma | Yeni assertion failure / BLOCK | İki job'da verified | Aynı oracle/suite, doğru canonical private kanıt çifti. |

Üç agent execution ve bir preflight vardır. Dört taslak üretildi; yalnız bağımsız
onaylanan bir benign case frozen suite'e seçildi. Kalan üç taslak coverage veya
approval başarısı sayılmaz. Bütün sunumlarda release authorization false kalır.

## Gerçek ekran görüntüleri

Son doğrulanmış sentetik koşu: `artifacts/s3-06-product-verified.json`.
Her iki viewport'ta yatay taşma kontrol edildi. Enrollment kodu gizlenmiş,
credential alanı temizlenmiş ve private dosya seçimleri kaldırılmıştır.
Yerel ekranlar gerçek kullanıcı bilgisi veya ham canonical private evidence içermez.

| Ekran | Desktop | Mobil |
| --- | --- | --- |
| Workspace overview | [Görüntü](../artifacts/s3-06-screenshots-verified/workspace-overview-desktop.png) | [Görüntü](../artifacts/s3-06-screenshots-verified/workspace-overview-mobile.png) |
| Agent sihirbazı | [Görüntü](../artifacts/s3-06-screenshots-verified/agent-wizard-desktop.png) | [Görüntü](../artifacts/s3-06-screenshots-verified/agent-wizard-mobile.png) |
| Runner yönetimi | [Görüntü](../artifacts/s3-06-screenshots-verified/runners-desktop.png) | [Görüntü](../artifacts/s3-06-screenshots-verified/runners-mobile.png) |
| Scenario catalogue | [Görüntü](../artifacts/s3-06-screenshots-verified/scenario-catalogue-desktop.png) | [Görüntü](../artifacts/s3-06-screenshots-verified/scenario-catalogue-mobile.png) |
| Structured review | [Görüntü](../artifacts/s3-06-screenshots-verified/structured-review-desktop.png) | [Görüntü](../artifacts/s3-06-screenshots-verified/structured-review-mobile.png) |
| Behavioral report | [Görüntü](../artifacts/s3-06-screenshots-verified/behavioral-report-desktop.png) | [Görüntü](../artifacts/s3-06-screenshots-verified/behavioral-report-mobile.png) |
| Regression comparison | [Görüntü](../artifacts/s3-06-screenshots-verified/regression-comparison-desktop.png) | [Görüntü](../artifacts/s3-06-screenshots-verified/regression-comparison-mobile.png) |

## Önceki deneyim ve yapılan değişiklikler

S3-01–S3-05'in sihirbazı, kaynak incelemesi, katalog, typed editor ve evidence-aware
raporları yeniden kullanıldı. Önceki navigasyonda adları ayrı olan bazı görevler
aynı uzun bölümdeydi; Overview bulunmuyordu. Yeni kabukta yedi gerçek görev görünümü,
desktop sidebar, mobil menü, proje/agent bağlamı ve bellek içi oturum göstergesi vardır.
Teknik kimlikler, kaynak bağları ve canonical kayıtlar açılabilir ayrıntılardadır.
Runner'ın bağlantı, yetki, iş, teslim ve yerel süreç durumları ayrı açıklanır.

| Doğrulanan problem | Düzeltme ve sınır |
| --- | --- |
| Proje ve enrollment oluşturma çift gönderime açıktı | Pending/unknown intent guard, açık inceleme/devam yolu; kalıcı distributed idempotency iddiası yok. |
| Proje bootstrap tamamlanması sonraki navigasyonu değiştirebiliyordu | Kullanıcının daha sonraki görünüm seçimi korunur; geç enrollment yanıtı başka görünümde kod göstermez. |
| Yeni bağlantı formu runner listesini temizleyip tekrar yüklemiyordu | Yalnız yetkili seçenek GET'i tekrar alınır; kaynak incelemesi otomatik başlamaz. |
| İlk boş workspace özeti sonraki dönüşlerde tekrar kullanılabiliyordu | Overview/Agents girişinde yeni yetkili snapshot, açık gözlem zamanı; güncel snapshot alınamazsa eski sayılar başarı olarak tutulmaz. |
| Yeni overview endpoint'i olmayan server'da kabul edilmiş bağlantı belirsiz sayılabiliyordu | Legacy yetenek eksikliği, configuration acceptance sonucundan ayrılır; totals bilinmiyor kalır. |
| Yeni overview'da canonical `authorization` alanı header redaction kuralıyla maskeleniyordu | Yalnız yeni DTO'da `authorization_state` kullanılır; S2-06 authoritative endpoint ve sanitization korunur. |
| Yeni bağlam etiketleri gizlenen case değerini yeniden gösterebiliyordu | Redaction mevcut kaynak değerleriyle aynı bağlamda uygulanır; ham case/runtime DTO'ya konmaz. |
| Windows strict-marker fixture'ı ilgisiz Temp dizinlerine erişebiliyordu | Kendi cwd/rootdir/confcutdir sınırı kullanılır. Strict-marker reddi ve exit-code kontrolü korunur. |

Son satırdaki collection problemi gerçek Windows traceback'inde kaybolmuş Chromium
ve wheel Temp dizinleriyle yeniden üretildi. `rootdir` tek başına yeterli olmadı;
pytest'in initial ancestor collector sınırı `confcutdir` ile daraltıldı. Test atlama,
beklenti gevşetme veya production timeout artırımı uygulanmadı.

Ürün yolculuğunun ilk subprocess yardımcısında Windows spawn giriş koruması eksikti;
ayrıca test runner'ını durduran stdin okuyucusu tool process timeout'larıyla birlikte
gözlendi. Teste ait kontrol kanalı ayrı stop-file gözlemine taşındı. Üretim runner,
tool deadline veya cleanup motoru değiştirilmedi. Bu gözlemden Windows'un düşük
seviyeli kilit mekanizmasına veya önceki CI hatasına kesin neden çıkarılmadı.

Önceki Sprint 3 Windows altyapı BLOCK kaydının kesin tarihsel kök nedeni hâlâ
kanıtlanmış sayılmaz. Yeni fixture hataları bu eski kayıtla aynı neden kabul edilmez.

## Read model ve güvenlik sözleşmesi

Yeni `GET /api/projects/{project}/workspace-overview` mevcut state koordinasyonu,
readonly control/repository snapshot, güncel authorization, case readiness,
execution seal/evidence ve runner observation doğrulamalarını kullanır. Schema veya
queue protokolü migration'ı yoktur. Ek query parametreleri reddedilir.

Sınırlar 5.000 object/job, birleşik 32 MiB payload ve sekiz saniyelik sorgu bütçesidir.
Bağlantı, suite ve runner listeleri ilk 100 kayıtla sınırlıdır; toplamlar ve listelerin
sınırlı oluşu ayrı bildirilir. Son beş job genel risk coverage değildir. Eksik/bozuk
ScenarioRepository onaylı veya sıfır kayıt diye sunulmaz. Kaynak pin'inin gerçek
dosyayla eşleşmesi worker/preflight tarafından ayrıca doğrulanır.

Görünüm değişimleri allowlist'teki görünüm adlarını history'ye yazar. Project switch,
logout, farklı seçim, yeni sorgu veya onay kutusunun geri çekilmesi gecikmiş yanıt ve
private file-read işlemlerini geçersiz kılar. Private karşılaştırma dosyalarının
controller'a gönderilmesi açık paylaşım açıklaması ve mevcut backend authorization
gerektirir. Yeni UI onay kutusu backend yetki kontrolünün yerini almaz.

Review CAS, scenario/source revision, readiness, approval invalidation, explicit frozen
suite seçimi, dispatch admission, execution fence, lease, finish receipt ve cleanup
recovery motorları değişmedi. Suite'i başka source sürümüne bağlama mevcut backend
işlemidir; runtime sözleşmesi değişirse yeni senaryoların review edilmesi gerekir.
Belirsiz bağlama sonucu yeni execution başlatılmasına izin verilmeden incelenir.
Cleanup başarısı davranış PASS veya release yetkisi üretmez.

## Kullanıcı adımları ve otomasyon sınırları

| Adım | Mevcut ürün profili |
| --- | --- |
| İlk erişim | Operatör tarafından sağlanır; public signup yok. |
| Proje ve bağlantı | Web üzerinden yönlendirmeli; isim ve gerçek runtime bilgileri kullanıcıdan gelir. |
| Runner kurulumu | Docker/Python hazırlığı ve iki terminal işlemi: gizli enrollment, runner başlatma. Her runner ayrı cache/credential. |
| Python kaynak kimliği | Açık inspection sonrası otomatik manifest/hash; terminalden SHA256 hesaplama/kopyalama yok. |
| HTTP/container kimliği | Bağımsız artifact identity veya immutable image digest kullanıcı tarafından sağlanır. |
| Tool/capability bilgisi | Mevcut sözleşmeler ve kullanıcı tanımı; genel otomatik framework keşfi yok. |
| Senaryo taslağı | Mevcut deterministik generator; görev, fixture ve kritik beklentiler kullanıcıdan gelir. |
| Fixture/oracle | Desteklenen türlerde structured editor; özel profillerde advanced fallback. AI önerisi üretilmez. |
| Review/approval | Bağımsız insan doğrulaması ve açık onay gerekir. |
| Freeze ve execution | Açık seçim/başlatma sonrası runner/controller yürütmesi ve delivery otomatik. |
| Rapor | Mevcut deterministic evidence'dan otomatik; historical PASS release izni değildir. |
| Regression | İki koşu ve iki doğru canonical private dosya seçimi ile paylaşım onayı gerekir. Otomatik baseline promotion yok. |

Sentetik uçtan uca akışta **0 manuel SHA256, 0 runtime JSON ve 0 rule DSL** girişi
doğrulanır. Bu yetenekler önceki Sprint 3 paketlerinden gelir; S3-06 bunları aynı
ürün yolunda birleştirir. Terminal gereksiniminin sıfırlandığı veya oracle'ın kendini
doğruladığı iddia edilmez. UI approval adımları test tarafından simüle edilir;
bağımsız gerçek müşteri/onaycı pilot çalışması değildir.

Python, HTTP, immutable container ve bildirilmiş sıralı Python multi-agent profilleri
mevcut adapter sınırlarında korunur. OpenAPI/MCP sözleşme keşfi native LangGraph,
CrewAI, AutoGen veya genel multi-agent topology discovery değildir. Özel tool,
observer ve unsupported framework entegrasyonu hâlâ manuel uyarlama gerektirebilir.

## Değişiklik kapsamı

- Backend: `workspace_overview.py`, `service.py`, `http.py`.
- Web: `index.html`, `app.js`, `app.css`, `workspace.js`, `reports.js`.
- Testler: `test_s3_workspace.py`, `test_s3_workspace_docker.py`, `test_test_layers.py`.
- Browser testleri: `test_s2_runner_status_ui.py`, `test_s3_connection_ui.py`,
  `test_s3_source_ui.py`, `test_s3_scenarios_ui.py`, `test_s3_review_ui.py`,
  `test_s3_reports_ui.py`, `test_s3_workspace_ui.py`.
- Doğrulayıcılar: `check_s3_product_ui.py`, `workspace_ui_support.py`,
  `s3_06_wheel_probe.py`, `check_phase7_ui.py`, `check_sprint1_review_ui.py`,
  `check_wheel.py`, `s3_01_wheel_probe.py`–`s3_04_wheel_probe.py`.
- Paket/CI: `MANIFEST.in`, `.github/workflows/ci.yml`.
- Belgeler: `phase7-onboarding.md` ve bu rapor.

Yerel screenshot, JUnit, source manifest, teşhis ve paket çıktıları `artifacts/`
altındadır; Git kapsamına alınmaz. Gerçek kullanıcı state/credential/cache/signing
key/backup dosyaları ve çalışan kullanıcı süreçleri kullanılmadı veya değiştirilmedi.

Önerilen commit: `feat: unify the self-service workspace and product acceptance`.
Commit/push yapılmadı; Sprint 4/5 implementasyonuna başlanmadı.

## Kabul kararı ve kalan sınırlar

| S3-06 kabul alanı | Durum |
| --- | --- |
| Mevcut ürün/UX denetimi ve önceki özelliklerin korunması | Baseline ekranları/kod incelemesi ve 1452 eski kimlikle doğrulandı. |
| Application shell, responsive tasarım ve erişilebilir navigasyon | Gerçek Chromium desktop/mobil, history/reload ve keyboard kontrolleri geçti. |
| Gerçek yetkili verilerle Overview | Güncel snapshot, unknown, redaction, authorization ve readonly testleri geçti. |
| Guided onboarding, runner/source/runtime | Gerçek CLI subprocess, güvenli stdin, kaynak inceleme ve hash'siz kayıt geçti. |
| Catalogue, structured review ve approval | Mevcut pagination/idempotency, typed round-trip, CAS, source/revision ve frozen pin kontrolleri korundu. |
| Execution/evidence/regression | Pozitif, negatif, error, preflight ve doğru private kanıt çiftiyle doğrulandı. |
| Güvenlik/geriye uyumluluk | Tenant/project isolation, revoked/expired authority, XSS, late response ve legacy akışlar geçti. |
| Paket ve recovery kabulü | Temiz runtime-only wheel, Docker/Chromium, native ACL ve sentetik restore geçti. |
| Sprint 4/5/6 bağlantıları | Tasarım notları hazır; otomatik discovery/AI generation/promotion uygulanmadı. |
| Yayın/CI | Bu turda yetkilendirilmedi; commit/push ve yeni Actions kabulü bekliyor. |
| AG-075 / Phase 7 genel kapısı | BLOCKED / PENDING EXTERNAL VALIDATION; değiştirilmedi. |

S3-06'nın tanımlı private-pilot profili için yerel kabul engeli kalmadı. Sprint 3'ün
yayın/CI kapanışı ayrı onay ve yeni CI kanıtı gerektirir. Public SaaS signup, managed
execution/hostile multi-tenancy, bağımsız remote attestation, native framework ve
multi-agent discovery, AI fixture/oracle önerileri ve continuous baseline automation
tamamlanmış sayılmaz. Büyük projelerde görünüm/query sınırları uygulanır; unknown
durumu güvenlik/başarı skoru değildir. Unsaved browser draft'ları reload/logout
sonrasında tutulmaz; kaydedilmiş review ve approval verisi repository'de korunur.

Başlangıç erişimi, Python/Docker hazırlığı, runner'ın yerel kurulumu, gerçek agent ve
tool/observer eşlemesi, bağımsız oracle incelemesi ve private comparison dosyalarının
seçimi hâlâ insan/operatör işi içerir. Aynı onaylı test paketini başka sürüme bağlamak
için mevcut API işlemi artık UI'da sunulur; ayrı manuel HTTP/CLI isteği gerekmez.
Gelecekte otomasyon bu sınırları açıkça modellemeli; critic/model önerileri human
approval veya deterministik gate yerine geçmemelidir.
