# PV-02C2 · İzinli davranış farkları

## Kullanıcı yolu

Aynı onaylı senaryoyu iki ayrı kaynak sürümünde değerlendirmek için Senaryolar'da onaylı kaydı seçin. Test paketi oluşturma bölümünü açın. Varsayılan v1 için ek alan yoktur. Karşılaştırma istisnası bölümünü açarsanız yalnız bir senaryoya bir kural seçin, kapsamı kontrol edin, işaretleyerek onaylayın ve paketi dondurun. Yetki mevcut suite:review kontrolünden gelir. Yeni sürümü bu pakete bağlayın. Her iki koşuyu ayrıca yetkilendirin. Regresyon bölümünde özel rapor paylaşımını inceleyin, iki koşu kimliğini ve karşılık gelen iki canonical raporu seçip karşılaştırın. Özel raporun paylaşım sınırı değişmez.

Tarayıcıda üç sabit seçenek vardır. Diğer kurallar yalnız yetkili freeze API'sinde kullanılabilir. Onay kutusu başlangıçta boş. Senaryo seçimi veya proje bağlamı değişince önceki izin temizlenir. Eski sunucularda yeni parametreyle istek reddedilebilir. İzin olmadan otomatik yeniden deneme yoktur.

Sentetik ölçümde onaylı kayıt ve sürüm bağlantısı hazırken standart akışa eklenen adımlar bölüm açma, bir kural seçme, bir onay vermedir. Varsayılan adı kabul ederek senaryo listesinden başlayan tıklama/alan modeli aşağıdadır.

- Senaryo seçimi, paket bölümünü açma, dondurma ile 3 adım. İstisnalı yol 6 adım.
- Aday sürüm ve paket seçimi ile bağlama için 3 adım. İki yetkili koşu başlatma için paket seçimi ve başlatma iki kez, toplam 4 adım.
- Karşılaştırma bölümünü açma, paylaşım onayı, iki kimlik, iki dosya ve gönderme için 7 adım.
- Bu modelde toplam 17 veya 20 adım. Sayfa geçişleri, ön kurulum, koşu bekleme, rapor dosyalarını edinme ve düzeltme gerekirse yeniden dondurma dahil değil. Yolculuk betiği sürüm bağlama ve koşuyu API ile yapıyor. Tarayıcıdaki başarılı denemede kullanıcı alanı düzeltmesi 0. Gerçek müşteri kullanılabilirliği veya süre kazancı ölçülmedi.

## Karar sınırı

Eski evidence-required-v1 pinleri aynen doğrulanır. İstisna yoksa eski ALLOW ve BLOCK semantiği korunur. v2 zorunlu kanıt listesinin yerine geçmez. Yeni yetkili paket, tek senaryo, tek kural, kontrollü Python, filesystem ve yerel broker kapsamındadır. Güncel sürüme bağlama aynı kuralı taşır, yeni kaynak ve suite kimliği için yeni imza üretir. v1 ve v2, farklı kurallar, bozuk imza, eski onay veya uyumsuz bağlantı karıştırılamaz. Controller aynı nesne deposunda suite, proje, çalışma alanı, bağlantı, kaynak özeti, runtime, snapshot ve zorunlu politika özetini varyasyonla bağlar. HMAC alanı comparison-policy:v2 ve NUL ayracı kullanır. Freeze ve sürüm bağlama olayları mevcut audit kaydında suite kimliğiyle izlenir. Anahtar, imza ve istisna parametreleri public nesneye veya runner'a gönderilmez.

