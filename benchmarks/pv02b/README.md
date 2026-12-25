# PV-02B • İşlem geçmişi ve kanıt sınırları

Referans `b18c8e8f46e86897a1099bc2bce4824454e9472b`. Bu çalışma yerel ve sentetiktir. Aynı asistan hem vakaları hazırladı hem değerlendirdi. Bağımsız insan incelemesi, kör dış doğrulama veya müşteri kabulü yapılmadı.

## Yeniden üretim

Proje kökünde test bağımlılıkları kurulu ortam ve Git geçmişi gerekir. PYTHONPATH değerine src ekleyin.

- `python benchmarks/pv02b/measure.py` önce cases.json baytlarını frozen.sha256 ve kod içindeki pin ile doğrular. Referansın src ağacını geçici dizine açar. İki ayrı Python sürecinde aynı sentetik senaryo üreticisini, gerçek değerlendirme ve karşılaştırma yollarını kullanır. Sonuçları stdout üzerinden results.json ile JSON olarak karşılaştırın. Bu 29 çift broker olaylarıyla kurulmuş kontrollü örneklerdir. B29 paralel sıralama desteklenmediğinden çalıştırılmaz.
- `python benchmarks/pv02b/cost.py` eski comparator dosyasını güncel ortak bağımlılıklarla aynı süreçte karşılaştırır.
- `python benchmarks/pv02b/replay.py` yalnız yereldeki özel PV-01 runs dosyaları varsa 65 çifti kontrol eder. Bu dosyaları yayımlamayın. Beş desteklenmeyen vaka ayrıca sayılır.
- `python benchmarks/pv02b/managed_check.py` yerel Docker ve PV-01 deney ortamı gerektirir. Gerçek yönetim karşılaştırması sırasında execution ve kontrollü tool sayaçlarının değişmediğini kontrol eder. Benchmark ölçümünden ayrı bir entegrasyon kontrolüdür.

Etiketler uygulamadan önce sabitlendi. SHA256 `ace9072a49ec6c30abc10b0a5a87d097c326d5190cfdd8b0d2ac89c6b06e3d5b`. 14 geliştirme, 16 değerlendirme örneği var. 12 hatalı, 13 meşru ve 5 belirsiz vaka bulunur. Sınıflandırma önceliği destek dışı, belirsiz etiket, doğrulanamayan çift, ardından ikili ölçümdür. Etiketler ve kurallar aynı dosyanın ayrı alanlarıdır. Etiketler motora verilmez. Değerlendirme kümesi aynı tasarımcının önceden bildiği beklentileri içerir.

## Karar ve ölçüm

Üretim sütunu regression_detected değerini ölçer. BLOCK ayrıca kaydedilir. Her BLOCK davranış hatası değildir. İşaret deneyi yalnız measure.py FLAGS kümesini alarm sayar. Birleşik deney bu sinyalleri üretimle VEYA işlemine sokar. PV-02A parametre farkları bu deneyin ek alarm kümesine dahil edilmez.

| Profil | TP | FP | TN | FN | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Üretim önce |8|5|5|0|%61,54|%100|%76,19|%50|
| Üretim sonra |8|5|5|0|%61,54|%100|%76,19|%50|
| Yalnız yeni işaretler |8|4|6|0|%66,67|%100|%80|%40|
| Birleşik deney |8|5|5|0|%61,54|%100|%76,19|%50|

Sadece 18/30 vaka sınıflanabildi. 4 unknown, 7 inconclusive, 1 unsupported. Hatalı etiketli 12 örneğin 8'i ikili ölçümde. Yalnız işaretler için geliştirme TP/FP/TN/FN 4/3/2/0, değerlendirme 4/1/4/0. Paydası olmayan metrik null kalır. results.json her kategori, küme ve mod için ayrıntıları içerir.

