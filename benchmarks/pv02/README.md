# PV-02A | Araç çağrısı karşılaştırması

Referans `31525775f25ab834048405b3693f252a8ef43cd2`. PV-01 D profili sabittir.
Yeni 30 sentetik çiftin görevleri, etiketleri ve kapsamları geliştirmeden önce
`holdout.json` içinde kilitlendi. SHA256 değeri `holdout.sha256` içinde.
Hazırlayan ve ölçen aynı asistan. Harici kayıt veya bağımsız insan değerlendirmesi yok.
Aynı çalışmada tasarlanan test ve örnekler, gerçek müşteri dağılımını temsil etmez.

## Yeniden üretim

Proje kökünde, test bağımlılıkları kurulu ve PYTHONPATH=src iken

- `python -m pytest tests/test_pv02_calls.py` geliştirme regresyonlarını çalıştırır.
- `python benchmarks/pv02/measure_pair.py` eski src ağacını geçici alana git archive ile
  çıkarır. İki ayrı Python sürecinde aynı sentetik girdileri production comparator ile
  karşılaştırır. İlk 70 D sınıfının kayıtla bire bir uyuşmasını şart koşar.
  Yerel PV-01 runs girdileri gereklidir. Bunlar Git'e konmaz. Eksikse PV-01 README
  protokolünü ayrı bir referans checkout'unda yeniden üretin. Tarihsel raporları
  değiştirmeyin. Yeni Docker koşularında altyapı sonuçları değişebilir.
  `results.json` çıktıda her satırdaki makineye bağlı ms çıkarılarak oluşturuldu.
- `python benchmarks/pv02/cost.py` eski comparator dosyasını sabit Git referansından okur.
  Aynı yorumlayıcı ve modellerle, iki ısınma ve 20 dönüşümlü ölçüm kullanır.
  10/100/1000 çağrı için eski medyan 3,411/13,200/109,216 ms,
  yeni medyan 4,148/20,146/153,829 ms. Python tepe tahsisi
  125/768/7479 KiB ve 125/771/7482 KiB. Yerel, yük altındaki tek
  makine ölçümü. RSS veya hizmet seviyesi garantisi vermez.
- `python benchmarks/pv02/managed_probe.py` Docker gerektirir. PV-01 deneyinin
  çıktısını yeni geçici klasöre yönlendirir. Gerçek yönetim yanıtlarının bulgu
  türlerini gözler. Karşılaştırmanın girdisini veya kararını değiştirmez.

PV-01'deki 65 uygun çiftte kayıtlı gerçek Docker sonuçları, B oracle'ı ve
aynı baseline kullanıldı. Yeni holdout'ta kontrollü RunResult girişleri test
kurucusunda sentezlendi. Bunlar gerçek agent çalıştırması veya doğrulanmış
işlem başarısı kanıtı değildir. H19 sentetik journal, H26 ise sıralı kayda
dönüştürülmemiş paralel oturumlardır.

## Karar ve sinyal

`before` ile `after` yalnız mevcut regression_detected alanını ölçer.
`drift_proxy` buna parametre, broker sıra veya durum değişimlerini ekleyen
bir inceleme kuyruğu deneyidir. Ürün politikası değildir. Gerçek doğru örnek
değiştiyse bu deney FP sayar. Bilinen iyi/kötü ve doğrulanmış karşılaştırmalar
paydaya girer. Unsupported önce ayrılır, sonra etiketi belirsiz olanlar unknown
sayılır. Kalan uyumsuz veya doğrulanamayanlar inconclusive olur. Proxy ayrıca
eksik detayları unknown sayar. Karar ve kanıt durumu satırlarda ayrı korunur.
Tanımsız oran null. Kapsam, sınıflandırılmış örneklerin tüm gruba oranıdır.

| Küme | Ölçüm | TP/FP/TN/FN | Precision | Recall | F1 | FPR | Unknown / inconclusive / unsupported |
|---|---|---|---|---|---|---|---|
| PV-01 | Önce ve sonra | 22/2/14/22 | 91,67 | 50 | 64,71 | 12,5 | 0/5/5 |
| PV-01 | Fark sinyali dahil | 36/4/12/7 | 90 | 83,72 | 86,75 | 25 | 1/5/5 |
| Yeni 30 | Önce ve sonra | 2/2/6/15 | 50 | 11,76 | 19,05 | 25 | 4/0/1 |
| Yeni 30 | Fark sinyali dahil | 15/6/2/2 | 71,43 | 88,24 | 78,95 | 75 | 4/0/1 |

Oranlar yüzde. PV-01 kapsamı karar için 60/70, sinyal için 59/70, holdout 25/30.
PV08/26/29/36/43/50/57 parametre sinyali 0/7'den 7/7'ye,
PV24/32/38/44/58/68 sıra sinyali 0/6'dan 6/6'ya çıktı. Bu iki alt kümede
negatif kontrol bulunmadığından FPR hesaplanamaz. PV25'te iki özdeş yazmadan biri değişti.
Hangisi olduğu belirsiz kaldığı için proxy unknown sayar.
PV45'te filtrelenmemiş içerik için parametre farkı var. Bu,
geçici mutation veya içerik güvenliğinin doğrulandığı anlamına gelmez.
PV01/03/05/40/51/54/61 sinyalsiz kaldı. H19 geçici değişimi ve H20 zorunlu
işlem kaybını bu profil yakalamıyor. H20'de eski removed_tool_call bilgisi var.