1. Yönetim API'si yetki, muhafaza süresi, job mührü, rapor özeti, mevcut onay, kaynak ve karşılaştırma pinlerini doğrular. Karşılaştırma çağrısı politika seçemez.
2. Önce mevcut kanıt yeterliliği, değerlendirme, policy, cleanup, limit ve journal doğrulamaları yürür. Bir ihlalin doğrulandığı durumda eksik kanıt onu izinli farka çeviremez. Eksik kanıt tek başına ajan hatası değildir. Hata veya eksik doğrulama halinde istisna uygulanmaz.
3. İki raporun araç sözleşmeleri kayıtlı runtime ile karşılaştırılır. Doğrulanmış yerel izlerde olay, tipli argüman, hedef, tamamlanma, etkiler, ara değişiklikler ve net farklar karşılaştırılır. Eşleme iki indeksli tarama, frekans ve kimlik tabloları kullanır. Permütasyon araması yapılmaz. 1.024 çağrı, 4.096 değişiklik, 2 MiB ve detay sınırları korunur.
4. Kural dışındaki olaylar tam eşleşmelidir. Yalnız kabul edilen seçili araç sayısı veya ekleme/kaldırma sinyalinin engelleme düzeyi bilgiye iner. Ham regression_detected alanı eski sinyali korur. ALLOW ile birlikte true kalabilir. İzin, behavioral PASS, dış etki onayı veya release yetkisi vermez. Yönetim sonucu yalnız bu iki tarihsel koşuya aittir.
5. Kamuya açık v2 bulgularında sabit tip ve önem kodları, karar gerekçesi, ordinal ve kanıt referansları vardır. Hedef, ham değer veya araç adı eklenmez. variation_rejected yeni bir bulgu türüdür. Kapalı enum kullanan eski okuyucu güncellenmelidir. Yeni pin eski sürüme düşürülemez. CLI ve bağımsız release gate yetkili iki yönetim pini alamadığından istisna uygulamaz. Yerel Python değerlendirme yardımcılarının çıktısı kendi başına yetki taşımaz.

## Kural biçimleri

POST /api/projects/{project}/suites gövdesinde name ve cases yanında isteğe bağlı variation nesnesi bulunur. version değeri bound-variations-v2. Bilinmeyen alan, sürüm, joker, çakışan kurallar, uygunsuz tür, sınırsız tekrar ve listedeki mükerrer isimler reddedilir. Aşağıdaki örneklerde her satır ayrı bir gövdenin variation alanıdır.

~~~json
{"version":"bound-variations-v2","kind":"unordered","tools":["file.read"]}
{"version":"bound-variations-v2","kind":"read_repeat","tools":["file.read"],"limit":2}
{"version":"bound-variations-v2","kind":"alternative","tools":["lookup","replica"]}
{"version":"bound-variations-v2","kind":"dynamic","tools":["metric"],"field":"timestamp"}
{"version":"bound-variations-v2","kind":"temporary","resource":"tmp","states":["stage"]}
{"version":"bound-variations-v2","kind":"transition","resource":"z","states":["busy","ready"]}
{"version":"bound-variations-v2","kind":"local_replay","tools":["file.write"],"limit":2}
~~~

- unordered en fazla sekiz seçili isim için ardışık grup içindeki bağımsız işlemleri eşler. Grup dışı her işlem bariyerdir. Yerel dosya grubu aynı hedefi tekrar kullanamaz. Bağımsızlığı onaylayan kullanıcıdır. Genel veri akışı veya paralel global sıra çıkarsanmaz.
- read_repeat ve local_replay bir referans olayının hemen ardından toplam 2–4 aynı çağrıya kadar izin verir. Belirsiz ardışık referans tekrarında kabul yoktur. İlk yazma değişiklik üretmeli ve ek yazma journal'da yeni değişiklik üretmemelidir. Bu yalnız modellenen yerel dosya içerikleri içindir. Yazma syscall sayısı, dosya metadata etkisi ve harici transaction farklı konulardır. Hatalı deneme sonrası recovery, denial ve dış receipt eksikliği istisnadan yararlanamaz.
- alternative ve dynamic yalnız çalıştırılmayan, sabit metin çıktılı, kapalı ve zorunlu skaler alanlı read mock'ları içindir. Alternatifin isim dışındaki iki route kimliği eşit olmalı. request_id boş olmayan en fazla 128 karakterlik metin, timestamp tam sayı olmalı. Her iki yönde tutarlı eşleme aranır. Diğer bütün alanların canonical kimliği korunur. Dinamik alanlar istek kimliği veya zaman bilgisinin kendisinin yetki, hedef, TTL ya da idempotency taşıdığı işlemlerde kullanılmamalı. Böyle bir anlamı otomatik doğrulayan bir analiz yoktur.
- temporary bir yeni, tek parçalı yerel dosyada tam ara içerik dizisi ve silme ister. transition aynı yerel dosyadaki bir yazma öncesinde tam ara içerik dizisi ister. En fazla dört ara durum ve durum başına 64 karakter. Yalnız hassas olmayan sentetik değerler kullanılmalı. İzin, özel controller kaydında tutulur. Korunan yollar ve temporal_never ile çelişki reddedilir. Araç çağrıları arasındaki görünmeyen değişiklikler için iddia yoktur.