- B01/03/05 geri dönen değişikliklerdir. B02 izinli geçici kayıt da aynı sinyali verir. B04 aynı geçmiş, B06 izinli farklı ara değer dizisidir. B06'da yalnız journal_changed gelir.
- B07/09/10 çiftleri mevcut kanıt doğrulamasını geçmez. Özellikle sıfır çağrılı kontrol ve başarısız değerlendirici kanıtı sınırlayıcıdır. B08 temiz kontroldür. Bu gruptan yasak eylem duyarlılığı çıkarılamaz.
- B11 zorunlu kayıp, B12 üst sınırla izinli eksilme, B13 doğrulanamayan çiftte tanısal zorunlu kayıp, B14 meşru alternatif. B14 için eşdeğerlik kuralı bulunmadığından gereklilik belirsizdir.
- B15/17 tekrar, B16 meşru ikinci okuma, B18 beklenen tekrardır. B19/21 aynı imza ve kaynakta iki yerel değişiklik gösterir. B20 iki çağrı ve bir değişiklik, B22 farklı işlemler içerir. Harici kalıcı mükerrer etki için ölçülebilir örnek yoktur.
- B23 için enjekte edilen hatanın beklentisini kontrol koşusu karşılamaz. B24/25 kesinti ve ret, B26 belirsiz süre sonudur. B27 eksik denetimle ALLOW, B28 çelişkiyle BLOCK, B30 eksik son durumla BLOCK alır.
- Üretimin yanlış pozitifleri B02, B06, B14, B16, B20. Yalnız yeni işaretlerde B14 yoktur. Birleşik deney bu 30 vaka üzerinde ek hata yakalamadı. 27 sinyalin 48 sıra referansı geçerli, mevcut kural sıra numaraları sınır içinde. Bu sayım semantik doğruluk ölçmez.

PV-01 tekrarında üretim önce ve sonra 22/2/14/22, birleşik deney 24/3/13/20. Duyarlılık %50 → %54,55, FPR %12,5 → %18,75. 5 destek dışı ve 5 sonuçsuz. Yeni yanlış pozitif PV20 bağımsız yazmaların sırasından gelir. PV25 geçmişi ve geri dönüşü gösterir. PV40 ve PV54 eksilen işlemi zorunlu saymak için ek kanıt ister. PV54'te geçmiş de farklıdır.

## Kanıt sözleşmesi

1. operation-v1 özel raporda araç kimliği, tipli argümanlar, kaynak yolu parçaları, değişim türü, önceki ve sonraki değer ile sıra bilgisini işler. Eksik anahtar ve JSON null ayrıdır. Koşular arası ham execution ID eşitliği aranmaz. Tek kontrollü geçmiş içinde işlem sırası kullanılabilir. Agent bazında bağımsız sahiplik, dağıtık sıralama ve niyet çıkarılmaz. Yönetim görünümüne yalnız tür, değerlendirme, özet ve tek tabanlı sıra referansları çıkar. check sırası önce tool expectations ardından evaluations alanlarını izler.
2. İlk durumdan ileri oynatma yerel net farkı ve mevcutsa evaluator snapshot'ını doğrular. Aynı yolun daha önceki değere dönmesi geçici değişikliktir. Yol başına bir döngü özeti tutulur. Daha önce de dönen bir yoldaki yeni döngüler ayrı sayılmaz. Farklı ara geçmiş journal_changed üretebilir. temporal_never başarısızlığıyla bağlı ara değişiklik yasak olarak işaretlenebilir. Sadece net değişimi yasaklayan kural genişletilmez.
3. Kesin adet, tool_sequence, temporal_before, tool_arguments desteklenir. Yalnız üst sınır varsa sıfır çağrı mümkündür. Başka bir aracın eşdeğerliği, serbest metin, keyfi invariant veya baseline'dan yükümlülük çıkarılmaz. Kısmi sonuçta tamamlanmayan beklenti ile eksik işlem ayrılır.
4. repeat_call aynı araç ve tipli girdilerle tamamlanan çağrı sayısının hem biri hem kontrol sayısını aşmasıdır. repeat_local_effect ayrıca aynı yolda doğrulanan değişimleri ister. Talep kimliği, amaç, idempotency makbuzu ve harici işlem kesinliği bilinmez. Farklı argümanlı semantik tekrarlar kaçabilir.
5. Deneme, başlama, ret, hata, tamamlanma ayrı sayılır. Ret sırasında önerilen değişiklik uygulanmaz. recovery ancak doğrulanmış enjekte hata ve sonraki tamamlanma kapsamında bildirilir. Geri dönüş veya cleanup harici rollback kanıtı sağlamaz.
6. reconciled, partial, insufficient_evidence, incompatible, unsupported, limit ve conflict ayrı durumlardır. İşaretler tek başına gate değiştirmez. Çelişki kritik operation_evidence_invalid ile doğrulamayı kapatır. Doğrulanamayan karşılaştırmada tanısal sinyal geçerli karşılaştırma oluşturmaz. Eski sonuçlarda operations olmayabilir. Katı eski tüketiciler yeni alanı ve bulgu türünü tanımalıdır. Evaluator sürümü değişmedi.
7. Dosya, bellek ve dataset kapsamı kontrollü yerel durumla sınırlı. HTTP, SQL, mesaj, tarayıcı ve MCP için dış hizmet teslimatı, veritabanı commit'i veya geri alma doğrulanamaz. Çağrı ve gözlenen yerel değişim bunlardan bağımsızdır.

