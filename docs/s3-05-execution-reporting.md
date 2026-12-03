# S3-05 — Execution, evidence ve regression UX

Bu paket mevcut motor ve gate kararlarını sunar; yeni AI analizi, otomatik
root-cause, baseline promotion, deployment veya otonom regression execution değildir.
AG-075 BLOCKED / PENDING EXTERNAL VALIDATION kalır. S3-06/Sprint 4–6 başlatılmaz.

## Önceki sorunlar ve değişiklik

Eski run listesi yalnız ID/state/gate ve cleanup gösteriyordu. Seçili raporun
bağlamı listeden ayrı kalabiliyor; `.first` kullanan browser helper da timestamp/
sıralama varsayımına dayanıyordu. Yeni arayüz açık run seçimi, kimlik başlığı,
source/suite/type/tarih bağlamı ve generation/epoch fence kullanır. Refresh başka
run seçmez. Evidence/presentation metadata değişirse açık görünüm geçersizleşir.

İki doğrulanmış eski comparison sorunu düzeltildi: browser JSON parse/stringify
`1.0` değerini `1` yapıp canonical digest'i bozabiliyordu; retained artefaktın
varlığı kontrol edilirken payload hash'i ayrıca doğrulanmıyordu. Upload artık
canonical dosyanın orijinal metnini korur; server job/report digest, seal, retention,
artefakt hash/metadata ve varsa signed dispatch intent bağını doğrular.

## Read model ve güven sınırı

`GET /api/projects/{project}/execution-catalogue` ve
`GET /api/projects/{project}/runs/{job}/report` schema_version=1 sunar. Yeni DB
kolonu veya migration yoktur. `status_db` read-only SQLite snapshot ve mevcut
koordinasyon kilidi kullanılır; schema initialization, reconciliation, purge,
claim, recovery, review veya execution çağrılmaz. Authentication abuse DB sayaçları
ayrı mevcut sözleşmeye göre yazılabilir. Normal server'ın bağımsız maintenance
scheduler'ı da çalışabilir; rapor GET'i tüm server'ı salt okunur moda almaz.

Eski `/runs`, `/usage`, artifact-grant ve diğer API sözleşmeleri korunur. Eski
server catalogue desteklemiyorsa UI açık legacy uyarısıyla eski listeyi kullanır;
legacy run GET maintenance/reconciliation yapabilir. Ona yeni salt-okunur garantisi
atfedilmez. Rapor API'sindeki 404 kimlik hatası modern modda legacy fallback olmaz.

Catalogue: limit 1–100, q en fazla 160 karakter, kind preflight/behavioral,
state mevcut stored lifecycle veya read-time expired. Sıralama created DESC,id DESC.
Snapshot/query/project/expiry bağlı, ayrı HMAC domain'li cursor kullanılır.
5000 job, 32 MiB spec/artefakt ve süre bütçesi aşımı fail-closed olur; bu SaaS
ölçek/SLA garantisi değildir. Filtrelenen sayılar bütün test kapsamı değildir.

Job seal ve redacted presentation hash/retention kontrol edilir. S2-05 dispatch
intent'i varsa mevcut HMAC verifier ile spec/job/project/runner bağı doğrulanır;
execution intent kimliği gösterilir, lease veya signing key gösterilmez. Legacy
intent yoksa kimlik bağı uydurulmaz; legacy_unverified açıkça belirtilir.
Bu controller intent/receipt kontrolüdür, bağımsız remote execution attestation değildir.

Connection source digest enqueue sırasında bildirilen pin'dir.
registered_source_matches yalnız kayıtlı connection metadata eşitliğidir; private
workspace dosyalarının güncel incelemesi değildir. Eski kaynak veya suite sonucu
güncel release yetkisi olarak sunulmaz. Tüm sunumlar authorizes_release=false ve
recomputable=false taşır.

## Boyutlar ve bilinmeyenler

- Stored state ile read-time lease/deadline expiry ayrı alanlardır. Expiry okumada
  DB'yi değiştirmez. Leased/running heartbeat bildirimi agent invocation kanıtı değildir.
- Invocation/completion ancak runtime manifest boolean alanları bildirilmişse
  gösterilir. HTTP agent'ın canlı process'i veya gizli model kullanımı çıkarılmaz.
- Gate kararı, expectation/evaluator sonuçları, policy ve cleanup ayrıdır.
  Assertion başarısı unknown cleanup'ı PASS yapmaz; cleanup verified release değildir.
- Preflight agent_invoked=false ve behavioral counts bilinmiyor olarak gösterilir;
  yapılandırma desteği PASS değildir.
- Corrupt/missing/expired evidence BLOCK/unverified sunulur. Kaldırılmış evidence
  eski receipt üzerinden yeniden ALLOW olmaz. Bilerek redacted observation alanları
  boş/sıfır sayılmaz; historical receipt ayrıca tutulurken görünür değerlendirme
  yetersizse sunum BLOCK olur. DB'deki karar/receipt değiştirilmez.
- Failure kategorileri bilinen hata sınıfı/aşama ve gözlemlerden deterministik çıkar.
  Altyapı hatası sırasındaki failed check saklanır fakat tek başına agent bug'ı
  veya kesin kök neden olarak sınıflandırılmaz. Unsafe retry/cache silme önerilmez.

## State/tool/evaluator sunumu

Yalnız mevcut saklanan redacted evidence'tan sınırlı projection üretilir.
Private queued spec'ten eski gizli değer geri doldurulmaz. Beklenen state,
run.comparison_manifest.scenario'dan; actual yalnız mevcut after observation veya
aynı path'teki net mutation'dan alınır. Yoksa not_reported'dır; başlangıç state'i
son state diye varsayılmaz. Deleted field, gerçek null'dan ayrı gösterilir.