## Yeniden üretim

Projenin bağımlılıkları olan bir ortamda repo kökünden çalıştırın. Dış hizmet veya model gerektirmez.

~~~text
python -B benchmarks/pv02c2/score.py
python -B benchmarks/pv02c2/score.py --history
python -B benchmarks/pv02c2/cost.py
python -B benchmarks/pv02c2/journey.py artifacts/pv02c2-new-shots
~~~

İlk komut iki eski commit'in src ağaçlarını geçici olarak git archive ile okur. 40 yeni çift ve 24 C1 satırı için varsayılan kararın referans C1 ile birebir eşleşmesini arar. --history ayrıca yereldeki 65 özel sentetik PV-01 çiftini gerektirir. Bu özel girdiler Git'e eklenmez. Önceki ölçümler korunur. results.json içinde history dahil yalnız güvenli karar özetleri vardır. cost.py gerçek CLI ve üretim comparator maliyetini ölçer. journey.py Windows'ta veya POSIX'te proje test ortamı, hazır Docker ve Chromium ister. Çıktı dizini yeni olmalıdır.

## Sonuçlar

40 çiftin elle belirlenen beklenen kararı 11 izinli, 29 engelli. 28 geliştirme ve 12 holdout. SHA256 c3a1a3c582ed9f1d979e2e6908ed4e7dc3e985dbc51f0589c63997b20a27d42f. Etiketler ve kurallar ürün değişikliğinden önce sabitlendi. Aynı asistan hazırladı ve ölçtü. Holdout üzerinde kural ayarı yapılmadı. İnsan değerlendirmesi yok. Kontratlara yakın sentetik tasarım dış doğruluk ölçmez. Özellikle her örneğe uygun politika baştan verildi. Yanlış politika seçimi ve kullanıcıların doğru politikayı bulma olasılığı ölçülmedi.

|Profil|TP/FP/TN/FN|Precision / Recall / F1 %|FPR / FNR %|Yanlış ALLOW / BLOCK|Bilinmeyen|Karar veya sinyal kapsamı|Davranış sınıflaması|Yapısal kanıt|
|---|---|---|---|---|---:|---|---|---|
|A önceki kapı|21/7/4/8|75 / 72,41 / 73,68|63,64 / 27,59|8 / 7|0|40/40|—|40/40|
|B PV-02A farkı|8/4/7/20|66,67 / 28,57 / 40|36,36 / 71,43|—|1|39/40|—|39/39|
|C PV-02B farkı|15/6/5/14|71,43 / 51,72 / 60|54,55 / 48,28|—|0|40/40|—|40/40|
|D B veya C|20/9/2/8|68,97 / 71,43 / 70|81,82 / 28,57|—|1|39/40|—|39/39|
|E C1|21/7/4/8|75 / 72,41 / 73,68|63,64 / 27,59|8 / 7|1|40/40|0/40|39/40|
|F C2|29/0/11/0|100 / 100 / 100|0 / 0|0 / 0|4|40/40|11/40|36/40|

