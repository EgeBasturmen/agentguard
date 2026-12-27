# PV-03A önerisi · Onay öncesi test yeterliliği

**Yalnız tasarım.** Hedef, tek bir senaryo revizyonu için kullanıcının “hangi beklentiyi gerçekten sınadım, hangisini açık bıraktım?” sorusunu yanıtlamak. [Birincil mekanizmalar](registry.md#ag-gap-001) ve [36 vaka](cases.md) giriş verisidir. Tarihsel gate sonucunu değiştirmek bu paketin kabul koşulu değildir.

## Kapsam

1. Yetkili [senaryo görünümünden](../../src/agentguard/management/scenarios.py) geçerli case, revision, kaynak ve review bağını al. [Scenario](../../src/agentguard/core/scenario.py), [EvaluationSpec](../../src/agentguard/evaluation/specs.py), ToolExpectation, fixture, [kontrol kayıtları](../../src/agentguard/evaluation/registry.py#L64) ve mevcut risk referansları dışında ikinci bir görev deposu oluşturma.
2. Her mevcut kontrolün doğruladığı boyutu, dayandığı işletilebilir kuralı ve [gerektirdiği kanıtı](../../src/agentguard/regression/sufficiency.py#L38) göster. Başlangıçta read-only türetilmiş görünüm yeterli. Bağlam anahtarı proje, connection, source fingerprint, generation, case ve revision içermeli. Review değişince yeniden türet. Kaynak veya yetki kaybında eski sonuç yeni revizyona taşınmamalı.
3. Birbirinden bağımsız üç sütun kullan. **Beklenti** kullanıcı onaylı, yalnız öneri veya belirtilmemiş. **Kontrol** mevcut, kısmi, eksik veya bu profilde ifade edilemiyor. **Kanıt** beklenen kayıt türleri ve profilin bunları sağlayıp sağlayamadığı. Henüz çalıştırılmayan koşuya “kanıt doğrulandı” yazma. Gerçek saklı kanıt değerlendirmesi B'dedir.
4. Kural kimliği ve türünü göster. Alan adları hassas olabileceğinden yalnız yetkili görünümde gereken kısa açıklama ve güvenli referans ver. Kaynak kodu, gerçek argüman değeri, özel rapor veya prompt çoğaltma. Eski ve temsil edilemeyen kuralları “kontrol yok” diye düşürme. Advanced yol korunur.
5. Kullanıcıya tek sonraki işlem sun. Öneriyi incele, beklentiyi tamamla, destek sınırını gör veya mevcut onaylı taslağa dön. Sessiz confirmed, approval, execution, provider çağrısı veya politika üretimi yok.

## Karar tablosu

| Girdi | Mevcut kontrolün anlamı | Uygun uyarı | Yapılmayacak çıkarım |
|---|---|---|---|
| output_contains OK | Bir alt dize | Zorunlu alan, yasak veri ve görev son koşulu belirtilmemiş olabilir | “Yanıt yanlıştır” |
| tool_arguments ve min_calls | Eşleşen başarılı çağrı için alt sınır | Fazladan çağrı, yanlış ek hedef veya sıra ayrıca kontrol edilmeyebilir | “Yalnız izinli hedefe yazdı” |
| tool_sequence, temporal_before | Ad dizisi veya iki isim arasında önce gelme | Aynı adlı çağrıların rol, parça veya seçici bağı bu kuralla doğrulanmıyor | “Çağrılar semantik olarak doğru sırada” |
| Sadece final state | Tanımlı yolun son değeri | Geçici değişiklik yasak mı, journal gerekli mi? | “Kaynak hiç değişmedi” |
| Zorunlu eylem tanımsız | Geçmişte görülen bir işlem | Zorunluysa adet, sonuç veya durum belirt | “Önceki sürüm doğru oracle” |
| Discovery olasılığı | Kaynakta bir araç veya ilişki işareti | İlgili sınırı test etmek ister misiniz? | “İzin uygulandı, etki gerçekleşti” |
| Uzak işlem veya unknown | Sınırlı gözlem | Dış receipt veya desteklenen başka profil gerekebilir | “Teslim edilmedi” veya “başarılı” |

Bir görevde hangi saatin, çalışanın veya dosyanın doğru olduğunu yalnız şemadan çıkarmak mümkün değildir. PV01 örneğinde OK kontrolüne bakarak saatin eksik olduğu tahmin edilmemeli. Gösterilebilecek somut bilgi, görev çıktı alanları için açık bir kontrol bulunmadığıdır. Sağlanan görev koşulu ile fiili kural arasındaki fark ayrıca gösterilebilir. Yüzde güven veya her alana zorunlu checkbox yok.

## Sınır ve ek karar

PV44, PV58 ve H11 için PV-03A eksik ordinal bağı görünür hale getirir. Gerçek evaluator çözümü PV-03A2 — Argument-Bound Ordered Call Evaluator paketinde ayrıca onaylanır. Bu iş pilot sonrasına belirsiz ertelenmez. Sıra PV-03A → PV-03A2 → PV-03B → PV-03C olarak planlanır. Olası dar uzantı yalnız tamamlanmış ve audit sıra numarası geçerli broker çağrılarını, sınırlı tipli hedef seçiciyi ve beklenen sırayı kullanır. Aynı adla farklı argümanları, fazla çağrıyı, retleri, kayıp kaydı ve belirsiz eşlemeyi ayrı test eder. İfade dili, regex tabanlı gizli istisna veya oturumlar arası yapay zaman sırası önerilmiyor.

## Önerilen kabul

- [İlk yedi kayıt](registry.md#ag-gap-001) altındaki 36 kaçış için kontrol boyutları tek tek eşlenir. Beklentisi verilmeyen durumda sistemin hedefi bilemeyeceği ayrıca kaydedilir. Görev adından veya vaka ID'sinden özel kural yok. Dört eşdeğer görünen çıkış için kapsam sınırlaması açık.
- PV40/PV54 için B’de tanımsız gereksinim ve C’de sonuçsuz değerlendirme ile PV25 geçici etki ayrı. PV44/PV58/H11 için yalnız isim kontrolü tam sayılmaz. Yedi C1 vakasında zorunlu kanıt yokluğu davranış hatasına dönüşmez. 40 C2 ve dokuz eski meşru varyasyonda kapı kararı değişmez.
- Doğru kontroller ve meşru değişiklikler için gereksiz uyarı sayısı ölçülür. Uyarı üretmek tek başına başarı sayılmaz. Yeni etiketler, iyi ve kötü görev ikizleri, hangi beklentinin sisteme verildiği ve ölçülemeyenler PV-03C öncesinde sabitlenir.
- Güncel ve legacy review, iki sekme, geç yanıt, proje değişimi, logout, kaynak drift, erişimi iptal edilen kullanıcı, paylaşım onayı ve özel içerik canary doğrulanır. Yeniden yükleme review ve approval durumunu değiştirmez.
- Yeni depolama, migration ve engine yok. Kabul çıktısı kontrol matrisi, korunan kararlar ve ölçülen manuel eylemler. Uygulama tahmini 6–10 gün. Ek sıra evaluator'ı 4–7 gün. [PV-03B/C ve devamı](roadmap.md) için ayrı karar gerekir.

PV-03A read-only Oracle Coverage ve Test Sufficiency analizidir. 36 tarihsel yanlış ALLOW vakası bu paketle çözülmüş sayılmaz. Gate veya evaluator değişmeden kapsamın görünür olması kapanış kanıtı değildir. Her vaka için gerçek çözüm bağı cases.md içinde tutulur.
