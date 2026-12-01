# S3-02 — Yönlendirmeli runner ve kaynak yapılandırması

## Kullanıcı akışı

S3-01'in üç adımlı bağlantı sihirbazı korunur. Python modül/giriş noktası ve
workspace'e göre kaynak klasörü belirtilir; uygun proje runner'ı seçilir ve kaynak
incelemesi açıkça başlatılır. Tamamlanan sonuç bağlantıya kaydedilir. Desteklenen
Python akışında terminalden SHA256 hesaplama ve hash kopyalama adımları kaldırılır.
Container için immutable image digest'i yeniden yazılmaz; HTTP için operatörün
bağımsız servis artifact/sürüm kimliği gerekir. HTTP URL'si hash yerine geçmez.

Runner kurulumu hâlâ yerel operatör işlemidir. Sihirbaz Windows/POSIX komut
şablonları ve kopyalama sunar; tarayıcı komut çalıştırmaz. Yeni runner enrollment
yetkisi proje admin'indedir. Gizli input ve açık `--enrollment-stdin` yolu korunur;
token/credential komut argümanına veya browser storage'a konmaz. Mevcut runner
komutuna kaynak okuma iznini ayrıca vermek için `--inspect-sources` eklenir.
Her runner ayrı özel cache kullanır. Kaynak workspace'i operatör belirler.

Runner seçimi S2-06'nın bağlantı, yetki, execution ve recovery durumlarını kullanır.
Recent contact canlı process garantisi değildir. Recovery gerektiren runner'ın
cache'i silinerek veya yeni execution ile sorun giderilmeye çalışılmaz. Eski
server/runner veya desteklenmeyen profil için açık manuel yapılandırma yolu vardır.

## Ayrı ve sınırlı protokol

Kaynak işlemleri mevcut `objects` tablosunda sürümlü, controller HMAC'i ile bağlanmış
kayıtlardır; SQL schema migration veya behavioral queue job türü eklenmez.
`source-capabilities`, `source-inspection/claim` ve `source-inspection/finish`
runner endpoint'leri; proje kapsamındaki `source-runners`, `source-inspections`
oluşturma/okuma/iptal endpoint'lerinden ayrıdır. Agent-writer yalnız bu amaç için
gerekli runner özetini görür; admin runner inventory yetkisi genişletilmez.

İstek project, issuer authority, seçili runner, process session, workspace identity,
draft ID, normalize runtime scope ve request key ile bağlıdır. Claim tek SQLite
transaction'ında bir kez yapılır. Lease hash'i saklanır; opaque lease yalnız runner'a
gider. Sonuç aynı bağlar ve geçerli lease ile kabul edilir. Farklı proje/runner,
değişmiş runtime, eski session, revoke, iptal, süre aşımı ve tutarsız manifest reddedilir.
Claim edilmiş fakat kaybolmuş işlem otomatik yeniden dispatch edilmez. Bağlantıya
kayıt ve tek kullanımlık inceleme tüketimi aynı transaction'dadır.

Durumlar queued, inspecting, completed, registered, failed, cancelled, expired ve
invalidated olarak ayrılır. `completed` kayıtlı fingerprint değildir. Registered
kayıt process restart'ından sonra aynı workspace ve güncel yetkiyle kullanılabilir;
in-flight kayıt eski process session'ından devralınmaz. GET iş başlatmaz; mevcut
authentication abuse sayaç yazımları ayrı kalır. Kaynak işlemi finish ACK, cache
acknowledgement, usage, cleanup kanıtı, behavioral PASS veya release yetkisi üretmez.

## Dosya güvenliği ve kimlik

Mevcut canonical Python source digest algoritması tekrar kullanılır. Yalnız açıkça
seçilmiş giriş modülü, include `.py` dosyaları ve gerekli mevcut package init'leri
okunur. Repository discovery, agent import/çalıştırma veya dependency installation
yoktur. `.env`, key dosyaları ve seçilmemiş kaynaklar gönderilmez. Controller'a
dosya içeriği veya dosya adı yerine path digest'i, content digest'i ve byte sayısı
iletilir. Hash isim gizleme şifreleme değildir; tahmin edilebilir isimler sözlük
ile çıkarılabilir. Runtime'ın açık relative source alanları yine kullanıcı metadata'sıdır.

Traversal, absolute path, symlink, junction/reparse point, hardlink/alias ve workspace
değişimi reddedilir. POSIX descriptor-relative `O_NOFOLLOW`; Windows reparse nesnesini
açan handle'lar ve delete/write paylaşım sınırları kullanılır. Native okuma izinleri
korunur; okunamayan dosya fail-closed olur. Workspace kimliği canonical path ve dosya
kimliğine bağlıdır; gerçek absolute path sunucuya aktarılmaz.

