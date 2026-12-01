# S3-01 — Guided Agent Connection Wizard

Referans: `4347ed3bcf32ad8530ac5d36907d3f0c99e5cfc9`, aynı checkout ve
`codex/development`. S3-02 başlatılmaz; bu değişiklik deployment veya CI kapanışı değildir.

## Destek ve güven sınırı

Mevcut vanilla JavaScript, `POST projects/{project}/connections`, `safe_runtime`,
tenant authorization ve credential rejection yeniden kullanılır. Yeni DB schema,
queue protokolü, migration, agent discovery veya server-side kullanıcı kodu import’u yoktur.

Üç adım: entegrasyon seçimi → çalışma ayarları → hash/inceleme/kayıt.
Python referansı ve göreli klasör; HTTP agent + bağımsız gözlemci HTTPS URL’leri;
container immutable image + IPC referansı ayrı alanlardır. Python/container için
filesystem, memory ve dataset ortamları ile açık tool adları yönlendirilir.
Tool izni varsayılan boştur. HTTP fixture yazım izni açık kullanıcı seçimi ister.
Diğer mevcut ortamlar, include_files, endpoint izinleri, OpenAPI/MCP ve policy
alanları advanced JSON yolunda korunur. Advanced JSON açıkça seçilir ve guided
runtime ile birleştirilmez. Client doğrulaması convenience’tır; sunucu authority kalır.

Kaydetmek yalnız configuration_saved’dır. Source verified, runner contact,
preflight, behavioral execution ve release authorization çıkarılmaz. Gerçek runner
durumları mevcut ayrı panelde kalır; recent contact canlı process garantisi değildir.
Kayıt HTTP endpoint’ine bağlanmaz ve container çalıştırmaz. Hash manuel kalır.
Native framework discovery, zero-config ve otomatik fixture/oracle üretimi yoktur.

## Publication, hata ve görünüm yaşam döngüsü

Submit senkron in-flight bayrağıyla korunur; işlem sırasında form düzenlenemez.
Başarılı kayıtta aynı wizard tekrar göndermez; yeni kayıt açık bir eylemdir.
Açık sunucu reddi girdileri korur ve sabit güvenli açıklamayı ilgili alana bağlar.
Ham exception/API body veya runtime hata çıktısı gösterilmez.

Transport/JSON veya belirsiz sunucu hatasında otomatik retry yoktur. Aynı projede
yenilemek in-flight/unknown korumasını kaldırmaz. Kabul edilmiş fakat yanıtı kayıp
kayıt ikinci POST ile çoğaltılmaz. Bu bir server idempotency veya distributed
exactly-once garantisi değildir: farklı sekme/yeni oturumdan bilinçli tekrar farklı
kayıt oluşturabilir. Operatör önce mevcut bağlantı listesini kontrol etmelidir.

View epoch ile proje değişimi/logout sonrasındaki geç yanıtlar atılır. Formlar,
gizli enrollment görünümü ve private sonuçlar context değişiminde temizlenir.
Credential bellekte kalır; localStorage/sessionStorage kullanılmaz. Güvenli DOM
textContent ile oluşturulur. Browser sayfa belleği bir secret store değildir.

İlk bağlantı sırasında test/rapor/operasyon formları kapalı bir çalışma alanındadır;
mevcut işlevler açık summary ile erişilebilir. Wizard fieldset/legend/label,
aria-current, aria-invalid, aria-describedby, role alert/status ve aria-busy kullanır.
Mobil layout, görünür klavye odağı ve birincil/ikincil işlemler CSS ile iyileştirilir.

## Doğrulama komutları

Gerçek kullanıcı state’i kullanılmaz. Test fixture’ları owner-only geçici dizinlerdir.

```powershell
python -m pytest -q tests/test_s3_connection.py
python -m pytest -q scripts/test_s3_connection_ui.py scripts/test_s2_runner_status_ui.py
python scripts/check_sprint1_review_ui.py --result artifacts/s3-review.json
python scripts/check_phase7_ui.py --output artifacts/s3-journey.json
python -m pytest -q -m "unit or integration"
python -m pytest -q -m docker
python -m build --outdir artifacts/s3-dist
python scripts/check_wheel.py artifacts/s3-dist --docker --browser --result artifacts/s3-wheel.json
```

Chromium kurulu olmalı ve varsa PLAYWRIGHT_BROWSERS_PATH doğru cache’i göstermelidir.
Test script’i S3_SCREENSHOT_DIR verilirse sentetik desktop/mobil ekranları kaydeder;
credential giriş alanı bu noktada boştur, enrollment oluşturulmaz.

Yeni browser testleri Windows 3.11 ve Linux Docker CI job’larında açıkça çağrılır.
Standart integration testleri tüm Python/OS matrix’inde keşfedilir. Sdist yeni test
ve wheel probe’unu içerir; runtime-only wheel probe’u paketlenmiş statik dosyaları,
browser seçeneğinde üç gerçek wizard profilini de doğrular. Önceki probe’lar korunur.

İlk red test baseline’da `#agent-transport` bulunmadığı için başarısız oldu.
Sonuçların nihai sayıları kullanıcıya verilen yerel kabul raporunda belirtilir;
yerel sonuç yeni GitHub Actions veya gerçek dış ekip kanıtı değildir.

## Sonraki tasarımlar için bağlantılar

S3-02 kaynak hash’i/runner configuration otomasyonu ayrı pakettir. Discovery için
runner-owned, project/source/version-bound ve yetkisi sınırlı bir işlem tasarlanmalıdır.
Bu wizard mevcut RuntimeTemplate’i korur; keşif bulgusu veya verified capability uydurmaz.

Sprint 4/5’te internal discovery/generator/security/critic rolleri değerlendirilirken
sürümlü öneri, provenance, source fingerprint, ModelGateway bütçesi ve bağımsız critic
bulguları kullanılabilir. Bunlar mevcut implementasyon iddiası değildir. AI önerisi
human approval veya deterministik admission/gate’i geçersiz kılamaz. Müşterinin
sıralı Python multi-agent test profili internal analiz ajanlarından ayrıdır.

AG-075 BLOCKED / PENDING EXTERNAL VALIDATION kalır. Phase 10 kapsamı değişmez.
