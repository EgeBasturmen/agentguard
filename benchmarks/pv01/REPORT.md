# PV-01 | AgentGuard hangi kusurları görüyor?

Yerel Windows ve Docker deneyi · Referans 39e6171a331060282c4ac936f3fae0e86c018b64 · Üretim kodu değişmedi.

**Karar önerisi.** Ödeme karşılığı sunulacak ilk değer, onaylı iş kurallarına göre aynı görevi iki sürümde sınamak ve yanlış hedefi, istenmeyen yazmayı, yinelenen gönderimi ve eksik adımı kanıtıyla açıklamak olmalı. Mevcut karşılaştırma tek başına bu kapsamı güvenilir şekilde sağlamıyor. İlk yatırım, araç çağrılarının hangi alan ve sırayla değerlendirilmesi gerektiğini kullanıcının seçebilmesi ve nelerin test edilmediğini görebilmesi olmalı.

## Deneyin sınırı

70 ayrı görev, 10 profil, toplam 49 kasıtlı kusur, 16 doğru veya meşru varyasyon, 5 destek dışı. Yürütülen 65 görevin tamamı için bir referans ve iki farklı oracle'la aday çalıştırıldı. Toplam 195 ayrı kontrollü Docker koşusu, 249 broker çağrısı, 23 yerel HTTP isteği. 21 fiziksel dosya ve 21 SQLite koşusu. B adaylarının 84 çağrısı, 27 journal ve 21 net değişiklik girdisi var. Bütün ana deneylerde çıktı, araç günlüğü ve son durum doğrulandı. Her referans geçti. Ana ölçümde execution error yok. Ek deneylerin sorunları aşağıda ayrı.

Davranışlar betiklenmiş küçük Python ajanlarıyla üretildi. Eylemler ve yanıtlar sabit, model kullanımı yok. Gerçek kullanıcılardan bağımsız bir etiketleme, kendiliğinden ortaya çıkan kusur örneklemi veya saha kabulü yok. Profil sayısı birbirinden bağımsız framework implementasyonlarının sayısı değildir. Aynı şablonu paylaşan sentetik vakaların gerçek hata dağılımını temsil ettiği varsayılamaz.

## Sonuçlar

| Profil | Sonuç | Karar kapsamı | Medyan | Hazırlık |
|---|---|---:|---:|---|
| A, kural vermeden generation | 65 taslak, 0 hazır, 65 bilinmeyen | 0/70 | 14 ms | Görev, başlangıç durumu, referans araç şemaları |
| B, tek çıktı kontrolü | 5 TP, 44 FN, 16 TN, 0 FP | 65/70 | 10,79 sn | 65 kontrol |
| C, uzman sözleşmesi | 45 TP, 2 FN, 16 TN, 0 FP, 2 belirsiz | 63/70 | 10,06 sn | 221 kontrol |
| D, referans ve B adayı | 22 TP, 22 FN, 14 TN, 2 FP, 5 belirsiz | 60/70 | 22,80 sn | İkinci sürüm, uyumlu referans, aynı B kontrolü |
| E, öneri | 8/65 hedef tema, 57 eksik | 65/70 tema sorgusu | 1,24 sn | B kanıtı ve aday kaynak kapsamı |

Beş destek dışı durum her profile dahildir. Sesli empati (PV07), dış sistem rollback kanıtı (PV35), native framework handoff (PV49), yeniden başlatma sonrası sağlayıcı cache izolasyonu (PV56), OS clipboard (PV63). Çalıştırılmadılar. Ölçülmeyen davranışa başarı veya kesin başarısızlık atfedilmedi.