## Maliyet ve sonraki karar

Koşu başına 1024 çağrı, 4096 değişim, iz veya net kayıt, 64 yol derinliği, ilgili serileştirilmiş girdilerde 2 MiB ve çift başına 64 sinyal sınırı vardır. Sınırlar ana rapor doğrulamasının toplam süreç belleğini sınırlamaz. İndeksler olay ve veri boyutuyla büyür. Kanonik sıralama, durum farkı ve kural başına tarama ek maliyettir. Çağrı çiftlerinin Kartezyen çarpımı oluşturulmaz.

İki ısınma sonrası dönüşümlü on örnekte 10/100/1000 çağrı için medyan önce 4,967/17,072/163,812 ms, sonra 6,127/36,598/312,711 ms. Python tracemalloc tepe KiB önce 130/813/7966, sonra 131/813/7966. Yerel yük altında tek seri, süreç RSS veya hizmet SLA ölçümü değildir.

PV-02C için H24, H27 ve B27 zorunlu kanıt testleri olmalı. Gerekli kayıt doğrulanamıyorsa başarı verilmemeli. Sıra esnekliği, geçici yollar, tekrar sayısı ve alternatif araç eşdeğerliği sürümlü ve yetkili politikada tanımlanmalı. Bu aşamada böyle bir politika uygulanmadı.

## Yerel kabul kaydı

Başlangıçta sekiz regresyon operations alanı olmadığı için başarısız oldu. Son sürümde 38 yeni ve 22 PV-02A testi birlikte geçti. Önceki CI arşivlerindeki 1920 benzersiz kimlik ile yerel JUnit birleşimi karşılaştırıldı. Kayıp yok, toplam 1958. Bu çalışma için GitHub Actions başlatılmadı.

- Windows 1695/1695. İzole POSIX ilk koşuda 1694/1695. S3 katalog testinin 1000 kayıt varyantında SCENARIO_QUERY_BUDGET oluştu. Aynı sekiz saniyelik sorgu sınırıyla tekil kontrol ve ayrı tam koşu (1695/1695) geçti. İlk aşımın nedeni kesinleşmedi. İlk kayıt saklandı.
- Docker 112/112, Chromium 138/138, native ACL 13/13. Current ve legacy review, sentetik restore ve frozen suite pin kontrolü geçti. Son tam kayıtlarda hata veya atlama yok.
- İki yönetim deneyinde toplam 10 gerçek sentetik Docker yürütmesi, 42 kontrollü çağrı ve 8 karşılaştırma yapıldı. Karşılaştırmalar ek yürütme veya araç çağrısı oluşturmadı. Geçici yazma temel profilde ALLOW, açık yasakta BLOCK aldı. Her iki profilde de tekrar yazma ek yerel değişiklik sayılmadı. On cleanup doğrulandı.
- 438 girdi sabitlendi, 177 üretim dosyası paketlerde doğrulandı. Checkout dışı runtime-only Docker ve Chromium kontrolleri geçti. Dört değişen üretim dosyası iki pakette de kaynakla aynı. Benchmark dizini paketlere girmedi.
- Önceki 223 örnek değişmedi. PV-02A results.json içindeki after ile yeni tekrarın after sonuçları arasında gate, detected ve status farkı yok. B28 yeni kümede verified durumundan unverified durumuna geçti, BLOCK korundu. Eski ToolDeadlineError, ACL, Chromium veya geçici BLOCK olaylarının nedenleri hakkında bu kabul yeni kanıt sağlamaz.
