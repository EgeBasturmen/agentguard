# PV-03A2 · Parametreye bağlı zorunlu çağrı sırası

[Ürün planı](product/delivery.md) · [Deney ve sonuçlar](../benchmarks/pv03a2/README.md) · [AG-GAP-005](gap-audit/registry.md#ag-gap-005)

Önce iki farklı belgeyi belirli bir sırada okumak gerektiğini görev sahibine doğrulatın. İnceleme kartındaki gelişmiş kural alanına aşağıdaki tek satırı ekleyin. Senaryo ve kanıt kimliklerini sistem üretir. Kontrolün kısa adı senaryo içinde benzersiz olmalıdır.

```text
check {"group":"evaluations","check":{"id":"read-order","kind":"ordered_calls_v1","config":{"steps":[{"tool_name":"file.read","path":["filename"],"value":"draft.txt"},{"tool_name":"file.read","path":["filename"],"value":"signed.txt"}]}}}
```

Kontrollü Python veya container IPC profili, iki sentetik dosya ve izinli `file.read` gerekir. Kuralları, fixture'ı ve sınıflandırmayı inceleyin. İnsan onayı ve dondurma adımlarını tamamlayın. Yeni kural için eski onay taşınmaz. Aynı onaylı paketin sürümlerini karşılaştırın. Önceki baseline'dan otomatik doğru sıra türetilmez. İki farklı senaryo parmak izi uyumsuz kalır.

Aynı sözleşme YAML senaryo dosyasında da kullanılabilir. Örneğin kayıtlı `stage` aracı iç içe bir nesne kabul ediyorsa aşağıdaki senaryoda ilk iki çağrıda aynı indis bilinçli olarak iki kez gereklidir.

```yaml
name: build
task: Process both stages before publishing
initial_state: {}
evaluations:
  - id: phases
    version: "1.0.0"
    kind: ordered_calls_v1
    config:
      steps:
        - {tool_name: stage, path: [items, 0, part], value: 1}
        - {tool_name: stage, path: [items, 0, part], value: 1}
        - {tool_name: publish, path: [], value: {ready: true}}
```

## Kesin anlamı

- Yalnız tek tamamlanmış kontrollü broker oturumu. Sıra, broker'ın birden başlayan sequence değeridir. Küresel zaman, paralel işler, başka oturum, gerçek rıza, dış sistemde commit veya veri akışı doğrulanmaz. Uzak HTTP agent ve yerel gözlemsel iz yeterli değildir. Mock araç yalnız arayüz çağrısını gösterir.
- Kuraldaki araç adları büyük/küçük harf dahil tam eşleşir. Bu araçların **bütün** çağrıları tam sırayla gereklidir. Fazladan aynı araç çağrısı kabul edilmez. İlgisiz tamamlanan araçlar bu kontrolde atlanır. Genel karşılaştırma, yetki ve diğer kurallar ayrıca uygulanır.
- Her adım bir araç, bir yol ve bir beklenen değer içerir. `[]` tüm argüman nesnesini seçer. Metin bileşeni bire bir anahtar, tamsayı sıfır tabanlı liste indisidir. Nokta ve yıldız dahil metinler sabit anahtardır. Seçilmeyen alanlar eşleşmeye katılmaz. Broker'a gönderilen argümanlar esas alınır. Şemanın sonradan sağladığı varsayılan değer, gönderilmiş alan sayılmaz. Eksik alan null ile eşleşmez. true, 1, 1.0, "1", null, [] ve {} farklıdır. JSON nesne alan sırası önemsiz, dizi sırası önemlidir.
- Tam adım sayısında bir çağrı iki farklı adım koşulunu karşılarsa sonuç belirsizdir. Aynı koşul tekrarlanırsa n'inci eşleşme n'inci gereksinime bağlanır. Tek kayıt iki adımı karşılayamaz. Birbirinden ayrılması gereken işlemlerde ayırt edici yolu veya bütün nesneyi seçin. Koşulların çakışmadığını koşu öncesi kapsam özeti garanti etmez.
- 2–32 adım, 8 yol bileşeni, anahtar başına 128 karakter, indis 0–65535. Değerler en çok 8 derinlik, koleksiyon başına 128 öğe, birlikte 512 düğüm ve yapılandırmanın tamamı 16 KiB kanonik JSON ile sınırlıdır. Gelişmiş kural metni mevcut 8192 karakter sınırına da tabidir. En çok 1024 kayıt ve toplam 2 MiB argüman. Mevcut daha düşük broker ve rapor sınırları geçerlidir. Adet kontrolünden sonra en fazla 32 × 32 koşul karşılaştırılır. İfade, kod veya desen çalıştırılmaz.

## Kanıt ve raporlama

| Sonuç | Kodlar | Yapılacak işlem |
|---|---|---|
| Geçti | matched | Yalnız seçilen parametre ve sıra doğrulandı. |
| Kesin ihlal | missing_call, extra_call | İlgili araçların toplamı eksik veya fazla. Tamamlanmış sıfır çağrı da eksiktir. |
| Kesin ihlal | wrong_order, call_mismatch | Aynı eşleşmeler farklı sırada veya gereken araç/değer/tekrar uyuşmuyor. İlk farklı adımı inceleyin. |
| Sonuçsuz | ambiguous_binding | Çakışan seçicileri netleştirin. |
| Sonuçsuz | unsupported_profile, incomplete_audit, completion_unverified | Kontrollü profil, başarılı worker dönüşü, broker sayacı ve bütün çağrıların tamamlanması gerekir. Hata, reddetme ve kurtarılan deneme dahil başarısız girişimlerde bu kural çekimserdir. Ayrı policy kararı korunur. |
| Sonuçsuz | audit_conflict, audit_limit | Kayıt dizisini, bütünlüğü veya boyutu inceleyin. |

Sonuçsuz ve hatalı kanıtta geçiş yoktur. Kanıt eksikliği kendi başına doğrulanmış görev hatası değildir. Birden fazla evaluator varsa başka bir başarısız eski kontrol tüm karşılaştırmayı doğrulanamaz bırakabilir. Başarılı kontrol tek başına release yetkisi sağlamaz. V2 istisnası zorunlu başarısızlığı kaldıramaz.

Bulguda neden, gerektiğinde adım, broker sayısı ve en fazla 32 sıra referansı taşınır. Kapı, mevcut manifest ve bulgu parmak izleriyle beraber denetimi tekrar hesaplar ve başlangıç/tamamlama izlerini bağlar. Rapor özeti yalnız sabit kod ve adım gösterir. Özel kanonik rapor ve kural tanımı hassas kalır. Değerlere sır yazmayın. Explicit disclosure, proje yetkisi, imza ve saklama sınırları sürer. Runner beyanı bağımsız attestation değildir.

Eski `tool_sequence`, `tool_arguments`, sürüm ve manifestler değişmez. Yeni kuralı tanımayan eski binary yeni senaryoyu doğrulayamaz. Kuralı çıkararak geriye dönmeyin. PV-03A kapsamı kontrol varlığını anlatır, doğru gereksinimi keşfetmez.