İki eşit okuma ve açık descriptor metadata/identity kontrolleri yapılır. Bu sonlu
tutarlılık kanıtıdır, volume snapshot veya hostile host'a karşı attestation değildir.
Execution öncesi ve build'in gerçekten kopyalayacağı byte'larda digest ve workspace
kimliği yeniden doğrulanır. Eski hash'le değişmiş kaynak çalıştırılmaz; build'e alınan
doğrulanmış byte'lar sonraki host değişiminden etkilenmez.

Limitler: 128 dosya, dosya başına 1 MiB, toplam 8 MiB, 5 saniye okuma bütçesi,
6 saniye child hard deadline; 15 saniye lease, 120 saniye istek ve tamamlanınca
600 saniye kayıt penceresi. Runner başına bir aktif inceleme, proje başına dakikada
dört istek ve mevcut object/storage kotaları uygulanır. Yetkili operatörün açık
isteği dışında tarama yoktur. Metadata mevcut proje verisi olarak tutulur; otomatik
metadata retention/temizleme garantisi eklenmez.

## Uyumluluk ve güven sınırı

Yeni inspected runtime profili `source_inspection_version=1` taşır. Eski manuel
runtime'larda alan serialize edilmez; eski fingerprint'ler korunur. Yeni runner
eski server'ın 404 yanıtında manuel queue yolunu korur. Eski runner yeni server'da
incelemeye bağlı işleri claim edemez. Eski extra-forbid binary yeni profili reddeder;
bu güvenlik profilinin eski binary ile downgrade yürütülmesi desteklenmez. Yeni
profil pinned source/workspace bağları olmadan IntegrationPlan'da da reddedilir.

Runner tarafından bildirilen metadata bağımsız remote attestation değildir.
Controller HMAC'i bağlamın sonradan değişmesini yakalar; runner host'unun doğru
olduğunu kanıtlamaz. Güvenilen, tercihen ayrı OS hesabı ve özel workspace/cache
gereksinimi sürer. Revoke/cancellation sonrası dış etkileri kesin geri alma veya
distributed exactly-once garantisi yoktur. S2 admission, cleanup, finish receipt,
human approval ve deterministik gate sözleşmeleri değişmez.

## Sprint 4 bağlantıları ve kapsam dışı

Sürümlü manifest/scope/request kimliği gelecekte provenance ile discovery sonuçlarına
bağlanabilir. Bildirilen, dosyalarda gözlenen ve doğrulanamayan bilgiler ayrıdır.
Framework detection, tool/capability inventory, risk analysis ve internal
discovery/generator/security/critic rolleri sonraki tasarıma ayrılmıştır; LangGraph,
CrewAI, AutoGen veya native multi-agent discovery bu pakette uygulanmamıştır.
Gelecekte ModelGateway yardımcı olabilir; model kararı deterministic gate ve insan
onayının yerine geçmez. Mevcut sıralı Python multi-agent/advanced JSON yolu korunur.
AG-075 dış pilot bekleyişi değişmez.

Kaynak incelemesi → kimlik kaydı → execution'da pin eşleşmesi → preflight → davranış
değerlendirmesi → release authorization birbirinden ayrı aşamalardır. Henüz manuel
olanlar: runner kurulum/enrollment, workspace ve giriş noktası, tool izinleri,
HTTP kimliği, fixture/oracle incelemesi, approval ve frozen suite seçimi.

## Sonraki Sprint 3 paketleri için ürün tasarım notu

S3-02 mevcut teknik paneli işlevsel olarak genişletir; kapsamlı dashboard yeniden
tasarımı bu paketin kabul koşulu değildir. Sonraki paketlerde Overview, Agents,
Scenarios, Test Runs, Regression, Runners ve Settings navigasyonu; uzun tek sayfa
yerine görev odaklı ekranlar; teknik ayrıntılar için progressive disclosure;
anlaşılır runner durum göstergeleri ve açık sonraki adım yönlendirmesi ele alınmalı.
Dil, tipografi, spacing ve form tasarımı tutarlı olmalı; yinelenen güvenlik metinleri
anlamı kaybolmadan sadeleştirilmeli. Desktop/mobil ve klavye erişilebilirliği kabul
ölçütü olarak korunmalı. Bu not S3-03 veya Sprint 4 implementasyonunu başlatmaz.
