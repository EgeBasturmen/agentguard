# S3-03 — Senaryo yönetimi ve generation organizasyonu

Uzun vadeli hedef **Autonomous AI Agent Testing, Security & Regression Platform**:
bağlantıdan sonra discovery, risk analizi, öneriler, yürütme ve regresyon mümkün
olduğunca otomatikleşmeli. Bu belge mevcut otonom discovery/AI generation iddiası
değildir. S3-03 mevcut deterministik generator ve insan onayını ölçeklenebilir bir
yönetim akışına bağlar; Sprint 4/5 AI rollerini uygulamaz. AG-075 dış pilot bekliyor.

## Kullanıcı akışı

Senaryolar navigasyonu arama, agent bağlantısı, üretim grubu, kategori, hazırlık,
insan onayı ve sıralamayı bir araya getirir. Kaynak artifact kimliği, revision,
köken ve risk paketi gelişmiş filtrelerdedir. Varsayılan en yeni 25 kayıt gösterilir;
25/50/100 sayfa boyutu seçilebilir. Teknik metadata ve review formu ayrıntıda açılır.
Yeni üretimden sonra yeni grup seçilir; ilk 50 eski kaydın arkasında kaybolmaz.
Toplam, filtrelenmiş ve görüntülenen sayılar ayrıdır. Bunlar davranış kapsamı değildir.

Agent'lar, Senaryolar, Test koşuları, Regresyon, Runner'lar ve Ayarlar/destek mevcut
işlevlere yönlendirir. Overview veya henüz bulunmayan özellik için sahte panel yoktur.
Bu kademeli vanilla JavaScript navigasyonudur; tüm ürünün yeni SaaS frontend'i değildir.

Sayfa/filtre değişince seçimler temizlenir. Yalnız mevcut sayfadaki onaylı ve güncel
revision'lar frozen suite'e gönderilir; sunucunun 20 case sınırı değişmez. Toplu
approval/execution eklenmez. Review formu kaydı tekrar yükler; optimistic fingerprint,
source/revision invalidation ve repository approval kuralları korunur. Yeni revision
ve retire işlemleri gelişmiş yönetim yolunda mevcut API'leri kullanır. Kapsamlı
oracle editörü bu pakette yoktur. Geç yanıtlar proje, view epoch ve liste nesline
bağlanır; logout/proje/filtre değişiminden sonra eski kartlar geri yüklenmez.

## Listeleme sözleşmesi

`GET /api/projects/{project}/scenario-catalogue` mevcut `GET .../cases` array/offset
API'sinden ayrıdır; eski istemciler değiştirilmez. Yeni endpoint mevcut proje okuma
yetkisini ister. Controller/project kaynakları ve repository aynı koordinasyon
kilidi ve read-only SQLite transaction'ında okunur. Repository şeması initialize
edilmez; listing migration, approval, generation, execution veya recovery başlatmaz.
Authentication abuse sayaçları ayrı DB'de normal olarak yazılabilir.

Parametreler:

| Alan | Sözleşme |
| --- | --- |
| `limit`, `cursor` | 1–100; HMAC ile imzalı, 10 dakika ömürlü sürümlü cursor |
| `q` | En fazla 160 karakter; ad, görev, case/object ID ve bağlantı adında literal casefold araması |
| `sort` | `newest`, `oldest`, `name`; timestamp/ad eşitliğinde object ID belirleyicidir |
| `connection`, `artifact_digest`, `revision` | Bağlantı ID, 64 hex artifact, pozitif revision |
| `category`, `status`, `ready`, `active` | Kayıtlı kategori; repository durumu; incelemeye hazırlık; emekli/aktif |
| `generation` | Kayıtlı grup ID veya grup bağı bulunmayanlar için `legacy` |
| `origin`, `risk` | Gerçek Source.kind / risk Source.pack; `unknown` bilgi olmayanları seçer |
| `severity` | Şu an yalnız `unknown` desteklenir; kritik/yüksek seviye uydurulmaz |

Cursor proje, normalize query/limit, liste snapshot hash'i ve konuma bağlıdır.
Insert, revision/source değişimi, review/approval veya retirement snapshot'ı
değiştirirse sonraki sayfa `SCENARIO_LIST_CHANGED_RELOAD` ile reddedilir. Kullanıcı
yeniler; eski cursor ile kayıt atlama/tekrar oluşmuş gibi sessiz devam edilmez.
Snapshot aynıysa eşit timestamp dahil kararlı sıra korunur. Bu, mutable dataset'te
uzun süre saklanan materialized snapshot veya distributed exactly-once garantisi değildir.

Yeni endpoint kayıtlı review/status'u repository'den alır; static schema doğrulaması
yanında güncel source ve en son revision bağını kontrol eder. Retired/stale veya
bağı değişmiş revision incelemeye hazır gösterilmez. Hazırlık behavioral PASS, runner
teması, source pin eşleşmesi, preflight veya release authorization değildir.