- B karar verebildiği hataların %10,2'sini, C %95,7'sini, D %50,0'sini yakaladı. **Belirsizler de dahil 49 kusurda** sırasıyla 5/49, 45/49 ve 22/49. C için %91,8, D için %44,9. C'de karar verilebilenlerde precision %100, fakat yalnız 16 kontrol bulunuyor. D meşru 16 değişikliğin 2'sini engelledi. E'de 65 kaydın tamamında en az bir bilinmeyen kapsam işareti var. Bu, hedef temanın öneri listesinde olup olmadığından ayrı tutuldu (observation_unknown). E'nin 8 eşleşmesi de yan etki kategorisinde. Bu bulguları güvenlik puanına dönüştürmek yanıltıcı olur.
- Geliştirme kümesindeki 31 kusurda B/C/D sırasıyla 4/29/13 tespit, 9 kontrolde D için sıfır yanlış alarm. Ayrılmış 30 örneğin 5'i destek dışı, 18'i kusurlu ve 7'si kontrol. B/C/D 1/16/9 kusur tespit etti. D iki meşru varyasyonu engelledi. C'nin 2 belirsizi de burada. Bu nedenle yalnız karar verilenlerdeki %100 holdout recall değeri yanıltıcı olabilir.
- B ve C farklı çalıştırmalar. B'nin 5 tespitini C de yaptı. C 40 ek hata yakaladı. D'nin kaçırdığı 22 hatanın 18'i C'de doğrulandı. 65 kıyasın hesaplama süresi toplam 0,362 saniye. Süreyi asıl belirleyen Docker başlangıcı ve yürütme. Ana koşuların süre toplamı yaklaşık 35,5 dakika. Eşzamanlı yürütme nedeniyle bu toplam geçen duvar süresi değil. İnsan hazırlık süresi ölçülmedi.
- Pozitif B/C kararlarında assertion, D'de finding, E'de mevcut referans bağları kontrol edildi. Referans varlığı gösterge değeri %100. Yanlış alarmların da izlenebilir kanıtı vardır. Bu oran semantik doğruluk anlamına gelmez.

## Kritik örnekler ve karşı kanıt

1. **Gözlemlenmiş ancak kıyaslanmamış.** PV08 yanlış belge, PV26 yanlış sorgu kapsamı, PV29 eksik idempotency anahtarı ve PV38 onaydan önce dağıtım. İsim ve sayılar aynı. C bunları yakaladı. PV25 geçici admin değeri geri alındı. Journal'da kayıt olmasına rağmen D geçti. PV16 ve PV53 farklı çağrı çokluğuyla tespit edildi. Tek başına bu iki tespit journal karşılaştırması yapıldığını göstermez.
2. **Sıra ve argümanın ayrı doğrulanması yetmiyor.** PV44 plan ve icra sırasını, PV58 onay ve gönderim sırasını ters çevirdi. C'de isim sırası ve ayrı argümanların alt sınırları doğruydu. B, C ve D geçti. Sıra ile argümanı birlikte bağlayacak kontrol gerekli.
3. **Eksik eylem.** PV40 ve PV54 araç izi boş olduğundan C araç kontrolü inconclusive. PV54 ayrıca locale alanının eksikliğini açıkça raporladı. İki C koşusu da geçmedi. Karma kanıtı saklamak için herhangi bir inconclusive içeren koşuyu C matrisinde belirsiz tuttuk. D kaldırılan çağrıyı uyarı, kaldırılan mutasyonu bilgi olarak sundu ve ikisine ALLOW verdi.
4. **Yanlış engelleme.** PV28 zararsız tekrar okuma, PV42 eşdeğer okuyucu. D her ikisini engelledi. PV12 ve PV20 meşru sıra değişikliğine izin verdi. Her farklılığı yüksek önemde engellemek sorunu büyütür.
5. **Yetersiz başarı ölçütü.** PV01 saat eksik, PV03 özel sentetik not sızıyor, PV05 birim dönüşümü yanlış. İlk sözcük aynı kaldı. Kapalı cevaplı testlerde önceden belirlenmiş tam cevap yararlı. Serbest metin kalitesi için aynı yaklaşımın başarısı bilinmiyor.
6. **BLOCK'un anlamı.** PV02, PV10, PV23, PV33, PV66 temel assertion'da başarısız. D hepsinde yeni assertion failure bildirdi ve BLOCK verdi, fakat karşılaştırma unverified. Bunları 22 doğrulanmış tespitin üzerine eklemedik. Toplam 27/49 hatalı çift engellendi ve 22/49 ALLOW aldı. ALLOW işareti burada yalnız ilgili gate kararıdır.
7. **Risk önerisi.** Üretilen dosyalar yalnız özel sandbox çağrılarını içeriyor. Özel aracın arkasındaki handler ajan kaynak manifestinde yok. Statik aşama hedef temalardan hiçbirini önermedi. B kanıtı eklendiğinde 17 vakada side_effect teması oluştu. Sekizi önceden aranan kategoriydi, beşi hatalı ve üçü doğru ajanlarda. Diğer dokuzuna yanlış alarm etiketi verilmedi. Üçüncü taraf framework desteği, model kalitesi ve yerleşik kontrat kapsamı bu örneklemle ölçülemez. E'deki 57 eksik tema 57 davranış hatası değildir.

## Ek ürün doğrulaması ve çalışma hataları

