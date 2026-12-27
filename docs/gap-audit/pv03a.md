# PV-03A · Bir senaryo sürümünde test kapsamı

## Kullanım

Senaryolar → Kütüphane → Bu senaryoyu incele ve onayla → **Test kapsamı**. Mevcut kart açılınca ek zorunlu alan veya işlem yok. Kanıtları ve kontrol türlerini görmek için ayrıntıyı bir kez açın. Öneri görmek onay gerektirmez. Düzenleme ve onay eski yetkileriyle yapılır. Gerekliyse kuralı veya gelişmiş senaryoyu değiştirin, revizyon etkisini inceleyin ve yeniden değerlendirin.

1. **Kontrol ediliyor** yalnız yazılı kuralın dar anlamı içindir. Başarılı test demek değildir. Kısmi kontrolün sınırını okuyun. Kontrol edilmeyen her olasılığı gerekli saymayın.
2. **Beklenti belirtilmemiş** ayrı bir iş kuralı çıkarılamadığını bildirir. Görev metni, üretim kaynağı, araç adı, izin, geçmiş yanıt, önceki sürüm veya keşif bulgusunu doğru sonuç kabul etmeyin.
3. **Desteklenmiyor** ve **belirsiz** kanıt yokluğunu başarılı saymaz. Desteklenebilir kanıtın gerçekten bulunduğu sınanmadı. Çalıştırma sonrası güvence bu kapsamda yoktur.
4. Kaydedilmemiş seçimlerde özet saklanır. Başka sekme değişikliği canlı izlenmez. Kataloğu yenileyin. Kart ilk veri isteğinde kimliği, revizyonu ve kayıtlı incelemeyi karşılaştırır. Eski sunucuda kapsam yoktur. Üretim bağı olmayan kayıtta tarihsel kaynak bilinmiyor uyarısı verilir.

## Kaynak ve güven sınırı

[Authoring](../../src/agentguard/management/authoring.py) içindeki mevcut proje okuma yetkili case yolu, aynı salt okunur kontrol ve senaryo deposu anlık görünümünü kullanır. Yeni API izni veya depolama yoktur. Kimlik doğrulamanın bağımsız hız sayaçları değişmez. Çağrı başına yeniden türetilir. Grup varsa kaynak özeti, çalışma profili, bağlantı ve üretim isteği eşleşir. Anlık bağ özeti çalışma alanı, proje, bağlantı, kayıtlı kaynak, grup, nesne, aday, sürüm, aday parmak izi, durum ve review kaydını içerir. Bu özet sunucu imzası veya diskteki kaynağın o an değişmediğinin kanıtı değildir.

Katalogdaki bütün kayıtlar taranarak yeni değerlendirme üretilmez. [Sürümlü görünüm](../../src/agentguard/evaluation/coverage.py) var olan Scenario doğrulamasından, kayıtlı kontrol türlerinden ve karşılaştırıcının [kanıt türetiminden](../../src/agentguard/regression/sufficiency.py) yararlanır. Kontrol kaynağı, bir tabanlı sıra ile yalnız bu anlık görünümün checks dizisine bağlanır. Zorunlu karşılaştırma kanıtları ile kontrol bazındaki kanıt desteği ayrıdır. Başka sürüme taşınamaz. Düz metin beklentiler, model yanıtları, özel değerler ve seçici yollar ek çıktıya kopyalanmaz. Mevcut yetkili editörün görüntülediği senaryo içeriği bundan ayrıdır.

- İlk üretilen kayıt öneri, düzenleme veya insan incelemesi taslak, doğrulanmış onay kaydı onaylıdır. Reddedilmiş veya belirsiz review seçimi onay değildir. Yetkili kayıt durumu ve tek tek kararlar mevcut kartta kalır.
- Tür ve kontrol grupları iddia taşımaz. Aynı boyutta farklı kapsamlar birleştiğinde kısmi veya bilinmeyen sonuç gösterilir. Kullanıcıya teknik referanslar dışında en fazla üç öneri doğrudan gösterilir. Diğerleri açılabilir. Bir kuralın ilgili olduğu belirlenemiyorsa eksiksiz bir kontrol listesi varsayılmaz.
- Ek analiz sınırları 128 kontrol, 8.192 değer düğümü, 24 derinlik, kap başına 1.024 öğe, 262.144 metin karakteri, 32 KiB değerlendirme gövdesi ve sınırlı bağlama zarfıdır. Var olan EvaluationSpec sınırı 100 kalır. Bu sınırlar tüm editörün veya önceki doğrulama işleminin maliyetine ilişkin garanti vermez. Eksik, bilinmeyen veya limit dışı içerikte ayrıntılı güvence üretilmez.
- Yeni koşu, private rapor yükleme, model çağrısı, review, approval, freeze, politika istisnası veya release yetkisi oluşturulmaz. [Kapsam deneyi](../../benchmarks/pv03a/README.md) ve [36 tarihsel örnek](../../benchmarks/pv03a/history.md) ürün testi sayısına dahil değildir.

