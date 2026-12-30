# PV-03B · Kararı okuma ve sınırlar

Koşuyu seçin. Üstteki ALLOW veya BLOCK mevcut kapıdan gelir. Çalıştırıcı kaydı, kontrol, temizlik ve görev kapsamı ayrı gösterilir. “Kanıt referansları” ve çağrı ayrıntıları aynı senaryo içindeki kaydı gösterir. Numaralar 1’den başlar. Kaynak veya yetki belirsizse otomatik tekrar yapılmaz. Kıyas için iki özel raporu paylaşma onayı ayrıca gerekir.

[Ortak sunum](../../src/agentguard/reporting/diagnosis.py) yalnız kayıtları okur. diagnosis-v1 bir karar, imza veya yeni kanıt değildir. Eksik bilgi nötr kalır. Sonuç şeması değişmez. İlk hata ana kayıtta, devamı sıralı hata izindedir. Sunum en çok sekiz hata, taşma bildirimi ve ayrı temizlik durumunu gösterir. Eski kayıtlarda eksik sıra geri kurulamaz. Denetim dizisinde koşullu adım ile gerçek çağrı sırası ayrı gösterilir. Bir kontrol kimliği bağlanamazsa o kontrolün sonucu belirsiz kalır. Kontrol kapsamı, görevde hiç belirtilmemiş kuralları keşfetmez.

Yönetim ekranı maskelenmiş görünümdür. Yerel CLI, bağımsız HTML ve kanonik JSON özel geliştirici çıktılarıdır. Bunları herkese açık olarak paylaşmayın. Birincil hatayı açıklamak için sağlayıcı metni, kullanıcı yolu veya parametre iletilmez. Çalıştırıcı ve müşteri gözlemi bağımsız doğrulama değildir.

## Ölçüm

Depo kökünde src ve tests Python arama yolundayken `python benchmarks/pv03b/score.py --history` çalıştırın. [Sabit etiketler](cases.json) sırasıyla kod, kategori, beklenen kayıt yolu, varsa beklenen adım ve çağrı numarasıdır. [Özet](frozen.sha256) uygulamadan önce sabitlendi. 28 yapısal örneğin altısında işlem konumu vardır. Diğerlerinde çekimserlik beklenir. Aynı hazırlayıcı tarafından yazılan örnekler bağımsız değerlendirme değildir. Önerinin varlığı ve işaretli gizli değerlerin yansımaması sınanır. Metin kalitesini, genel veri kaybı önlemesini veya kullanıcı başarısını ölçmez.

Geçmiş kipinde 194 karşılaştırma girdisi (yedisinde karşılaştırılabilir çift yok), 38 sıra ve 28 bağlı politika örneği kullanılır. H24, H27, B27 tekrarları bağımsız vaka değildir. 36 yanlış izin ve dokuz meşru engel açık kalır. PV40/PV54 için işlemin zorunluluğu bilinmiyor. PV25 için geçici değişiklik gözlemi tek başına yasak anlamına gelmiyor. PV44, PV58 ve H11 ek çağrı örneklerinde sıra kontrolünün geçmesi ek aracın yetkisini kanıtlamaz. Eski puanlar ve etiketler korunur. Bu tekrarlar yeni ajan çalıştırması değildir. PV-03C verisi kullanılmaz.

## Karar ve konum okuma

Senaryo kontrolleri yalnız karşılığı bulunan sonuçlardan okunur. Yeni başarısız kontrol sayısının sıfır olması bu kontrollerin geçtiğini göstermez. Karşılaştırma politikası, kanıt ve kapı ayrı alanlardır. Raporun teslim edilmesi, çalıştırmanın tamamlanması veya temizlik sonucu birbirinin yerine geçmez. Sadece metin parçası aranan bir yanıtta görev tamamlama ayrıca doğrulanmalıdır.

Aşağıdaki sınıflar [sabit örneklerin yarattığı girdiler](score.py) içindir. Altı etiketli konum korunur. Kalan 22 örnek için tek birincil gerekçe kullanılır.

| Neden | Adet | Örnekler ve sınır |
|---|---:|---|
| Tek bir çağrıya indirgenemez | 9 | `unsupported_profile`, `cleanup`, `incompatible`, `stale`, `partial`, `equivalent`, `missing_evidence`, `timeout`, `new_state_mutation`. Ortam, paket, sürüm bağı, kanıt durumu, genel süre veya net durum farkı tek bir çağrı belirtmez. |
| Gerekli kayıt yok | 9 | `incomplete_audit`, `new_tool_call`, `tool_call_count_changed`, `variation_rejected`, `target_lock`, `tool_deadline`, `allowed_variation`, `failed_check`, `unknown`. Kayıtlar bir aracı veya iki akışın ilk ayrışmasını belirlemeye yetmez. |
| Güvenli bağ kurulamıyor | 4 | `missing_call`, `extra_call`, `audit_conflict`, `audit_limit`. Sıra numaraları olsa bile adet farkı, çelişki veya doğrulama sınırı belirli bir adımı kanıtlamaz. |
| Güvenilir konum var, sunum kullanmıyor | 0 | Bu 22 girdide ek doğrulanmış konum yok. |
| Yalnız gizlilik nedeniyle gösterilemiyor | 0 | İsim veya hedefi saklamak doğrulanmış sıra numarasını gizlemeyi gerektirmiyor. |

Daha zengin, bağlı örnekler ayrıca sınanır. Sıra kontrolünde adım ve çağrı farklıdır. Aynı koşulu birden fazla adım karşılıyorsa tek eşleşme atanmaz. Hedef kilidinde veya ek okumada iki doğrulanmış akışın ilk farkı gösterilebilir. Bu konum, tekrar sınırını aşan çağrı veya hatanın kök nedeni olarak yorumlanmaz. Rapor içindeki kapsam bağlantısı yalnız yerel ayrıntıları açar. Yeni çalıştırma, paylaşım veya onay başlatmaz.
