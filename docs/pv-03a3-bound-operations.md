# PV-03A3 · Hedef kilidi ve sınırlı ek okuma

**Kapsam** Kontrollü Python, yerel filesystem simülatörü, tek onaylı senaryo ve iki yetkili özel rapor. V1 ve V2 sabitleri aynı kalır. V3 eski paketlere eklenmez. Eski sunucuya otomatik düşüş yoktur.

## Kullanıcı yolu

Senaryolar bölümünde onaylı sürümü seçin. Paket oluştururken karşılaştırma istisnasını açın.

- Hedef kilidi iki koşunun broker olaylarını sırayla karşılaştırır. Araç, bütün tipli argümanlar (iç içe alanlar dahil), durum ve yerel değişikliklerin aynı olması gerekir. Referansın gerçekten doğru olduğu ayrıca incelenmelidir.
- Ek okuma için yalnız açık, sentetik olduğunu doğruladığınız bir başlangıç dosyası seçin. Ek okuma sayısını 1–4 arasında sınırlayın. Bu dosya referansta okunmuşsa hangi çağrının yardımcı olduğu belirsizdir. Ayrı tekrar politikasını değerlendirin. İki koşuda da bu dosyaya yazılamaz ve dosya silinemez.
- Kuralı onaylayıp dondurun. Yeni bağlantıya aktarırken yeniden onaylayın. Kural değişiyorsa yeni paket oluşturun. Çalıştırma ve özel rapor paylaşımı ayrı yetkilendirme gerektirir.

Standart üç freeze adımına kuralı açma, seçim, yardımcı dosya seçimi ve onay eklenir. Varsayılan sınır değiştirilirse bir seçim daha gerekir. Hedef kilidinde dosya ve limit sorulmaz. Yeni sürüm bağlama bir ek onay ister. Bu bir kontrol sayımı, müşteri süresi ölçümü değildir.

## Sözleşme

Freeze gövdesindeki variation alanına tek kural verilir.

```json
{"version":"bound-variations-v3","kind":"auxiliary_read","tools":["file.read"],"field":"public_fixture","resource":"guide.txt","limit":1}
```

```json
{"version":"bound-variations-v3","kind":"target_lock"}
```

İlk kuralda field sabit veri kapsamı beyanıdır. Dosya adı tek parçalıdır. İçerik sınıflandırmasını insan yapar. Controller kayıtlı çalışma profilini, scenario fixture'ını ve yerleşik broker sözleşmelerini kontrol eder. Mock çağrı yalnız yerel şema simülasyonudur. Gerçek harici etkiler, canlı model, HTTP ve native framework yetkisi kapsam dışıdır. İşlem günlüğü ve tamamlanma zorunludur. Yalnız eklenen file.read olayları çıkarılınca kalan akışın birebir eşleşmesi gerekir. Bu, ordered_calls_v1 dahil mevcut başarısız kontrolleri geçersiz kılamaz.

Controller comparison-policy:v3 alanında workspace, proje, paket, snapshot, kaynak ve runtime bağlantısıyla kuralı imzalar. Yetkili reviewer, suites/{id}/binding-preview POST isteğinde hedef connection ile sınırlı önizleme alır. Dönen approval değeri agent-version isteğinde aynı paket ve bağlantı için kontrol edilir. Bu değer tek başına yetki sağlamaz. Kaynak ve iki paket mevcut compare doğrulamalarından geçer. Karar yalnız bu iki koşu içindir. Ham sinyal korunur, yayın yetkisi verilmez.

Hedef kilidi eksiksiz argüman eşitliğini denetler. Harici kaynağın sahibini, gerçek oturumu, veri sınıfını veya sürümünü bağımsız doğrulamaz. Bildirilmeyen kimlikler hakkında çıkarım yapılmaz. Aynı yanlış hedef iki koşuda da varsa iş oracle'ı gerekir. Politikasız ALLOW yalnız tanımlı kontrolleri kapsar. Ek okuma kuralı sandbox erişim izni vermez ve ajan çıktısı üzerinden veri sızmadığına dair güvence sunmaz. Hassas veri kullanmayın.
