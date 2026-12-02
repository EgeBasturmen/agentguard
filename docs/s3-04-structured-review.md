# S3-04 — Yapılandırılmış fixture, oracle ve review

Bu paket yeni AI oracle üretimi veya otomatik approval değildir. Desteklenen JSON
ve kontroller mevcut deterministik motor, generation provenance, insan incelemesi
ve frozen suite/admission sözleşmelerine bağlanır. AG-075 dış pilot beklemeye devam
eder. S3-05 ve Sprint 4/5 bu çalışmada başlatılmaz.

## Kullanıcı akışı

Senaryolar → Yeni taslak üret → **Başlangıç ortamını ve kuralları alanlarla düzenle**.
Görev hâlâ kullanıcı tarafından girilir. Başlangıç ortamında alan/liste öğesi eklenir,
tip seçilir ve değer girilir. Beklenti editörü yol parçalarını ayrı alanlarda alır;
`note.txt` tek anahtardır, elle backslash/JSON escaping gerekmez. Kuralın beklenen
değeri fixture veya agent çıktısından otomatik doğru kabul edilmez.

Gelişmiş JSON/kurallar açılabilir; mevcut alanlar ve desteklenmeyen kurallar
korunur. **Alanları gelişmiş görünüme aktar** yalnız yerel taslağı sunucuda canonical
metne çevirir, generation veya approval yapmaz. Advanced metinde düzenleme yapılırsa
alan editörü ayrılır; eski bir widget yeni metni sessizce ezmez.

Senaryo kartında görev, başlangıç verisi, beklenen/yasak davranışlar ve oracle
kaynakları incelenir. Kesin değer tipleri sunucudaki canonical veriden alınır.
Bütün verdict'ler unknown/confirmed/rejected modelindedir; proposed ayrı bir
backend review verdict'i değildir. Taslak/provenance önerisi unknown olarak
insanın kararını bekler. Fixture ve sınıflandırma bağımsız doğrulama kutuları açık
onay ister. İnceleme kaydedilir, ardından bu revision onaylanabilir. Bu işlemler
behavioral execution, PASS veya release authorization üretmez.

## Destek kapsamı

| Alan | Yapılandırılmış destek | Sınır / fallback |
| --- | --- | --- |
| Fixture | Object root; nested object/array; string, integer, float, boolean, null | Environment kuralları ayrıca geçerlidir; her JSON fixture her ortamda geçerli değildir. |
| Filesystem | `files` altında string içerik | Sayısal/nesne dosya içeriği readiness üretmez. |
| Memory | Mevcut motorun JSON state sözleşmesi | Host memory/framework keşfi değildir. |
| Dataset | `documents` ve document içindeki string `content`; desteklenen metadata alanları | Document adı ve reset/snapshot kısıtları backend tarafından korunur. |
| Browser/database/inbox/calendar/clock/HTTP | Mevcut fixture şemasının JSON alanları genel editörde temsil edilebilir | Bu paket yeni adapter veya bağımsız profile özel form üretmez; gerçek adapter doğrulaması belirleyicidir. |
| Beklenen state | Yol parçaları + tipli beklenen değer | Kök `$` ve kaçışlı anahtarlar canonical olarak üretilir. |
| Unchanged | Yol parçaları | Mevcut mutation journal/assertion anlamı korunur; yalnız final state eşitliği değildir. |
| Tool sayısı | `times`, `max_times`, 0 ile yasak çağrı | Backend gerçek tool/capability/policy uyumluluğunu denetler. |
| Tool parametreleri | `tool_arguments@1.0.0`, bağımsız beklenen object ve `min_calls` | Completed audit çağrılarında exact argument equality; kısmi JSON eşleşmesi değildir. |
| Diğer evaluator'lar | Mevcut output/state/temporal/RAG/coding/turn/judge/recovery tanımları scenario ağacında korunup düzenlenebilir | Her evaluator için özel operatör formu yoktur; registered schema ve execution evidence kuralları değişmez. |
| Invariant | Mevcut kayıt canonical scenario ağacında / gelişmiş yolda korunur | Doğrudan invariant şu an legacy refund türüyle sınırlıdır; genel expression veya yeni domain evaluator'ı eklenmedi. |