Filtreler parametreli project sorgularından alınan bounded veri üzerinde uygulanır;
SQL'e arama/sıralama ifadesi birleştirilmez. En fazla 5000 case+generation nesnesi,
32 MiB payload ve 8 saniye query bütçesi vardır; SQLite VM de süreyle kesilir.
Seçilen item payload'ı yaklaşık 2 MiB, toplam yanıt 3 MiB ile sınırlıdır. Byte sınırı
sayfa boyutundan önce dolarsa daha az kayıt ve devam cursor'ı döner; kayıtlar kaybolmaz.
Limit aşıldığında eksik kapsamı tam gibi göstermek yerine `SCENARIO_QUERY_BUDGET`
döner. Mevcut planın toplam object/storage kotaları ayrıca geçerlidir: developer
500, pilot 2000 object; bunlar yalnız scenario sayısı değildir. Generation request
başına 20, yönetim frozen suite başına 20 case sınırları değişmemiştir.

Read model bounded tarama ve canonical validation kullanır; büyük ölçekli full-text
index veya durable secondary search index değildir. Bin kayıt sentetik fixture'ı
test kapsamındadır; genel latency SLA veya sınırsız binlerce kayıt iddiası yoktur.
Koordinasyon kilidi sırasında başka controller işlemleri bekleyebilir; yoğun yük
ve dağıtık/managed yürütme için indeksleme/read snapshot tasarımı ayrıca ölçülmelidir.

## Generation grubu ve idempotency

Mevcut objects tablosunda `kind=generation` kaydı ve case'in dış payload'ında
`generation_id` kullanılır. Candidate schema ve fingerprint algoritması korunur;
mevcut kayıtların kimlikleri/fingerprint'leri dönüştürülmez.
Grup: project, issuer key, connection, o andaki artifact kimliği, runtime fingerprint,
varsa source inspection ID, generator method, request hash ve ilk case ID'lerini
kaydeder. Revision'lar gerçek parent generation bağını korur; eski kayıtlara geriye
dönük grup/üretim kimliği uydurulmaz. Grup sayısı ilk üretilen kayıt sayısıdır; mevcut
approved/draft toplamı veya revision sayısı değildir. Legacy artifact bilgisi mevcut
connection referansıdır; geçmiş generation snapshot'ı olduğu iddia edilmez.

Yeni management generation'larında case kimliği grup kapsamında ayrılır; aynı
payload ile bilinçli yeni grup eski review/approval kaydını otomatik devralmaz.
Key'li yeni isteklerde source ID'leri de grup kapsamında ayrılır; başka görev/grup
oluşturmak önceki bağımsız grubun onayını veya frozen suite'ini değiştirmez. Orijinal
generator case/source kimlik ve fingerprint eşlemesi ek provenance'da korunur;
source content ve bağımsız oracle tanımları değiştirilmez. Key'siz legacy çağrılar
mevcut shared-source invalidation davranışını korur. Açık revision/source değişimi
aynı scoped kimlikleri hedeflediğinde S1/S2 stale approval fencing'i geçerlidir.
Yeni grup oluşturmak global politika güncelleme/revoke komutu değildir; eski
sürümleri emekliye ayırmak veya değiştirmek operatörün açık işlemidir. SDK generator'ı
aynı girdide deterministik kimlik üretmeye devam eder; management scope dönüşümü ayrıdır.

`POST .../generate` opsiyonel 32 hex `request_key` kabul eder. Yeni UI bir istek
kimliğini aynı project/payload/connection-source ve issuer için kullanır. Tekrarda
aynı grup/case nesneleri döner; ikinci audit veya duplicate case yaratılmaz. Farklı
payload, source, connection veya issuer ile aynı key `GENERATION_REQUEST_CONFLICT`
olur. Yetki her çağrıda tekrar doğrulanır. Başka proje aynı key'i kendi kapsamında
kullanabilir. Key vermeyen legacy istemci her çağrıyı bilinçli yeni üretim olarak
kullanmayı sürdürür. Bilinçli yeni UI işlemi **Yeni üretim başlat** ile yeni key alır.

Grup ve case nesneleri ile repository kayıtları Sprint 1'in çoklu SQLite atomik
transaction'ında yazılır; disk hatası, rollback veya process crash yarım accepted
grup bırakmaz. Başarı yalnız commit sonrası döner. Receipt metadata proje ömrü ve
object/storage kotaları kapsamındadır; TTL ile otomatik silinmez. Proje silinirse
receipt de gider. Bu kalıcı global exactly-once veya execution retry sözleşmesi değildir.