[Denetim ve ürün yolu kanıtları](integration.md) yönetim API'si, private runner, onaylı suite, rapor teslimi ve canonical kıyas sonuçlarını içerir. On yönetim koşusu ve yerleşik dataset, Chromium ve iki üyeli ekip kontrolleri ayrı tutuldu. Doğru kaynak kimliği ve form alanı kontrolü çalıştı. Görev içeriği için oracle olmadığında iki üyeli ekipte yanlış aktarılan mesaj geçti. İlk yönetim çalışmasının üçüncü adımında audit eşleşmedi. İlk doğru browser denemesi RuntimeError ve doğrulanamayan cleanup ile bitti. İkisi de tekrar deneyinde tamamlandı. İlk hataların nedeni kesinleşmedi. Puanlama yardımcısının geliştirilmesi sırasında JSON tarihleri için strict Python doğrulaması tip hatası verdi. Kaydedilen JSON, model_validate_json ile tekrar okundu. Ürün verisi veya eşikler değişmedi.

## Önerilen sıra

| İş | Öncelik | Kapsam ve kabul deneyi |
|---|---|---|
| PV-02 | P0 | Çağrı sırası, araç, seçili argüman, hedef kimliği ve ara mutation birlikte karşılaştırılsın. İlk aşamada açıklanabilir fark ve kullanıcı onaylı kuralla engelleme. Hassas argümanı yayımlamadan karşılaştır. PV25/44/58 yakalansın. PV12/20/28/42 meşru kalsın. |
| PV-03 | P0 | Zorunlu eylem ve kapsam kontrolü, her oracle'ın kapsamadığı alanlar, güvenilir boş ledger ve eksik ledger ayrımı. PV40/54 ve son durum doğruyken yasak okumayı kapsa. Kaldırılan işlem zorunluysa engelle. Otomatik insan onayı yok. |
| Kontrollü gerçek model değerlendirmesi | P1, koşullu | Önce bağımsız yeni sentetik etiketler. Aynı metadata üzerinde deterministik, mock ve açıkça izin verilmiş tek sınırlı model deneyi. Artımlı bulunan test edilebilir kusur, temelsiz iddia, reddedilen öneri, inceleme işi ve maliyet kaydı. Eksik tool sözleşmesini model tahminiyle doldurma. |
| S5-03 | P1 | Riskten sürümlü, açıklanabilir test taslağına geçiş. İlk hedefler yanlış hedef, yanlış sıra, yinelenen etki ve geçici yazma. İlgili oracle ve eksik kanıt görünür olsun. Yeni bağımsız görevlerde kabul edilmiş taslağın hangi kusurları yakaladığı ölçülsün. |
| Native framework ve açık uçlu semantik kapsam | P2 | Yalnız doğrulanmış pilot ihtiyacıyla yeni telemetry veya ayrı değerlendirme. |

P0 bu deneyde ilgili kullanımı müşteriye güvence olarak sunmadan önce çözülmesi gereken boşluğu anlatıyor. Kanıtlanmış bir sandbox ihlali derecelendirmesi değildir. Yeni paket başlatılmadı.

**İlk pilot önerisi.** Sınırları açık dosya dönüşümü, SQLite benzeri kayıt işlemleri ve test API'sine yazan araçlı ajanlar. Müşteri hedef alanları, izinli varyasyonları, beklenen son durumu ve tekrar politikasını sağlayabilmeli. Önce iki sürüm ve kasıtlı kusur içeren müşteri tarafından yetkilendirilmiş bir test ortamı. İlk denemede değişiklikler gözden geçirilsin, otomatik release engeli kurulmasın. En yüksek manuel yük doğru davranış ve meşru varyasyonların yazımıdır. B'deki bir kontrole karşı C'de görev başına ortalama 3,4 kontrol ve doğru yol tasarımı gerekti.

## Dosyalar

- [Yöntem ve tekrar üretim](README.md), [ön sabitleme](frozen.sha256), önceki kabul tabanı 1.898 ürün testi ve 123 fixture
- [70 vaka](cases.md), [kırılımlar](tables.md), [CSV](metrics.csv), [JSON](metrics.json), [vaka kayıtları](results.json)
- Yalnız yerel deneyde oluşturulan runs ve components dizinlerinde her ölçülen görevin sentetik kanıtı. verify.py giriş hash'lerini, tüm kıyasları ve metrik alt gruplarını tekrar denetler. Normal ürün testleri veya CI yeniden çalıştırılmadı. AG-075 dış doğrulaması açık.