Alan editörü 16 seviye, 512 node ve 256 KiB tipli ağaç sınırı kullanır. Sınır dışı
mevcut scenario tam canonical JSON ile advanced fallback sunar; veri kesilmez,
kayıp alanla yeni revision üretilmez. Büyük fixture/rule için mevcut generation ve
candidate byte/schema sınırları ayrıca geçerlidir. Çok uzun veya sınırsız editor
render'ı desteklenmez.

## Canonical tip ve serialization sözleşmesi

Yeni `POST /api/projects/{project}/authoring` yalnız proje okuma yetkisiyle taslak
çevirisi / read-only case görünümü sağlar. `schema_version=1` ve
`authorizes_release=false` döndürür. Bilinmeyen format UI tarafından reddedilir.
`decode`, `compile`, `case`, `scenario`, `decode-scenario` modları generation,
execution, recovery, review veya approval başlatmaz. Business DB ve scenario DB
read-only snapshot ile okunur; schema initialization/migration yapılmaz.
Authentication abuse sayaçları mevcut ayrı DB sözleşmesinde yazılabilir.

Object entry'leri anahtar/node çiftleridir; duplicate key reddedilir. Array sırası
korunur. Integer ve float değerleri tip etiketli decimal metindir; JS `Number`
üzerinden round-trip yapılmaz. Böylece `1`, `1.0`, `true`, `null` ve büyük integer
ayrı kalır. Non-finite sayı, geçersiz sayı sözdizimi ve nonzero değeri sıfıra düşüren
float underflow reddedilir. Number tipi IEEE/Python float kapsamındadır; arbitrary
precision decimal veya fatura muhasebesi tipi vaat edilmez.

Advanced request metni browser'da yalnız syntax kontrolünden geçirilir; fixture ve
rules sayıları JSON.parse → JSON.stringify ile yeniden yazılmaz. Backend strict JSON,
schema, credential redaction ve candidate validation uygulamayı sürdürür.
`__proto__`, Unicode, nokta, boşluk, `$` ve backslash anahtarları property assignment
veya HTML injection olarak çalıştırılmaz. Path segment boşluğu/escaping motorun
parse_path/join_path sözleşmesiyle doğrulanır; boş anahtar path segmenti desteklenmez.

Yapılandırılmış kurallar sınırlı `check {"group":...,"check":...}` deklarasyonuna
çevrilir. Yalnız mevcut ExpectedState/ForbiddenChange/ToolExpectation/Invariant ve
registered EvaluationSpec şemaları kabul edilir; expression, Python veya shell
çalıştırılmaz. Mevcut expect/unchanged/tool/require DSL'i korunur. Supported DSL'nin
yazımı canonical check biçimine dönüşebilir; garanti check anlamı, değer tipi ve
oracle kimliğidir, byte eşitliği değildir. Temsil edilmeyen rule text/version/URI/id
advanced row olarak aynen korunur. Bu değiştirme yalnız yeni taslak/generation
isteğinde yapılır; eski source veya approval kayıtları dönüştürülmez.

## Review, CAS, revision ve approval güvenliği

Sprint 1 atomik SQLite transaction'ı, source/revision fencing, review CAS ve frozen
suite pin doğrulamaları korunur. Yeni isteğe bağlı `expected_review_fingerprint`
approval CAS'ı operatörün gördüğü review ile güncel kaydı eşleştirir; mismatch 409
`REVIEW_CHANGED_RELOAD` olur, approval/audit yarım yazılmaz. Yeni case görünümü
`approval_concurrency=review-fingerprint-v1` ilan eder. Eski API çağrıları bu alanı
vermeden mevcut güncel review doğrulamasıyla çalışabilir; zorunlu API breaking change
ve migration yoktur. Dolayısıyla yeni operatör-intent CAS garantisi capability'yi
kullanan istemci için geçerlidir; eski istemcilere geriye dönük uydurulmaz.

Approval düğmesi ancak authoritative readiness, reviewed durum, scenario fingerprint,
kaydedilmiş tüm confirmed verdict'ler ve iki confirmation sağlanınca etkinleşir.
Yerel düzenleme tekrar save ister. Disabled UI backend authorization değildir;
API bypass, eksik onay, yanlış proje, stale source/revision yine server'da reddedilir.
Save sırasında aynı kartın kontrolleri acknowledgement ve refresh bitene kadar
kilitlenir; geç yeniden render yeni seçimi ezmez. Hatalarda alanlar korunur.