Kaybolmuş cevapta otomatik transport retry yoktur. Yeni API'de kullanıcı aynı
payload/key'i açıkça takip edebilir. Belirsizken değiştirilmiş girdilerle eski key
kullanılmaz. Tam sayfa reload request key'ini ve kaydedilmemiş formu kalıcı browser
storage'da saklamaz; kullanıcı grupları incelemelidir. Yeni bir key ile yeniden
üretim duplicate kayıt yaratabilir. Eski server'da idempotent generation garantisi
yoktur; belirsiz submission engellenir ve manuel kontrol önerilir.

Eski server yeni catalogue yolunu desteklemiyorsa UI eski paginated cases API'sine
döner; total/filtered bilinmiyor ve cursor/filter garantisi yok olarak gösterilir.
Kaynak inceleme, connection wizard ve manuel/HTTP/container profilleri korunur.

## Provenance ve sonraki otomasyon bağlantıları

`source_kinds`, `provenance_methods` ve risk pack isimleri gerçek candidate/source
metadata'sından gelir. Trace output'u PASS dese bile oracle doğru kabul edilmez.
Risk paketinin provenance'da bulunması o riskin davranış olarak kapsandığını kanıtlamaz.
Kaynağı olmayan bilgi unknown'dır; AI-generated veya bağımsız attestation etiketi yoktur.

Sprint 4/5 için sürümlü discovery run/revision, source inspection/fingerprint,
generation request, provenance ve oracle proposal ID bağları tasarlanabilir.
Discovery Agent, Security Agent, Behavior Analyst, Scenario Generator, Fixture/Oracle
Agent ve Critic ancak kanıtı etiketli öneri üretmelidir. Mevcut API bilinmeyen yeni
alanları kabul etmiş gibi göstermez; bu roller ve schema genişletmeleri uygulanmadı.
Gelecekte policy-based approval yalnız açık, sürümlü ve test edilmiş yetki/oracle
politikalarıyla değerlendirilmeli; otomatik selection risk/coverage kanıtını korumalıdır.
Mevcut human approval, bağımsız beklentiler ve deterministik release gate değişmez.

Runner kurulumu, agent giriş noktası/tool mapping, temel görev/fixture/kurallar,
kritik oracle onayı ve test başlatma hâlâ insan işlemleridir. Bunların otomatikleşmesi
ürün hedefidir; S3-03'te yapılmış özellik olarak sunulmaz.

## Kapanış doğrulaması ve sonraki ürün tasarımı

İlk yerel wheel denemesinde Chromium cache ortamı tanımlı değildi; Phase 8 browser
fixture başlangıcı başarısız oldu ve koşu kabul edilmedi. `PLAYWRIGHT_BROWSERS_PATH`
mevcut test Chromium cache'ine ayarlanarak tam runtime-only/Docker/browser koşusu
yeniden çalıştırıldı ve başarılı oldu. Timeout veya assertion gevşetilmedi.

Uzun vadeli analiz kapsamı mimari/framework, LLM görev başarısı, tool/API,
prompt injection/security, state/side effect, multi-agent handoff/coordination,
RAG/memory, reliability/recovery, latency/token/maliyet ve version regression'dır.
Her boyut müşterinin yetkilendirmesi, adapter desteği ve gözlemlenebilirliğine
bağlıdır; doğrulanamayan alan başarılı veya güvenli sayılmaz. Side Effect ve
Performance rolleri de Sprint 4/5'te yalnız ölçülebilir fayda sağlarsa değerlendirilir.
Bu roller, otomatik framework keşfi ve otomatik oracle üretimi bu pakette yoktur.

Sprint 3'ün kalan paketlerinde bağımsız görev ekranları, daha az teknik metin,
yapılandırılmış fixture/oracle editörleri, kompakt mobil filtreler, tutarlı durum
dili ve açık sonraki işlem yönlendirmeleri hedeflenir. Bu tasarım notu mevcut
ekranın tamamlanmış profesyonel SaaS deneyimi olduğu iddiası değildir.

İlk S3-03 CI koşusunda Windows 3.11'in son Chromium testi ve Windows 3.14'ün
eski iki-kayıp-yanıt recovery testi başarısız oldu. Chromium fixture'ı proje
option'ının seçilmesini tüm bootstrap'ın bitmesi sayıyordu; gecikmiş yanıt işareti
de gerçek HTTP fetch tamamlandıktan sonra konuyordu. Bunlar açık başlangıç/yanıt
bariyerleriyle ayrıldı. Eski recovery testinde üç gerçek exchange/tek acceptance
özelliği scheduler hızına bağlı kısa wall-clock bütçesiyle karışıyordu; mevcut
kontrollü deadline saati yalnız bu testte kullanılır. Gerçek HTTP, receipt,
accounting, attempt sınırı ve ayrı deadline-expiry testleri korunur. Bu kayıtlar
iki CI hatasının aynı nedenden geldiği veya production deadline hatası bulunduğu
iddiası değildir; production kodu ve timeout değerleri değiştirilmedi.