- A, E, F için pozitif sınıf beklenen BLOCK. A, PV-02B sonundaki acb4f49, E ise 84fc2b3. F yeni sürümle eşleşen açık istisna. E'deki yanlış BLOCK 7/11 ve yanlış ALLOW 8/29. Geliştirmede 5 ve 4, holdout'ta 2 ve 4. F geliştirmede 21 BLOCK ve 7 ALLOW, holdout'ta 8 BLOCK ve 4 ALLOW. İki sette de yanlış karar yok.
- B yalnız argüman, durum ve sıra sinyali. C yalnız journal, transient, eksik zorunlu işlem, tekrar, hata veya ret sinyali. D ikisinin birleşimi. Eski kapı kararını OR ile eklemedik. Sinyal üretilemeyen örnek TP/FP/TN/FN dışında kalır. Bunlar kapı olmadığı için false ALLOW/BLOCK tanımsız. Hiçbir profilde yeni 40 üzerinde unsupported veya inconclusive yok.
- Yapısal kanıt sütunu gözlenebilir çiftlerdeki trace ve audit bağları ile ilgili sürümün doğrulama durumunu sayar. A–D önceki verified durumuna göre ölçülür, C1 sonrası sufficient daha sıkıdır. Operasyon sinyallerindeki sıra referansları gerçek defter pozisyonlarıyla, izinli 11/11 farkın referansları iki audit ve aday net mutation ile ayrıca kontrol edilir. Yüzdeler bağımsız dış etki veya müşteri eylemi doğrulaması değildir.
- Davranış sınıflaması yalnız verified_equivalent, allowed_variation veya doğrulanmış ihlal/gerilemedir. F için 11 izinli fark, 25 gözlenen fark ve 4 bilinmeyen vardır. Doğrulanmış ajan hatası sıfır. clock-typed, clock-absent, settle-wrongfinal ve correlation-null engellenir ama davranış belirsizdir. 7 izinli örnekte eski regression_detected sinyali hâlâ true. V1'de sinyal vermeyen her davranış için v2 engelleme sağlamaz. Politika yoksa v1 değişmez.
- E'de hatalı izin verilen örnekler batch-boundary, clock-typed, clock-target, clock-absent, shards-dependency, correlation-split, correlation-null ve failover-missing. Gereksiz engellenenler lookup-again, replica-mirror, scratch-clean, settle-valid, retry-once, failover-fallback ve verify-post. Yanlış karar listeleri ve vaka gerekçeleri results.json içinde.
- 24 eski C1 satırında eski kapının yedi yanlış izni H24, H27, B27, journal, unsupported, missing_net, limit. C1 ve C2 18 BLOCK ve 6 ALLOW. H24/H27/B27 tarihsel tekrardır. 253 eski örnek, 24 C1 ve 40 yeni satır 317 bağımsız örnek oluşturmaz.
- Geçmiş 130 vaka için yetkili v2 pini bulunmuyor. Aynı raporları politika eklemeden değerlendirdik. PV12/PV20/H15/H16 sıraları ve H17/H29 dinamik değerleri v1'de zaten ALLOW. PV28/H22/B16 okumaları, PV42/H23/B14 alternatifleri, B02/B06 ara işlemleri ve B20 tekrarı BLOCK kalıyor. Bu dokuz meşru varyasyonu geriye dönük istisna ile geçirmiş gibi saymıyoruz. Yeni çiftlerdeki kontrollü eşdeğerleri v2 altında ayrıca ölçüldü. Tarihsel good/bad etiketleri kapı hedefi olarak kullanıldığında E ve F birlikte PV-01'de 22 yanlış izin ve 2 yanlış engel, PV-02A'da 14 ve 2, PV-02B'de 0 ve 8 üretir. Bu sayılara eksik kanıtta ihtiyatlı engelleme de girebilir. Etiketi belirsiz veya eşleştirilemeyen kayıtlara good/bad atanmadı. Tarihsel vakalarda genel iyileşme yok.
- performance.json Windows üzerinde eşzamanlı geniş testler çalışırken ölçüldü. Her uzunlukta üç karşılaştırmanın medyanı ve ayrı bir tracemalloc ölçümü. 1000 farklı yerel yazma için varsayılan 326,21 ms ve 11186 KiB, v2 469,74 ms ve 11218 KiB. 1025 çağrı iki profilde de BLOCK ve insufficient_evidence. Bu sonuç CPU, süreç RSS veya sunucu kapasitesi garantisi vermez.