Conflict'te güncel review ayrı gösterilir. **Güncel review temelini kullan; seçimlerimi
koru** yalnız açık operatör işlemiyle yeni CAS temelini seçer; otomatik save/approve
yapmaz. Başka bir concurrent değişiklik tekrar CAS conflict üretir. Yerel draft'lar
sadece bellekte, proje/object ID/revision/candidate fingerprint bağıyla ve 50 kayıt
sınırıyla tutulur. Sınırda önceki taslaklar sessizce silinmez; açık uyarı verilir.
Logout/proje değişimi temizler. Tam browser reload'da kaydedilmemiş form için kalıcı
storage garantisi yoktur; kaydedilmiş review backend'den tekrar yüklenir.

Structured revision; görev, initial_state ve mevcut kontrolleri canonical scenario
üzerinde düzenler. Önizleme önce/sonra tipli farkı gösterir (ilk 100 fark); büyük
unsupported kayıtta tam metin karşılaştırması gerekir. Gerekçe ve açık yeni revision
isteği gerekir. Yeni revision önceki review/approval'ı devralmaz; önceki approved/
reviewed sürüm stale olur ve frozen suite/admission yeniden doğrulanmalıdır. Runtime,
agent source pin veya source registration bu editor üzerinden değiştirilmez.

Legacy server'da authoring API veya yeni JS asset bulunmayabilir. Advanced yol ve
eski review akışı açık uyumluluk uyarısıyla korunur. Güncel backend'de asset/format
veya kesin case verisi doğrulanamazsa yeni review/approval yolu fail-closed kalır.
Legacy mode'a otomatik yeni güvenlik garantisi atfedilmez.

## Gelecek AI önerileri ve ürün sınırları

Sprint 5'te öneri; versioned discovery revision, source fingerprint, generation/request,
proposal identity, provenance, önerilen fixture/check ve belirsizlik bilgilerini
birlikte taşımalıdır. Bildirilen, gözlenen, model önerisi ve insan doğrulaması farklı
alanlardır. Mevcut schema'da olmayan alanlar varmış gibi kabul edilmez. Discovery,
Security, Behavior, Side Effect, Scenario, Fixture/Oracle, Performance ve Critic
rolleri yalnız ölçülebilir fayda sağlarsa değerlendirilecek tasarım notlarıdır.
Critic/ikinci model ground truth, authoritative oracle veya release gate değildir.

Policy-based automation ancak açık, sürümlü, önceden yetkilendirilmiş ve test edilmiş
politikalarla ayrıca tasarlanmalıdır. Mevcut human approval ve deterministik motor
değişmedi. Bu pakette yeni LLM agent rolü, framework discovery, AI scenario/oracle
üretimi veya ücretli model çağrısı yoktur.

Kullanıcı hâlâ agent/runner bağlantısını, görev ve bağımsız beklentileri, fixture'ın
anlamını, kritik onayları ve test başlatmayı sağlar. Temel fixture ve dört kural
türünde JSON/DSL yazma gereksinimi kaldırılır; ileri evaluator/invariant ve büyük
unsupported verilerde generic tree veya advanced canonical JSON gerekir.


## Ek doğruluk düzeltmesi ve doğrulama notu

Accepted response kaybında review/approval sonucu belirsizdir; otomatik retry veya
başarı/başarısızlık uydurulmaz. Kullanıcı güncel kaydı incelemelidir. Approval RPC'si
belirsizse yeni approval/list refresh'e kadar kapalı kalır. Bu distributed transaction
veya exactly-once approval garantisi değildir.

İzole yüksek paralellikte snapshot deadline hataları ve bir output-reader kapanış
uyarısı gözlendi; bunlar başarılı test kanıtı sayılmaz. Output-reader için gerçek
file handle'ının owner tarafından read öncesi kapatılması Event bariyerleriyle
regresyonda yeniden üretildi. Yalnız gerçekten closed stream'deki ValueError normal
kapanış sayılır; açık stream ValueError'ı hâlâ yükselir. Output limitleri, deadline,
IPC/evidence, cleanup ve gate kontrolleri değiştirilmedi. Sıralı tam Docker ve
Chromium doğrulamaları yerel kabul için ayrıca gerekir.
