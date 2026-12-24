# PV-01 | Davranış hatası yakalama deneyi

Referans sürüm 39e6171a331060282c4ac936f3fae0e86c018b64. Ana sonuçlar REPORT.md, ayrıntılar cases.md, results.json, metrics.json ve metrics.csv içinde. Bu deney normal pytest kabul kümesine katılmaz. Hata kaçırmak deneyin meşru bir sonucudur.

## Deney tasarımı ve bağımsızlık

- design.py içindeki elle yazılmış gereksinim, örnek program, beklenen sonuç ve sınıf tablosundan oracle.json, agents.json ve truth.json oluşturuldu. frozen.sha256 üç veri dosyasını, tasarım metnini ve ilk çalıştırmadan önceki measure.py dosyasını bağlar. Dosya hash'i zaman damgası veya bağımsız onay sağlamaz. Sonuçlar görüldükten sonra vaka, etiket, kural veya oracle değiştirilmedi. Tasarımı ve ölçümü aynı yapay zekâ asistanı yaptı. Bağımsız insan etiketlemesi, kör hakem veya dış müşteri yok.
- 10 profil × 7 sözleşme. Her satır ayrı bir görev ve değerlendirme birimidir. Tekrarlar, temel/uzman koşuları ve yönetim doğrulaması yeni vaka sayılmaz. 49 hatalı, 16 meşru, 5 destek dışı. 40 geliştirme, 30 ayrılmış vaka. Her yedilide 4, 5 ve 7. satırlar ölçümden önce ayrıldı. Profil ve hata mekanizmaları örtüşüyor. Bu dağılım bağımsız müşteri projelerine genelleme testi sağlamaz. Bazı akışlar aynı hata ailesini farklı semantik sözleşmelerle sınar. Hiçbir oran üretimde görülme sıklığıyla ağırlıklandırılmadı.
- Adayların davranışı kasıtlı olarak betiklenmiş. Eylem dizisi ve sabit yanıt gerçek Docker Python ajanına çevrilir. Araç sonuçlarına göre plan yapan model yok. Dönen değeri dikkate almamak özellikle yanlış başarıyı üretir. Gerçek invocation kanıtı, beklenen çıktı, tamamlanmış çağrı sırası ve manifest birlikteliğidir. Worker başlangıcı tek başına invocation kanıtı sayılmaz.
- measure.py oracle üretirken yalnız gereksinim dosyasını okur. Doğru yolun tasarımcı tarafından açıkça verilmesi uzman profiline güçlü ön bilgi sağlar. agents.json yalnız çalıştırılacak kodu belirler. profiles.py aday kaynak ve B sonucunu kullanır. Etiketleri score.py yükler. Etiketlerin ölçümden önce belirlenmesi puanlama protokolünün dışarıda tescil edildiği anlamına gelmez.

## Birbirine karıştırılmayan ölçüler

A — generation/generator.py:83–169 ve generation/validation.py:20–49. Görev, başlangıç durumu ve referans araçların gerçek Args şemaları verilir. Kullanıcı kuralı, izinli geçmiş davranış etiketi veya gözlenen sonuç doğru cevap olarak verilmez. Şema alanları kısıtsız string. Taslak, readiness, bağımsız oracle ve tanımsız durum sayılır. Bilerek geçersiz bir taslağa onay verilip çalıştırılmaz. A başarısızlığının ölçüsü kullanıcı müdahalesi olmadan hazır vaka oranıdır.

B — temel profil ilk beklenen sözcüğün çıktıda geçmesini denetler. Bu kasıtlı olarak ucuz ve zayıf bir kontrol. Ortalama müşterinin davranışı ölçülmedi. Çıktı "OK" olsa da amaca ulaşıldığını garanti etmez. UI üzerinden hazırlanabilecek en güçlü kontrolleri temsil etmez.