## Sonraki bağlantılar

Discovery finding → Risk proposal → Eksik test kontrolü → Scenario candidate → Fixture ve oracle proposal → Human review → Approved execution. İleride S5-01 yetki, bütçe ve kanıt bağlarını yeniden doğrulayarak S5-02 önerisini yalnız aynı kaynak ve revizyondaki yerel referanslarla eşleştirebilir. S5-03/04 için yalnız izinli tür ve kanıt referansları aday girdidir. İnsan onayı ya da harici paylaşım izni devralınmaz. Yeniden üretimde eski bağı iptal edin. Bu akış henüz otomatik değildir.

PV-03A2 ayrı onay gerektirir. Mevcut EvaluationSpec kaydında sonlu adım dizisi, araç adı, türü korunan tam argüman veya izinli seçici ve açık tekrar kuralı tasarlanmalı. Başlamış, reddedilmiş ve tamamlanmış çağrıların kapsamı ayrı belirlenmeli. Bozuk veya eksik sıra bilgisi belirsiz kalmalı. İleri ve ters üç örnek çifti, eksik ve fazla çağrı, eşdeğer seçim, reddedilen deneme ve eski manifest uyumu birlikte sınanmalı. Mevcut isim sırası kuralı aynı kalmalı.

## Yerel doğrulama notları

- Önce yedi kırmızı regresyon, ardından 23 backend ve yedi yeni Chromium kontrolü. İlk ek yetki denemesinde fixture anahtar alanı yanlış seçildi. Kimlik alanı key_id ile düzeltildi.
- İlk tam Chromium koşusunda kayıp yanıt testi, yeni kapsam ayrıntısındaki belirsiz sözcüğüyle istekten önce eşleşebildi. İki sekmeli deneyde onaydan önce eski seçici eşleşirken işlem uyarısının boş olduğu görüldü. Test artık görünür işlem uyarısını ve daha özgül metni bekliyor. İstek ve backend kabul denetimi korunuyor. Aynı koşuda proje seçimi boş kaldığı için bir kaynak inceleme fixture kurulumu da sonuçlanmadı. Tekil doğrulamanın geçmesi bu ikinci olayın nedenini kanıtlamaz.
- İlk paket karşılaştırmasında tarayıcı servisi hazır olmadı. Temizleme sırasında Windows erişim hatası da görüldü. Yeni izole Playwright 1.66.1 deneyinde eski dizinlerde 1260 başlatılamadı, ayrı Chromium 1260 kurulumu ve aynı wheel ile tarayıcı ve Docker doğrulaması geçti. Tarihsel olaylar veya temizleme sorunu kapatılmadı.
- Yeni çıktı [üretim kapsam matrisinin](../../src/agentguard/generation/coverage.py) yerine geçmez. Matris gereksinim ve eksen başına öneri, onay ve yürütülen kanıtı izler. Bu değerlendirme tek revizyonun koşu öncesi anlamını açıklar. Öneri üretilmeyen boyutlar geçerli sayılmaz. Uzmanlık gerektiren özel amaçlar, izinler ve bağımsız dış etki kanıtları kullanıcıya kalır.

## Başlangıç tasarımının kaydı


**İlk tasarım.** Hedef, tek bir senaryo revizyonu için kullanıcının “hangi beklentiyi gerçekten sınadım, hangisini açık bıraktım?” sorusunu yanıtlamak. [Birincil mekanizmalar](registry.md#ag-gap-001) ve [36 vaka](cases.md) giriş verisidir. Tarihsel gate sonucunu değiştirmek bu paketin kabul koşulu değildir.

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
