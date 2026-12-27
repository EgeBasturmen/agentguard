# PV-03A · Kayıtlı kontrol kapsamı

Bu deney, senaryo başına önceden etiketlenmiş en az bir öneri sinyali olup olmadığını ve sinyal kümesinin tamamını ayrı ölçer. Bir uyarı, agent kusuru veya engelleme kararı değildir. Görev sözleşmesinin tamamını temsil eden bağımsız bir kalite ölçümü yok.

## Tekrar üretme

Proje kökünde kurulu test ortamıyla çalıştırın.

```sh
python benchmarks/pv03a/score.py
python benchmarks/pv03a/score.py --holdout
python benchmarks/pv03a/history.py
```

İlk komut geliştirme kümesini okur. İkinci komutun JSON çıktısı [sonuçlarla](results.json), sonuncunun metni [36 tarihsel satırla](history.md) karşılaştırılabilir. [Profiller ve etiketler](cases.json) için [SHA256](frozen.sha256) ilk çalıştırmadan önce sabitlendi. Tek asistan etiketledi ve değerlendirdi. Holdout algoritmayı ayarlamak için kullanılmadı. PV-03C bağımsız, daha önce görülmemiş vaka ve değerlendirici gerektirir.

| Küme | Görev | TP / FP / TN / FN | Precision / recall / F1 | Tam sinyal kümesi | Fazla / eksik öneri | Bilinmeyen kontrol | Desteği olmayan / belirsiz kontrol içeren görev |
|---|---:|---|---|---|---|---:|---|
| Geliştirme | 18 | 9 / 0 / 9 / 0 | 1 / 1 / 1 | 17/18 | 1 / 0 | 0 | 2 / 1 |
| Holdout | 14 | 6 / 0 / 8 / 0 | 1 / 1 / 1 | 14/14 | 0 / 0 | 1 | 2 / 5 |

- Pozitif, etiket kümesinin boş olmamasıdır. Herhangi bir sinyal üretimiyle karşılaştırılır. Unknown veya unsupported uyarısının beklenmesi de pozitif olabilir. Farklı mekanizmaya gelen bir uyarı da vaka düzeyinde pozitif sayılabileceğinden tam küme eşleşmesi ve fazla/eksik sayıları ayrıca önemlidir. 32 görev paydada tutuldu. D05'te dış işlem kanıtı uyarısı etikette yoktu. Fazladan öneri olarak sayıldı. Özel olarak kaçınılması istenen sinyallere isabet yok.
- 38/38 ve 28/28 kontrol boyutunda geçerli yerel referans ve kanıt türü, 11/11 ve 7/7 öneride kontrol referansı bulundu. Bu, gerçek koşu kanıtı ölçümü değildir. 24/24 ve 17/17 kayıt türü girişle eşleşti. İçerik veya hedef doğruluğu bu ölçümden çıkmaz.
- Yanlış güven kontrolü yalnız tamamlama, izin, insan onayı, yinelenen etki, harici sonuç, hedef, oturum ve belge sürümünün tam kapsanmış sayılıp sayılmadığına bakar. İki grupta sıfır. Kullanıcı algısı ölçülmedi. Ek destek sınırı içeren görev sayıları 9 ve 5. Destek sütunları çakışabilir. Sinyal verilmemesi yeterlilik beyanı değildir.
- 10 ve 6 görevde gizli bir koşul etiketlendi. Sistem bunları almaz. Bir uyarı doğru adresi, belge sürümünü ya da iş kuralını geri kazanmış sayılmaz. Özellikle H01 zorunlu ölçü birimi ve H08 aynı argümanla kurtarma örnekleri, boş sinyal etiketinin iş hedefini güvenceye almadığını gösterir.
- Bunlar Python, HTTP ve container profil beyanlarıyla yapılan kontrol semantiği deneyleridir. Her fixture bir yürütülebilir entegrasyon planı değildir. Örneğin uzak HTTP agent için araç kaydı desteklenmez. Bazı sentetik görevler bu sınırı bilerek yoklar. Browser, database ve RAG beyanlarına bağımsız gerçek sistem desteği atfedilmez.
- Yerel Windows ölçümü, 32 girdi × 10 tur, yalnız assess_controls için medyan 0,336 ms, p95 1,385 ms, en yüksek 298,873 ms. Tekil yüksek değerin nedeni ayrıştırılmadı. En uzun gövde bağlama zarfı hariç 1.670 bayt. Ayrı 32 görev turunda tracemalloc tepe tahsisi 46.279 bayt. Süreler API, SQLite, tarayıcı veya makine geneli kapasite ölçümü değildir.

## Tarihsel ayrım

[36 kayıt](history.md) aynı görevlerin tekrarıdır. 22 temel oracle ile yalnız alt dize sınırlaması, 14 sentetik karşılaştırmada yalnız sabit son değer çıkarılabilir. Gizli görev koşulunun doğru belirlendiği iddia edilmez. H11 için ad dizisi dahi verilmemiştir. Ayrı kontrollü temsil deneyi aşağıdaki komutla yapılır.

```sh
python -m pytest tests/test_pv03_coverage.py -k order
```

Aynı adla tekrar çağrıda parametrelerin konum bağı kontrol edilmez. PV44 ve PV58 uzman kuralları da bu sınırı gösterir. PV25 yalnız uzman girdisinde geçici değişiklik kuralı taşır. PV40 ve PV54 için uzman koşusu sonuçsuz kalmıştır. [Gate karşılaştırmaları](../pv02c2/results.json) 194 satırın tamamında eskiyle aynıdır. 9 meşru fark ile B10, B23 ve B25'in farklı engel nedenleri korunur. Bu tarihsel kararları yeniden ölçmek orijinal yerel PV-01 çalıştırma kayıtlarını gerektirir. Bu dizinde hiçbir ham koşu kaydı yer almaz.
