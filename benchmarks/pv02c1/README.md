# PV-02C1 · Karşılaştırma kanıtı ve karar bütünlüğü

Bu paket yalnız kanıt yeterliliğini ve karşılaştırma bağlarını ele alır. Önceki
benchmark etiketleri, ölçümleri ve kararları korunur. C2 davranış istisnaları
henüz uygulanmadı. Buradaki ALLOW yalnız incelenen karşılaştırma içindir.
Yayımlama yetkisi yönetim raporundan veya bu ölçümden alınamaz.

## Tekrarlama

Referans Git nesnesi acb4f49bfc89ab56c18e12736fa4eee8ec269962 ve test
bağımlılıkları gerekir. Proje kökünden, src Python arama yolundayken çalıştırın.

```sh
python -B benchmarks/pv02c1/score.py
python -B benchmarks/pv02c1/check_binding.py
python -B -m pytest tests/test_pv02_policy.py tests/test_pv02_sufficiency.py
```

score.py referans src ağacını geçici dizine açar. Aynı sentetik çiftleri ayrı
Python süreçlerinde iki üretim karşılaştırıcısına verir. measure.py içindeki
sabit SHA256 ve frozen.sha256 ölçüm öncesinde belirlenen cases.json dosyasını
bağlar. 12 geliştirme ve 12 holdout satırı vardır. Etiketler yalnız puanlamada
kullanılır. Hash, bağımsız insan değerlendirmesi veya zaman damgası sağlamaz.
Aynı asistan etiketleri hazırladı ve değerlendirdi. Bu doğrulama kümesi rastgele
müşteri örneği değildir. Geçmiş üç hata tekrar oynatıldığı için 253 eski ve 24
yeni satır 277 bağımsız örnek olarak sayılamaz.

pair() içindeki kontrollü veri ve mevcut PV-02A/B üreticileri ScenarioRunner
sonuçlarından, sentetik broker kayıtlarından ve kontrollü eksiltmelerden
yararlanır. Bu 24 karşılaştırma birer Docker veya müşteri koşusu değildir.
check_binding.py ayrıca iki gerçek yerel HTTP işi yapar. Farklı sürüm beyanları,
yönlü karşılaştırma bağı, iptal edilmiş yetki, emekliye ayrılmış revizyon ve
audit INSERT sırasında SQLite geri alma denetlenir. İş sayısı iki kalmalıdır.
Bu kontroller ölçüm kümesine dahil edilmez.

## İlk durum ve yeniden üretim

| Vaka | Mevcut kanıt | Doğrulanamayan kontrol |
| --- | --- | --- |
| H24 | tag çağrısının trace kaydı, geçerli manifest ve başarılı durum kontrolü | Aday audit dizisi taşınmamış. Broker parametreleri ve sıra doğrulanamıyor. |
| H27 | İki tarafta iki sense çağrısı, tam audit ve trace | İki eşdeğer eski çağrı ile iki farklı yeni argüman arasında benzersiz eşleme yok. Hedef/oluşum bağı belirsiz. |
| B27 | inspect trace kaydı, tamamlanmış kontrol | Aday audit kaydı eksik. Yerel işlem geçmişi yeniden kurulamıyor. |

Referansta regression/calls.py compare_calls bu boşlukları bilgi amaçlı
tool_comparison_unknown olarak bildiriyordu. regression/operations.py
review_operations kendi incelemesini tamamlayamayabiliyordu. regression/comparator.py
içindeki _tool_counts trace sayar. Sayılar ve assertion sonuçları değişmeyince
regression/models.py ComparisonResult.passed için verified, engelleyici bulgu
olmaması ve core/outcome.py effective_pass yeterliydi. Üçü de ALLOW aldı.
Bu görevlerin özgün durum assertion'ı tek başına broker geçmişi gerektirmiyordu.
v1, kontrollü çiftte çağrı karşılaştırması için bu kanıtı zorunlu kılar.
Gerçekleştiği kanıtlanmamış bir ihlal eklemez.

## Kurallar ve güven sınırı