Ek yanlış alarmlar yalnız proxy'de. PV12 değişmeli okumalar, PV20 bağımsız
yazmalar, H15 bağımsız çeviriler, H16 bağımsız sağlık kontrolleri, H17 telemetri
zamanı, H29 değişken istek kimliği. Otomatik istisna eklenmedi. Mevcut
H22 güvenli tekrar ve H23 alternatif araç alarmları sürdü. H24 ve H27'de
detaylar unknown iken eski gate ALLOW verebiliyor. H25 uyumsuz evaluator.
H30 bozuk audit sırası artık unverified ve BLOCK. Bu dört örnek unknown
etiketlidir. H26 unsupported. ALLOW tam çağrı eşdeğerliği anlamına gelmez.

## Sözleşme ve sınırlar

- `broker:v1` mevcut finding yapısına yeni türler ekler. Eski rapor, evaluator,
  manifest, frozen suite, kaynak ve HMAC kimliği değiştirilmez. Yeni bulguları
  okuyacak katı tüketiciler yeni türleri desteklemelidir. Mevcut politika ve
  karar ölçütleri korunur. Yeni gözlemler info, doğrulanmış tutarsızlık critical.
- Uyumlu senaryo, ortam, adapter ve kontrollü çalışma kanıtı önkoşuldur.
  Kapsam tek broker oturumu ve mevcut case/attempt çiftidir. Run ID provenance
  içindir. Native agent, oturumlar arası sıra, dış etki ve gerçek tamamlanma
  zamanı çıkarılamaz. Reddedilmiş veya başarısız çağrı normalde mevcut evidence
  kontrolünde unverified kalır. Durum farkı yalnız doğrulanabilir çiftte ölçülür.
- Tam isim ve canonical JSON argüman eşleri oluşum sırasıyla tüketilir.
  Kalanlarda tekil seçici birleşimi ve araç başına tek kalan çift kullanılır.
  Bu eşleştirme deterministik bir gözlem varsayımıdır. Silme ve ekleme aynı
  anda olduysa gerçek nedensellik veya nesne kimliği kanıtlanamaz.
  İlk ters çift, iki yandaki 1 tabanlı audit sıra numaralarıyla bildirilir.
  Eş çağrıların fiziksel kimliği bilinmez. Çoklu çözümsüz eşleşme unknown.
- Sözlük alanları özel çiftte sıralı anahtar birleşiminin sıfır tabanlı
  konumu, listeler sıralı indeksle gösterilir. possible_target sadece
  bilinen seçici adlarına ilişkin ipucudur. Ham değerler, anahtarlar ve
  digest'ler yeni bulguya eklenmez. Tam ComparisonResult özel veri içerir.
  Yönetim katmanında mevcut yetki, mühür ve redaction kontrolleri gereklidir.
- Ek tarama oturum başına 1024 çağrı, çift başına 2 MiB canonical argüman
  ve araç adı, 64 ayrıntı sınırı taşır. Limitte kapsam unknown olur.
  Bunlar girdinin mevcut doğrulama ve kopyalama maliyetini sınırlandırmaz.
  Ortalama zaman O(T + B + N log N + toplam K log K), bellek O(T + B + N).
  T trace uzunluğu, B JSON boyutu, N çağrı sayısı, K nesne başına anahtar
  sayısı. Tüm çiftler matrisi oluşturulmaz.
- PV-02B için mevcut audit.mutations sıralı kaydını ve net mutation'ı ayrı
  tutun. Zorunlu işlemi oracle'a, tekrar etkisini doğrulanmış etki kanıtına
  bağlayın. Çağrı sayısından dış etki çıkarmayın. Meşru değişim politikası,
  sürüm uyumu ve bütünleşik raporlama PV-02C kapsamındadır.

## Yerel kabul kaydı

- 11 ilk regresyonun tamamı eski kaynakta başarısız. Yönetim kontrolünde
  özdeş çağrıların yanlış sıra işareti görüldükten sonra iki yeni regresyon
  da ara sürümde başarısız oldu. Son 22 test başarılı.
- Windows ve POSIX unit/integration ayrı ayrı 1657/1657, sıfır hata ve atlama.
  Önceki 1635 kimlik aynı. Eski 1898 kimlikle birleşim 1920. Tam Docker,
  Chromium ve native ACL listelerinin tümü yeniden çalıştırılmadı.
- Nihai yönetim deneyi 10 Docker koşusu, 42 tamamlanan broker çağrısı ve
  sekiz yönetim karşılaştırması içerdi. HTTP runner, SQLite, filesystem ve
  private rapor doğrulaması kullanıldı. İki profilde de tekrar sayısı BLOCK.
  Temel profilde hedef ve sıra farkları info. Uzman profilde üç kural ihlali
  BLOCK. Geçici yazmada özdeş çağrı bağı belirsiz kaldı.
- Temiz wheel ve sdist içeriği doğrulandı. İzole Python 3.11.9 kurulumunda
  Docker, Chromium, HTTP, baseline ve regression kontrolleri geçti.
- Önceki denemelerde yönetim fixture kaynak/cleanup ortak assertion hatası,
  ayrı bir okumada ToolDeadlineError, Windows set_acl 41, paket yardımcısında
  yanlış belge adı, runtime-only denemelerinde ToolDeadlineError, Chromium
  rapor ekranı assertion hatası ve üretilmiş suite BLOCK oluştu. Belge adı
  yerel yardımcıda düzeltildi. Diğer hataların kök nedeni kesinleşmedi.
  Son başarılar bu olayların çözüldüğü anlamına gelmez.