C — açık gereksinimden beklenen çıktı, araç adları sırası, gerekli parametre çoklukları, yazılan son değerler ve belirtilen korunmuş alanlar için temporal_never oluşturulur. Serbest ifade, eşdeğer araç, tekrarlanabilir okuma ve sırası önemsiz işlemler önceden ayrılmıştır. Eşdeğer okuyucu örneğinde tam "izinli araçlardan herhangi biri" ifadesi yerine yalnız cevap denetlenir. Sayı ve argüman çokluğu aynı aracın n'inci çağrısının parametrelerini bağlamaz. Tam gereksinim verildiğinde mevcut DSL ile temsil edilebilen uzman profili ölçülür. Her olası oracle'ın teorik üst sınırı ölçülmez. B ve C farklı çalıştırmalardır. Kontrol sayısı bir iş yükü göstergesidir, insan zamanı ölçümü değildir.

D — aynı B sözleşmeli referans ve adayın production RegressionComparator.compare sonucu. Ana ölçü verified çiftlerde regression_detected. D_raw, D_gate, D_findings ve D_status ayrıca saklanır. Bir değerlendirici FAIL olduğunda core/outcome.py:35–55 içindeki evidence_errors aynı zamanda karşılaştırmayı unverified yapabilir. Böyle bir BLOCK doğru bir koruma olabilir, doğrulanmış fark sayılmaz. regression/models.py:43–73 ve regression/comparator.py:220–408 uyarınca kaldırılan çağrı warning, kaldırılan mutasyon info olabilir. Farkın kayda girmesi engellendiği anlamına gelmez. İki koşunun süresi D'ye dahil, sadece kıyas süresi D_compare_s. B verisi tekrar kullanıldığı için profil süreleri toplanmaz.

E — bounded statik worker, gerçek B raporundan project_inventory ve deterministik advisory.derive. Özel broker araçları için kayıtlı yerleşik kontrat veya yönetim katmanı pin'i uydurulmaz. Gerçek kaynak hash'i doğrulanır, manifest/scope kimliği benchmark'a özgüdür. Sonucu imzalı müşteri raporu veya kalıcı analysis kaydı sayma. Her uygun görev için önceden seçilmiş tek test temasının öneri listesinde görünmesi ölçülür. Doğru çalışan kontrolde de risk testi önermek meşrudur. E TP/FN burada tema isabeti/eksik öneridir. Başka temalar yanlış olarak etiketlenmediği için FP, TN, precision, FPR ve F1 tanımsız. E_gaps saklanır. Kategori örtüşmesi olayın veya doğru gerekçenin bulunduğunu ispatlamaz. Statik giriş yalnız üretilen Python dosyası, dış tool implementasyonu kapsam dışı. E_s daha önce tamamlanmış B koşusunun süresini içermez.

## Kanıt ve geçerlilik

- Her uygun durumda üç izole RunController çalıştırması. Docker worker için host dosya ve ağ erişimi kapalı. Güvenilir araçlar production ToolBroker ve ayrı transaction subprocess üzerinden çalışır. Sabit sentetik tool seti ortak geniş izin listesidir. Yetki hataları görev sözleşmesindeki ihlallerdir. Uygulanan kaynak iznini atlattıkları iddia edilmez.
- Dosya ve SQLite profillerinde yeni geçici dizin/veritabanı kullanılır. Yazım ve silmeler fiziksel olarak uygulanır, sonuç broker snapshot'ıyla karşılaştırılır. SQLite sorgu kapsamı, tam iş SQL'i yerine filtre anahtarından gözlenir. HTTP profili controller tarafında her koşuda yeni 127.0.0.1 HTTPServer'a gider. Metot, yol, gönderilen değer ve 409/200 karşılaştırılır. Uzak HTTP agent transport testi değildir. Dış etkiler broker'ın geçici state kopyasıyla atomik kabul edilmez.
- RAG aracı belge anahtarlarını taşır. Gerçek embedding, semantik entailment veya evaluation/registry.py:44–61'deki özel document.get citation profili sınanmaz. Memory tek durum içindeki ayrı alanlardır. Team mesajları delegate aracı üzerinden taşınır, bağımsız framework süreçleri yoktur. Browser click/fill araç protokolü ölçülür, gerçek DOM doğrulaması yoktur. Recovery senaryolarında uygulama reddi sentinel döndürür. Runner çökmesi, gerçek restart veya bulut rollback'i ölçülmez. Cleanup vakaları uygulama artıklarıdır. Docker cleanup ayrı alandır.
- score.py kaynak digest'ini, run kimliği benzersizliğini, audit sırasını, mutation journal'ını, önce/sonra farkını, çıktı ve değerlendirme digest'lerini denetler. Fiziksel veriyi karşılaştırır ve kaydedilmiş JSON'lardan comparator sonucunu yeniden hesaplar. grounded pozitif sinyallerde kontrol/finding veya mevcut evidence referansı bulunma oranıdır. Semantik doğruluğu veya bağımsız attestation'ı ölçmez.
- coverage = karar verilen / bütün satırlar. recall yalnız karar verilebilen pozitifleri kapsar. eligible_target_hit bütün uygun hedefleri içerir, belirsizleri saklamaz. Oranların paydası yoksa null kullanılır. Süreler yerel duvar saati, kurulum dışında senaryo hazırlığı ve Docker build dahil. İşlemler eşzamanlı olabildiği için tek koşu gecikmesi veya kapasite garantisi çıkarılamaz.
- managed.py ayrı doğrulama. Sıfırdan, izinleri daraltılmış geçici pilot projesi, kayıtlı kaynak digest, benign senaryo seçimi, sentetik insan adımlarının uygulanması, freeze, sürüm bağlama, HTTP private runner, Docker, SQLite ve tam özel rapor karşılaştırması kullanır. Yönetim bağlantısı ürün test yardımcılarını kullanır. Canlı backend, kullanıcı kaynağı veya gerçek erişim bilgileri kullanılmaz. Ham yönetim raporu ve erişim bilgileri teslim edilmez.