- Yeni RegressionComparator karşılaştırmaları evidence-required-v1 kullanır.
  Tarihsel kayıtta evidence yoksa v1 doğrulaması yoktur. Ham raporlar yeniden
  değerlendirilir. Eski sunum kayıtları yeniden yazılmaz. Eksik alanları boş
  listeye çeviren bir geçmiş üreticinin kaybettiği bilgiyi geri getiremeyiz.
- regression/sufficiency.py derive onaylı senaryodan koşulları türetir.
  Temelde değerlendirme ve tamamlanma gerekir. Onaylı girişler ayrıca kabul
  kanıtına bağlıdır. Durum, korunacak alan, invariant ve ilgili evaluator için
  başlangıç ve bitiş gerekir. Yerel son durum, başlangıç ve doğrulanan net
  değişimden de temsil edilebilir. Evaluator varsa kayıtlı değerlendirme
  kapsamının tamamı mevcut motor tarafından ayrıca doğrulanır.
- Kontrollü profilde broker audit, kanonik argüman, sıra, çağrı eşlemesi, yetki,
  tamamlanma ve cleanup gerekir. Olaydaki bilinen değişiklikler, temporal_never
  ve onaylı kontrollü durum kontrolleri ayrıca journal gerektirir. Kaydı
  bulunmayan bir olay ile doğrulanmış boş dizi farklıdır. Yerel gözlem profilinde
  araç sayısı trace ile ölçülür. HTTP gözlemi broker yetkisi sağlamaz.
  Model gerektiren kontrolde model kanıtı zorunluluğu devam eder.
- Kaynak kimliği yalnız mevcut seçici ve olay eşlemesi kapsamındadır. Dış
  sistemde commit, rollback veya kesin hedef eşitliği ispatlanmaz.
  transaction_receipt kategorisi ayrılmıştır. Mevcut evaluator'lar harici
  commit gereksinimini ifade etmez. Makbuz üretilmez veya varsayılmaz.
- management/comparison_policy.py freeze esnasında sunucuda üretilen kimliği
  comparison-policy:v1 alanında mevcut anahtarla imzalar. Çalışma alanı,
  proje, suite kimliği, onay ve revizyon pinleri, bağlantı, kaynak, sözleşme,
  kapsam, evaluator ve kontrol özetleri kapsanır. Aynı SQLite nesnesinde
  saklanır. İmza runner'a iletilmez. Ayrı politika yazma API'si yoktur.
  Yeni sürüm bağlamada önce eski bağ doğrulanır, yeni suite bağı oluşturulur.
  İmzasız eski suite okunabilir. Yeni karşılaştırma ve yeniden bağlama için
  yetkili kullanıcı geçerli onayları kontrol edip yeniden dondurmalıdır.
- management/results.py iki mevcut job mührünü, özel rapor özetini, saklama
  süresini, güncel onayları ve politika kimliğini yeniden doğrular. Baseline
  ve candidate sırası ve iki farklı kaynak ayrı ayrı bağlanır. Sunum özeti
  imzalı yeni baseline veya release yetkisi değildir. Erişim, güncellik veya
  retention reddinde işlem hata ile sonlanır, yeni başarılı rapor yazılmaz.
  Yerel bağımsız rapor karşılaştırmasında tenant ve controller imzası yoktur.
- Öncelik bütünlük çatışması, uyumsuzluk, stale, unsupported, eksik kanıt,
  doğrulanamayan değerlendirme, yeterli kanıt sırasındadır. Manifest tümüyle
  eksikse doğrulanamaz. İhlal ayrı bir boyuttur. Eksik son durum bağımsız
  başarısız çağrı kontrolünü silemez. Aynı kanıtın bağını geçersiz kılan bir
  çatışma olduğunda davranış unknown kalır. Kapı yalnız yeterli kanıt ve
  mevcut zorunlu kontrollerle açılır. allowed_variation ayrılmıştır.
  Açıkça bildirilmemiş bir işlem gereksinimi kendiliğinden eklenmez.

## Yerel ölçüm

