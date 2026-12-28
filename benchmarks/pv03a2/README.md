# PV-03A2 · Argümana bağlı çağrı sırası

[Ürün sözleşmesi](../../docs/pv-03a2-ordered-calls.md) · [Sabit girdiler](cases.json) · [Sonuçlar](results.json)

## Tekrar üretim

Depo kökünde test bağımlılıklarıyla `python benchmarks/pv03a2/score.py` çalıştırın. Betik hash kontrolünden sonra kayıtlı satırları yeniden hesaplayıp bayt düzeyinde karşılaştırır. `--write` yalnız yeni ölçüm üretmek içindir. Satırlarda süre veya özel rapor bulunmaz. Süre ve Python tahsis ölçümü konsola gider.

Girdiler implementasyondan önce sabitlendi. SHA256 `d6ad5425fb1d32a9d1b9b06152b2d0f2c9088204f380a05e675f47604b911fab`. Beklentileri ve değerlendirmeyi aynı asistan hazırladı. İnsan tarafından bağımsız etiketleme, gizli müşteri testi veya genel doğruluk ölçümü yok. Geliştirme kümesi **3 tarihsel görev × 10 kontrol**. Bunlar 30 bağımsız görev sayılmaz. Ayrı 8 holdout betiği, iç içe belge, kilit, tampon, tekrarlı kayıt, oturum, sayısal tip, çakışma ve Unicode seçicilerini sınar. Holdout da aynı çalışmada hazırlanmıştır.

`score.py` sentetik broker olaylarını gerçek registry, ScenarioRunner, GateAPI ve RegressionComparator ile değerlendirir. Geçmiş PV-01/02 dosyalarını değiştirmez. İlk yardımcıdaki seçiciye dayalı karşılaştırma ikizinde boş value alanı eksikti. PV-01'in orijinal alanı geri kondu. Belge örneğinde seçilmemiş ek alan ham fark olarak kalır. Girdi ve davranış etiketleri değişmedi. Karşılaştırma ikizi kuraldan türetilir. Beklenti geçmiş koşudan öğrenilmez.

Ek kabul için Docker ve yerel runner erişimiyle `python benchmarks/pv03a2/managed.py` çalıştırın. Her görevde yeni yalıtılmış proje, kayıtlı sentetik araç, açık kural, test tarafından review ve approval, freeze, kaynak bağlı iki sürüm, iki gerçek Python worker koşusu ve özel karşılaştırma kullanılır. Araç yanıtı yerel schema mock'tur. Bu altı koşu gerçek tarayıcı, çoklu agent veya uzak yükleme kanıtı sağlamaz. [Docker regresyonu](../../tests/test_pv03a2_docker.py) ayrıca gerçek filesystem adaptörünü, V2 tekrar politikasını ve HTTP üzerinden özel karşılaştırmayı sınar. CI bu betiklerin tamamını çalıştırmaz.

## Sonuçların okunması

Pozitif sınıf kesin ihlal. Bilinen beklentide sonuçsuz kalan satırlar TP/FP/TN/FN paydası dışında ayrıca sayılır. Kanıt yetersizliği beklenen satırlar hata veya doğru davranış olarak etiketlenmez. Precision TP/(TP+FP), recall TP/(TP+FN), F1 2TP/(2TP+FP+FN). Eski sütun PV44 ve PV58 için özgün uzman kontrolleri, H11 ve holdout için ad sırası deneyi. H11'in tarihsel oracle'ı yalnız son duruma bakıyordu. Eski sütun doğrudan evaluator birleşimidir, eski gate yeniden yürütmesi değildir.

| Küme ve kontrol | TP | FP | TN | FN | Precision | Recall | F1 | Sonuçsuz | Bilinen etikette çekimser | Bilinmeyende geçti |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Geliştirme, eski | 8 | 3 | 3 | 4 | %72,73 | %66,67 | %69,57 | 6 | 3 | 1 |
| Geliştirme, yeni | 15 | 0 | 6 | 0 | %100 | %100 | %100 | 9 | 0 | 0 |
| Holdout, eski | 2 | 0 | 3 | 2 | %100 | %50 | %66,67 | 0 | 0 | 1 |
| Holdout, yeni | 4 | 0 | 3 | 0 | %100 | %100 | %100 | 1 | 0 | 0 |

Yeni kuralda 28/38 yeterli, 10/38 yetersiz kanıt. Dokuz geliştirme ve bir holdout satırında davranış bilinmiyor. Kesilmiş kayıt deneyi bildirilen çağrı sayısını korur. Eksik kayıt deneyinde evaluator'a ledger verilmez, karşılaştırmada alanın yokluğu da korunur. Tamamlandığı doğrulanan boş ledger ayrı vakadır.

- Tek koşu kapısında yanlış ALLOW ve yanlış BLOCK yok. Sonuçsuzlar BLOCK ve davranış unknown.
- Karşılaştırma kapısında yanlış ALLOW yok. **PV44.unrelated, PV58.unrelated, H11.unrelated** yanlış BLOCK. Yeni araç sıra kapsamının dışında, mevcut genel karşılaştırma ise yeni çağrıyı engelliyor. Bu üçü observed_difference. Kanıt eksiğindeki sayım farkları ham sinyal olarak kalabilir. `regression_detected` tek başına doğrulanmış davranış kusuru sayılmaz.
- 19 ihlal ve 9 doğru örnekteki ayrım yalnız verilen açık sözleşme için geçerlidir. Her adım için araç, seçici ve değer sağlandı. Kullanıcı süresi ve gereksinim keşif doğruluğu ölçülmedi.