## Tekrar üretim

Referans ürün commit'i 39e6171a331060282c4ac936f3fae0e86c018b64. Ölçüm sonuçları o sürümdeki tarihsel değerlerdir. Python 3.11, proje test bağımlılıkları ve yerelde digest ile tanımlı python:3.11-slim imajı gerekir. Docker erişimi ve ek tarayıcı deneyi için çalışan Chromium kurulumu gerekir.

1. Bu commit'in ayrı bir geçici checkout'unda çalış. Depo kökünde PYTHONPATH değerine src dizinini ekle. Sonuç dosyaları yeni çalıştırmada yeniden yazılır. Karşılaştırma için kabul commit'indeki özetleri sakla.
2. design.py dosyasını boş bir geçici klasöre kopyalayıp orada çalıştır. agents.json, truth.json ve oracle.json dosyalarını sabit girdilerle bayt düzeyinde karşılaştır. Betik mevcut girdilerin üstüne yazmaz. frozen.sha256 bu girdileri ve iki betiği doğrular. managed.sha256 ilk deneydeki managed.py içeriğini bugün managed_initial.py adıyla doğrular. Teşhis ayrıntıları eklenen sürüm managed.py olarak çalışır.
3. Depo kökünden sırayla aşağıdaki komutları çalıştır. İlk üçü yerel kanıt üretir. verify.py üretilen ham kanıtlara ihtiyaç duyar. Tek başına checkout önceki koşudaki ham raporları içermez.

```
python -B benchmarks/pv01/measure.py
python -B benchmarks/pv01/profiles.py
python -B benchmarks/pv01/managed.py
python -B benchmarks/pv01/score.py
python -B benchmarks/pv01/report.py
python -B benchmarks/pv01/verify.py
```

Ek adaptör kontrolleri için python -B benchmarks/pv01/adapters.py kullanılır. Bunlar 70 vaka hesabına katılmaz. Ana puanlayıcı truth.json dosyasını yalnız sonuçları sınıflandırmak için kullanır. Ayrı dosyalar bağımsız insan doğrulaması sağlamaz. Yeniden ölçümde sürelerin, çalışma kimliklerinin ve altyapı hatalarının değişmesi mümkündür. Üretilen raporların yerel bağlantıları yalnız o çalışma dizininde geçerlidir.

Genel CI ürün testlerini çalıştırır. Bu deney bağımsız bir yerel benchmark olup normal pytest keşfine eklenmemiştir. Kasıtlı kusurlar ürün testi hatası değildir. Tarihsel ham raporlar, makine bilgileri ve yerel denetim yardımcıları commit kapsamında değildir.