Scalar number'lar tipli decimal metindir: büyük integer ve 1/1.0 korunur. Büyük veya
complex değerler withheld/digest olarak gösterilir; ham private snapshot/UI dump yoktur.
Tool argument değerleri yeni görünümde gösterilmez; sınırlı key inventory, sequence,
status ve effect status sunulur. Policy/custom redaction mevcut endpoint'lerde korunur.
Net mutation ile audit mutation journal ayrı listelerdir. Aynı path'in tekrar
mutasyonu duplicate business transaction kanıtı değildir; restore edilmiş geçici
mutation net diff boş olsa da görünür. Gözlem yokluğu no-effect kanıtı değildir.
Assertion/evaluator/tool/net/journal ayrıntıları 200 kayıtla sınırlandırılır ve
truncation açıkça belirtilir. Technical projection ayrı disclosure içindedir.

## Usage ve performance

Server lease_wall_seconds accounting kaydı CPU veya agent çalışma süresi değildir.
Trace süresi yalnız tek run_started/run_completed, timezone'lu geçerli timestamp
çifti ve nonnegative finite aralık varsa bildirilir. Customer-reported interval'dir;
clock doğruluğu veya platform ölçüm garantisi değildir.

Model attempt kaydı, completed model kaydı ve doğrulanmış provider usage ayrı
alanlardır. Pre-network blocked kayıt ağ çağrısı sayılmaz. Error/unknown veya eksik
configured ledger'da toplam usage/cost bilinmiyor kalır; tutulan rezervler aynen
okunur. Maliyet yapılandırılmış fiyat tahminidir, fatura değildir. CPU/RAM ve
private transport retry sayısı raporlanmıyorsa None/not_reported kalır. Yeni model
çağrısı veya ücretli telemetry eklenmedi.

## Comparison ve private evidence

Run kartından Baseline/Candidate seçilebilir. İki dosya hâlâ kullanıcının açık
seçimidir; browser runner cache'ini otomatik okuyamaz. Mevcut manuel upload güven
sınırı genişletilmedi: canonical dosyalar mevcut authorized controller endpoint'ine
explicit submit ile gider, geçici bellekte işlenir; yeni upload automation veya
ham private rapor persistence eklenmedi. Kullanıcı bu controller güven sınırını
kabul etmiyorsa private dosyaları yüklememelidir.

Redacted export, envelope veya execution içermeyen dosya canonical diye kabul
edilmez. Yerel parse kimlik doğrulaması değildir; dosya-run eşleşmesini server yapar.
File read, project/login/logout veya ID/file değişiminde eski upload iptal edilir.
Özel byte, kimlik ve oracle uyumluluğunu core comparator doğrular. New/resolved/
unchanged assertion failure sayıları mevcut core bulgularından türetilir; uyumsuz
veya eksik çiftte sıfır başarı diye gösterilmez. Bir assertion giderilmiş olsa bile
state mutation changed gibi başka blocking finding comparison'ı BLOCK bırakabilir.
Bu durum otomatik baseline promotion veya deployment izni değildir.

İleride runner-owned comparison için scoped intent, immutable pair identity,
canonical digest binding, explicit disclosure policy ve aynı deterministik comparator
ayrı tasarlanmalıdır. S3-05 cache'e uzaktan erişim veya otomatik baseline seçimi eklemez.

## UI yaşam döngüsü ve sınırlar

Run listesi request generation ve project epoch ile korunur; seçili rapor ayrıca
run/detail generation'a bağlıdır. Filtre taslağı sırasında poll eski sorguyu tekrar
uygulamaz. Late report/compare response ve ağ hatası eski proje veya yeni seçim üzerine yazamaz.
Bozuk canonical JSON için dosya içeriğinden parça gösterebilen browser parse
hatası yerine sabit CANONICAL_JSON_INVALID kullanılır; transport/JSON hata
sınıfları belirsiz mutation sonucunu ayırmak için korunur.
Data policy değişikliğinde presentation digest, retention/job güncellemesinde durum
kimliği eski açık raporu geçersizleştirir. Blob URL'ler context temizliğinde bırakılır.

Aynı açık sayfada pending execution submit ikinci click'i engeller. Accepted enqueue
ile liste yükleme hatası ayrıdır. Belirsiz submit otomatik tekrar edilmez; UI yeni
execution'ı operatör incelemesine kadar bloke eder. Bu volatile browser guard'dır;
full page reload/başka client için durable global distributed transaction değildir.
S2 server idempotency, admission ve lifecycle fencing değişmedi.

## Gelecek AI analiz bağlantıları

Gelecek Finding kimliği; project, source/discovery revision, proposal, scenario,
execution ve evidence identity ile sürümlenmelidir. Bildirilen metadata, gözlenen
kanıt, AI önerisi, insan doğrulaması ve deterministik bulgu ayrı tutulmalıdır.
Discovery/Security/Behavior/Side Effect/Scenario/Fixture-Oracle/Performance/Critic
rolleri yalnız tasarım hedefidir. Architecture/framework discovery, LLM behavior,
coordination, RAG/memory, continuous testing ve genel güvenlik skorları mevcutmuş gibi
sunulmaz. Critic/ikinci model ground truth veya release gate değildir.

Sprint 4/5 sonrası hedef, AI önerilerini kompakt structured review ile incelemektir;
büyük ağaç veya onlarca kuralı manuel yazmak varsayılan ticari UX hedefi değildir.
Policy-based approval ve önceden yetkilendirilmiş automation ayrıca tasarlanmalıdır.
Mevcut human approval ve deterministik motor korunur.
