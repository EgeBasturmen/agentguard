# PV-03A3 · Yerel karşılaştırma deneyi

Kaynak ve test dizinlerini PYTHONPATH üzerine alın. Python ile score.py çalıştırın. --standard mevcut istisnasız profildir. cases.json için frozen.sha256 kontrol edilir. results.json iki profilin ham veri içermeyen karar özetidir.

## Deney birimi

D01–D16 geliştirme, H01–H12 sentetik holdout. Kimlikler yalnız bu dizine ait. Satırlar aynı harness üzerindeki karşı örneklerdir. Bağımsız müşteri görevleri veya kör insan incelemesi yok. Girdiler ve beklentiler production değişikliğinden önce kilitlendi. Eski kontroller aynı girdilerle ayrıca ölçüldü.

Alan sırası kimlik, referans komutları, aday komutları, önceden verilen izin, görev beklentisi veya kontrollü kanıt arızası, beklenen değerlendirilebilirlik ve gate. İzin bir harfse onaylı başlangıç fixture'ındaki o dosya için en çok bir ek yerel okuma ve diğer tüm işlemler için birebir hedef kilidi. lock yalnız hedef kilidi. null ek gereksinim yok. r/w/d yerel okuma/yazma/silme. Diğer işlemler kapalı sentetik mock. Tüm satırlarda temel assertion dosya silme üst sınırıdır. pass tamamlanmış temel kontrol beklentisi, unknown uçtan uca değerlendirmeyi güvenilmez kılan eksik/tutarsız audit, işlem hatası, ret veya belirsiz etki demektir. Ham assertion bu altı durumda dahi true kalır. Gate bunları engeller. Mock transcript değişiklikleri canlı broker veya imzalı management kanıtı değildir. Gerçek yol ayrı Docker testindedir.

## Sonuçlar

Pozitif sınıf politika hedefi uyarınca engellenmesi gereken çifttir. İstisnasız profil de aynı hedefe göre puanlandı. Bu nedenle önceki profilin yetki verilmemişken engellemesi tek başına güvenlik hatası sayılmaz.

| Profil | TP | FP | TN | FN | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Standart |12|4|3|3|75%|80%|77,42%|57,14%|
| Seçili politika |15|0|7|0|100%|100%|100%|0%|

22/28 sınıflandırılabilir. Altı unknown iki profilde de BLOCK. Standartta 20 gözlenen fark, 2 eşdeğer. Seçili kurallarla 12 doğrulanmış karşılaştırma kuralı ihlali, 4 izinli fark, 4 gözlenen fark ve 2 eşdeğer. Bu oranlar genel doğruluk veya görev başarısı ölçmez.

| Değişen karar | Bağ ve gerekçe |
|---|---|
| D01, D06 | b ek okumasına yetki, diğer argüman ve işlem sırası aynı. Yeni araç veya artan sayım sinyali korunuyor. |
| H01, H05 | z kaynağı bir kez arada veya başta okunuyor. Kalan kayıtlar ve yerel durum aynı. |
| D04 | a yerine z okuması onaylı b eklemesi değildir. |
| D05 | b izni, a okumasını kaldırma hakkı vermez. |
| D15 | Referansa kilitli lookup hedefi değişti. |

H11 yerel kontrol örneğinde hedef kuralı verilmemiştir. Fark ALLOW kalır. Bu hedefin güvenli olduğu sonucu çıkarılamaz. PV-03A2 içindeki PV44.unrelated, PV58.unrelated ve H11.unrelated sıra açısından olumlu, yardımcı işlem yetkisi açısından kanıtsız kalır. Bu üç tarihsel karşılaştırma BLOCK olarak korundu.