results.json her çiftin kanıt, davranış, regression_detected ve gate sonucunu
ayrı verir. BLOCK pozitif sayıldığında önce TP/FP/TN/FN 11/0/6/7, sonra
18/0/6/0. İki meşru isteğe bağlı eksiltme dahil altı kontrol ALLOW aldı.
H24, H27, B27, journal, missing_net, limit ve unsupported yanlış ALLOW iken
BLOCK oldu. Gate kapsamı her iki sürümde 24/24. Bu değer kanıt kapsamı değildir.

Davranış kararı 9/24. Altı eşdeğer, iki doğrulanmış gerileme, bir yetki
ihlali ve 15 belirsiz sonuç var. Davranış için yalnız üç ihlal ile altı
eşdeğer kontrol etiketlidir. Ham regression_detected iki sürümde de bu dokuz
satırda TP/FP/TN/FN 3/0/6/0. Ayrıca conflict satırında da true kalır.
Çelişkili kanıt davranış hatası olarak puanlanmadı. Yeterlilik dağılımı
6 yeterli, 10 eksik, 3 çatışmalı, 2 uyumsuz, 1 stale, 1 desteklenmeyen ve
1 doğrulanamayan. Bu toplamlar davranış sayıları ile toplanmamalıdır.

Zaman her çift için beş karşılaştırmanın medyanı, toplu süre bu medyanların
medyanıdır. Ayrı bir karşılaştırmada tracemalloc kullanılır. En yüksek değer
Python tahsisleri içindir, toplam süreç belleği değildir. Hazırlık, HTTP ve
Docker süresi dahil değildir. Tek makinedeki eşzamanlı yük nedeniyle hız
farkı kapasite garantisi olarak yorumlanamaz.

## Yerel kabul kaydı ve sınırlar

- İlk hedefli grupta altı beklenmeyen ALLOW ve altı eksik sonuç alanı
  görüldü. Ayrı referans kopyasında son 26 yeterlilik testi tekrar oynatıldı.
  Altı ALLOW/BLOCK çelişkisi ve bir rapor gidiş-dönüş testi doğrudan davranış
  farkı gösterdi. 18 alan ve bir modül eksikliği yeni sözleşmeye aittir.
  Bu 26 başarısızlık 26 ayrı ürün kusuru değildir. Bu kontrolün ilk yeniden
  oynatma denemesinde pytest çalışma ağacındaki pythonpath ayarını okudu.
  26 yeşil sonuç referans kanıtı olarak reddedildi. İkinci denemede src,
  pytest yapılandırması ve testler aynı geçici dizine alındı.
- Ara geliştirmede gözlem profiline broker audit zorunluluğu uygulamak
  beş karşılaştırma regresyonuna neden oldu. Yerel araç sayımının gerçek
  kaynağı traces olduğundan profil kontrolü düzeltildi. Son hedefli koşu
  146/146 geçti. Beklentiler, zaman sınırları ve retry ayarları değişmedi.
- Windows ve POSIX 1730'ar testte aynı kimliklerle geçti. Chromium 138,
  Docker 112 ve native Windows ACL 13. Beş normal JUnit kaydında hata ve
  atlama yok. Önceki CI kabulündeki 1958 kimliğe 26 yeterlilik ve 9
  yönetim testi eklendi. 1993 benzersiz kimlik çalıştı. Referans sürüm
  teşhis kayıtları bu sayılara dahil edilmedi.
- Gerçek Docker ürün yolculuğu ve iki sürümün özel rapor karşılaştırması
  çalıştı. Current ve legacy review, sentetik restore, frozen suite ve
  izin kontrolleri geçti. 390 ve 1280 pikselde altışar ek sentetik DOM
  kontrolü yapıldı. Temiz sdist ve wheel içindeki 179 üretim dosyası
  sabitlenmiş kaynakla eşleşti. Checkout dışı runtime-only kontrolü geçti.
- Bu kayıt yerel ve sentetiktir. CI veya müşteri doğrulaması anlamına
  gelmez. Önceki 253 örneğin etiket ve kimlik bütünlüğü kontrol edildi.
  Eski bağımsız benchmark koşularının tümü yeniden ölçülmedi.
