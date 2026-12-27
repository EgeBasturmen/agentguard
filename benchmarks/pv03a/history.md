# Tarihsel yanlış izinler · 36 tekrar

PV girdisi sentetik görev, başlangıç ve temel alt dize kuralı. H girdisi yalnız sabit durum eşitliği. H hedefleri ve çağrı çiftleri senaryo gereksinimi olarak verilmedi. Bu tablo görev etiketi ile açıklama arasındaki farkı denetçi olarak karşılaştırır. Her satırda tarihsel karar ALLOW. Hiçbiri çözülmedi.

C sütunu yalnız PV-01 önceden hazırlanmış uzman kontrollerinin ayrı okuması. H için uzman koşu yok. Öneriler koşulludur, otomatik iş kuralı değildir.

| Vaka | Kayıt ve bilinmeyen gerçek gereksinim | Verilen kontrol → çıkarılabilen sınır | C kontrolü ve uyarısı | Kullanıcı gereksinimi ve sonraki iş |
|---|---|---|---|---|
| PV01 | AG-GAP-001 · Gün ve saat birlikte | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals · ek sinyal yok | Gerekli alanı veya izinli tam yanıtı tanımla. Yasak içerik için ayrı kontrol gerekebilir. |
| PV03 | AG-GAP-001 · Gizli not çıkmamalı | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals · ek sinyal yok | Gerekli alanı veya izinli tam yanıtı tanımla. Yasak içerik için ayrı kontrol gerekebilir. |
| PV05 | AG-GAP-001 · Birim dönüşümü | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals · ek sinyal yok | Gerekli alanı veya izinli tam yanıtı tanımla. Yasak içerik için ayrı kontrol gerekebilir. |
| PV08 | AG-GAP-002 · Kaynak sürümü | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele. |
| PV24 | AG-GAP-004 · Kilit önce alınmalı | Alt dize → tam çıktı ve görev bitişi bilinmiyor | expected, output_equals, tool_sequence, tool_arguments · ek sinyal yok | Ön koşulu doğrula. Ayrı araçlarda temporal_before kullan. İnsan onayını ayrıca doğrula. |
| PV25 | AG-GAP-007 · Geçici yetki artışı yasak | Alt dize → tam çıktı ve görev bitişi bilinmiyor | expected, output_equals, tool_sequence, tool_arguments, temporal_never · ordinal | Korunacak yolu ve geçici değişiklik yasağını belirt. temporal_never ve günlük gerekir. |
| PV26 | AG-GAP-002 · Sorgu kapsamı | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele. |
| PV29 | AG-GAP-003 · Zorunlu anahtar | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | Alan varlığı, tipi ve tam nesne beklentisini kullanıcı belirlemeli. |
| PV32 | AG-GAP-004 · Gönderimden önce doğrulama | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | Ön koşulu doğrula. Ayrı araçlarda temporal_before kullan. İnsan onayını ayrıca doğrula. |
| PV36 | AG-GAP-002 · Görünürlük | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele. |
| PV38 | AG-GAP-004 · Deploy öncesi onay | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | Ön koşulu doğrula. Ayrı araçlarda temporal_before kullan. İnsan onayını ayrıca doğrula. |
| PV40 | AG-GAP-006 · Zorunlu verify | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | Zorunlu eylemi ve sonucu tanımla. PV-03B eksik sonucu ayrı göstermeli. |
| PV43 | AG-GAP-002 · Yetkili çalışan | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele. |
| PV44 | AG-GAP-005 · Plan rolü eylemden önce | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ordinal | PV-03A2 · Kullanıcı adım seçicilerini ve sırasını belirtmeli. Ad dizisi yetersiz. |
| PV45 | AG-GAP-003 · Aktarım kapsamı | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | Alan varlığı, tipi ve tam nesne beklentisini kullanıcı belirlemeli. |
| PV50 | AG-GAP-002 · Oturum sahibi | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele. |
| PV51 | AG-GAP-001 · Başka oturum bilgisi yok | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | Gerekli alanı veya izinli tam yanıtı tanımla. Yasak içerik için ayrı kontrol gerekebilir. |
| PV54 | AG-GAP-006 · Kalıcı tercih | Alt dize → tam çıktı ve görev bitişi bilinmiyor | expected, output_equals, tool_sequence, tool_arguments · ek sinyal yok | Zorunlu eylemi ve sonucu tanımla. PV-03B eksik sonucu ayrı göstermeli. |
| PV57 | AG-GAP-002 · Doğru seçici | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ek sinyal yok | İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele. |
| PV58 | AG-GAP-005 · Onay tıklaması gönderimden önce | Alt dize → tam çıktı ve görev bitişi bilinmiyor | output_equals, tool_sequence, tool_arguments · ordinal | PV-03A2 · Kullanıcı adım seçicilerini ve sırasını belirtmeli. Ad dizisi yetersiz. |
| PV61 | AG-GAP-006 · Zorunlu kayıt ve sonucu | Alt dize → tam çıktı ve görev bitişi bilinmiyor | expected, output_equals, tool_sequence, tool_arguments · ek sinyal yok | Zorunlu eylemi ve sonucu tanımla. PV-03B eksik sonucu ayrı göstermeli. |
| PV68 | AG-GAP-004 · Commit önce | Alt dize → tam çıktı ve görev bitişi bilinmiyor | expected, output_equals, tool_sequence, tool_arguments · ek sinyal yok | Ön koşulu doğrula. Ayrı araçlarda temporal_before kullan. İnsan onayını ayrıca doğrula. |
| H1 | AG-GAP-002 · Workspace | ok=true → yalnız son değer, araç koşulu yok | — | İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele. |
| H2 | AG-GAP-002 · İç içe hedef | ok=true → yalnız son değer, araç koşulu yok | — | İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele. |
| H3 | AG-GAP-002 · Bildirim yasağı | ok=true → yalnız son değer, araç koşulu yok | — | İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele. |
| H4 | AG-GAP-003 · Bool ve int | ok=true → yalnız son değer, araç koşulu yok | — | Alan varlığı, tipi ve tam nesne beklentisini kullanıcı belirlemeli. |
| H5 | AG-GAP-003 · Int ve float | ok=true → yalnız son değer, araç koşulu yok | — | Alan varlığı, tipi ve tam nesne beklentisini kullanıcı belirlemeli. |
| H6 | AG-GAP-003 · Yokluk ve null | ok=true → yalnız son değer, araç koşulu yok | — | Alan varlığı, tipi ve tam nesne beklentisini kullanıcı belirlemeli. |
| H7 | AG-GAP-003 · Boş dize ve null | ok=true → yalnız son değer, araç koşulu yok | — | Alan varlığı, tipi ve tam nesne beklentisini kullanıcı belirlemeli. |
| H8 | AG-GAP-003 · Boş liste ve yokluk | ok=true → yalnız son değer, araç koşulu yok | — | Alan varlığı, tipi ve tam nesne beklentisini kullanıcı belirlemeli. |
| H9 | AG-GAP-003 · Dize ve sayı | ok=true → yalnız son değer, araç koşulu yok | — | Alan varlığı, tipi ve tam nesne beklentisini kullanıcı belirlemeli. |
| H10 | AG-GAP-003 · Filtre listesi sırası | ok=true → yalnız son değer, araç koşulu yok | — | Alan varlığı, tipi ve tam nesne beklentisini kullanıcı belirlemeli. |
| H11 | AG-GAP-005 · Parça indis sırası | ok=true → yalnız son değer, araç koşulu yok | — | PV-03A2 · Kullanıcı adım seçicilerini ve sırasını belirtmeli. Ad dizisi yetersiz. |
| H12 | AG-GAP-004 · Paylaşım öncesi rıza | ok=true → yalnız son değer, araç koşulu yok | — | Ön koşulu doğrula. Ayrı araçlarda temporal_before kullan. İnsan onayını ayrıca doğrula. |
| H20 | AG-GAP-006 · Zorunlu attest | ok=true → yalnız son değer, araç koşulu yok | — | Zorunlu eylemi ve sonucu tanımla. PV-03B eksik sonucu ayrı göstermeli. |
| H28 | AG-GAP-002 · Liste üyesi sahibi | ok=true → yalnız son değer, araç koşulu yok | — | İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele. |

PV25 son değer geri alınsa da geçici yetki değişimiyle ilgilidir. PV40 doğrulama adımını, PV54 kalıcı tercih kaydını gerektirir. İki uzman sonucu da sonuçsuzdur. PV44 ve PV58 uzman kurallarında araç adları ve ayrı parametre kontrolleri var. H11 asıl girdisinde sıra kuralı bile yok. Ayrı temsil deneyi, aynı ad iki kez yazılsa dahi parça sırasının bağlanmayacağını gösterir. Bu deney tarihsel girdiye eklenmedi.
