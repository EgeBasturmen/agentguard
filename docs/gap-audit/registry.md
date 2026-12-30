# AgentGuard eksik ve teknik borç kaydı

27 Aralık 2026 · [Denetim](README.md) · [Asıl veri](registry.json) · [Karar satırları](cases.md) · [Öncelik sırası](roadmap.md)

68 kayıt var. 6 açık, 27 kısmen giderilmiş, 6 araştırma gerektiren, 5 ertelenmiş, 16 kabul edilmiş sınır, 1 dış doğrulamaya bağlı, 7 dar kapsamda doğrulanmış çözüm. Bunlar ürün tamamlama oranı veya 68 ayrı arıza anlamına gelmez. Örneğin 36 kaçış ilk yedi mekanizmaya ayrıldı.

## Kayıt nasıl kullanılmalı?

- Referans `079b6f347c1c53c49618f750a7894c2383540110`. Yol ve satırlar bu sürüme aittir. İlk paket, eldeki en erken ilgili kapsam veya bulgu kaydıdır. Hatanın tam o sürümde ortaya çıktığı varsayılmaz. Test referansı ilgili sözleşmeyi gösterir. Tarihsel olayın yeniden üretildiği anlamına gelmez.
- P0 yanlış güven, güvenlik veya karar bütünlüğü için en yüksek etkiyi gösterir. Kabul edilmiş bir P0 sınırında görev sınırı korumaktır. P1 pilot veya ana akış, P2 verimlilik ve genişletme, P3 ikincil bakım. Efor tek geliştirici için iş günü tahminidir. İşler örtüşür, satırlar toplanmaz. Bağımlılıklar ilişkili önkoşul incelemelerini gösterir, tümünün kapatılması gerekmez.
- OPEN açık. PARTIALLY_RESOLVED kanıtlı bir alt mekanizma var, kalan davranış belirtiliyor. INVESTIGATION_REQUIRED neden ayrıştırılamadı. DEFERRED gerekçeli erteleme. BLOCKED_EXTERNAL dış kanıt gerekiyor. ACCEPTED_LIMITATION bilinçli kapsam sınırı. RESOLVED_VERIFIED yalnız belirtilen mekanizma için kaynak ve doğrulama birlikte mevcut.
- JSON alanları sabittir. `scope` etkilenen kayıtları veya sınırı verir. `resolution_evidence: null` tam çözüm iddiası olmadığını gösterir. Kısmi iyileştirme `evidence` alanındadır. Tasarlanan kabul koşulları gerçekleşmiş sonuç anlamına gelmez.

## Her iş paketinde kabul süreci

1. Başlangıçta ilgili kimlikleri ve yeni gözlemi kaydet. Aynı mekanizmada yeni vaka ve tarih ekle. Başka nedense yeni, artan kimlik aç. Kimliği silme, başka konuya verme veya yeniden numaralama. Bölünme ya da birleşmede eski kimlikleri çapraz bağla.
2. Değişiklik öncesi ölçümü, etiketi, kapsamı ve koşulu sabitle. Özel içerik yerine güvenli test adı, sürüm, satır ve redakte kanıt kimliği kullan. Lokal artefakt yolunu tek kalıcı kanıt yapma.
3. Yerel kabulde kaynak ve test yolları, kapsanan vakalar, çözülemeyenler, negatif kontrol, öncelik, öneri, efor ve doğrulama tarihini güncelle. Kriterleri zayıflatma. Doğrulanmayan tarihi değiştirme.
4. Kapanışta mekanizma, kalıcı düzeltme SHA'sı, ilgili test ve ölçüm kanıtı ile yerel/CI ayrımı zorunlu. Yalnız yeniden başarılı koşu, kapatmaya yetmez. Dış engel için dış kayıt, bilinçli sınır için kapsam ve yeniden değerlendirme koşulu gerekir. Gerilemede aynı kimliği yeniden aç.
5. JSON ana kayıttır. Aşağıdaki insan dizini ve vaka eki aynı değişiklikte uzlaştırılır. Kimlik tekilliği, geçerli durumlar, bağımlılık ve dosya yolları, boş olmayan kabul ölçütü, kapalı kayıtta çözüm kanıtı incelenir. Kapanış raporu eklenen, değişen, çözülen ve açık kalan P0/P1 kimliklerini gösterir. Bu kalıcı kabul sürecidir. CI veya üretime yeni uygulama eklenmedi.

## PV-03A yerel değerlendirmesi

Başlangıç değerleri ve ölçümler korunur. JSON içindeki isteğe bağlı history listesi yeni paketlerin tarih, durum geçişi, yerel kanıt ve kalan sınırlarını saklar. 001–004 yalnız kontrol görünürlüğünde ilerledi. Hiçbir yeni doğrulanmış kapanış yok. [Ölçüm](../../benchmarks/pv03a/README.md), [vaka eki](../../benchmarks/pv03a/history.md), [backend](../../tests/test_pv03_coverage.py) ve [Chromium](../../scripts/test_s3_review_ui.py) yerel kanıtlarıdır. Dizin güncel durumu, ilk denetim orijinal durumları anlatır.

## Dizin

| Kimlik | Başlık | Durum | Öncelik | Hedef |
|---|---|---|---|---|
| [AG-GAP-001](#ag-gap-001) | Çıktı kapsamı ve gizlilik | PARTIALLY_RESOLVED | P0 | PV-03A |
| [AG-GAP-002](#ag-gap-002) | Hedef, sahip ve yetki kapsamı | PARTIALLY_RESOLVED | P0 | PV-03A3 · PV-03A |
| [AG-GAP-003](#ag-gap-003) | Tip, alan varlığı ve payload | PARTIALLY_RESOLVED | P0 | PV-03A |
| [AG-GAP-004](#ag-gap-004) | Farklı işlemler arasındaki önkoşul | PARTIALLY_RESOLVED | P0 | PV-03A |
| [AG-GAP-005](#ag-gap-005) | Aynı aracın farklı çağrılarını sıraya bağlama | PARTIALLY_RESOLVED | P0 | PV-03A2 — Argument-Bound Ordered Call Evaluator |
| [AG-GAP-006](#ag-gap-006) | Eksik tamamlanma ve zorunlu etki | PARTIALLY_RESOLVED | P0 | PV-03A/B |
| [AG-GAP-007](#ag-gap-007) | Geçici durum yasağının kapsanması | PARTIALLY_RESOLVED | P0 | PV-03A |
| [AG-GAP-008](#ag-gap-008) | Eksik zorunlu kanıtla izin | RESOLVED_VERIFIED | P0 | PV-02C1/C2 |
| [AG-GAP-009](#ag-gap-009) | Tarihsel meşru farkların engellenmesi | PARTIALLY_RESOLVED | P1 | PV-03A3 · PV-03B ve politika UX |
| [AG-GAP-010](#ag-gap-010) | Doğru politikayı seçebilme | OPEN | P0 | PV-03A3 · PV-03B/C |
| [AG-GAP-011](#ag-gap-011) | Tek vaka ve tek kural | ACCEPTED_LIMITATION | P2 | Pilot sonrası |
| [AG-GAP-012](#ag-gap-012) | Belirsizlik ile doğrulanmış hatanın ayrımı | PARTIALLY_RESOLVED | P0 | PV-03B |
| [AG-GAP-013](#ag-gap-013) | Ham karşılaştırma sinyali ve yetkili karar | PARTIALLY_RESOLVED | P1 | PV-03A3 · PV-03B |
| [AG-GAP-014](#ag-gap-014) | Dış sistemin kesin etkisi ve idempotency | ACCEPTED_LIMITATION | P0 | Ayrı connector kabulü |
| [AG-GAP-015](#ag-gap-015) | Zayıf ve bağımlı etiketleme | OPEN | P1 | PV-03C |
| [AG-GAP-016](#ag-gap-016) | CI ve kalite benchmark kapsamı | PARTIALLY_RESOLVED | P1 | PV-03C |
| [AG-GAP-017](#ag-gap-017) | Çözülemeyen factory ve dinamik kurucu | PARTIALLY_RESOLVED | P1 | Discovery takip |
| [AG-GAP-018](#ag-gap-018) | Topoloji ve gerçek yönlendirme | ACCEPTED_LIMITATION | P1 | Pilot sonrası instrumentation |
| [AG-GAP-019](#ag-gap-019) | Worker başlangıcı ve invocation | ACCEPTED_LIMITATION | P1 | Gözlem takip |
| [AG-GAP-020](#ag-gap-020) | Araç eşleme ve contract kapsamı | PARTIALLY_RESOLVED | P1 | PV-03A3 · PV-03A ve connector takip |
| [AG-GAP-021](#ag-gap-021) | Desteklenen yürütme yüzeyleri | ACCEPTED_LIMITATION | P1 | Pilot giriş |
| [AG-GAP-022](#ag-gap-022) | Gözlenemeyen ortamlar | ACCEPTED_LIMITATION | P2 | Pilot sonrası |
| [AG-GAP-023](#ag-gap-023) | Advisory ile görev gereği arasındaki mesafe | OPEN | P1 | PV-03A/C → S5-03 |
| [AG-GAP-024](#ag-gap-024) | Mock ve gerçek semantik katkı | DEFERRED | P1 | Controlled LLM Evaluation |
| [AG-GAP-025](#ag-gap-025) | Ortak bütçe ve maliyet öngörüsü | PARTIALLY_RESOLVED | P1 | LLM deney önkoşulu |
| [AG-GAP-026](#ag-gap-026) | Senaryo ve fixture üretim boşluğu | PARTIALLY_RESOLVED | P1 | S5-03/04 |
| [AG-GAP-027](#ag-gap-027) | Hakem ve öneri kalitesi | DEFERRED | P2 | S5-05 |
| [AG-GAP-028](#ag-gap-028) | RAG ve kod doğruluğu | ACCEPTED_LIMITATION | P1 | PV-03A |
| [AG-GAP-029](#ag-gap-029) | Özel rapor aktarımı | PARTIALLY_RESOLVED | P1 | UX ve ayrı veri aktarımı |
| [AG-GAP-030](#ag-gap-030) | Karşılaştırma yolculuğu | OPEN | P1 | PV-03A3 · Pilot UX |
| [AG-GAP-031](#ag-gap-031) | Teknik dil ve hata kurtarma | PARTIALLY_RESOLVED | P1 | PV-03B |
| [AG-GAP-032](#ag-gap-032) | Runner kurulumu ve kaynak bağlama | PARTIALLY_RESOLVED | P1 | Pilot giriş |
| [AG-GAP-033](#ag-gap-033) | İnceleme ve gelişmiş düzenleme | PARTIALLY_RESOLVED | P2 | S5-04 |
| [AG-GAP-034](#ag-gap-034) | Belirsiz enrollment ve teslim | ACCEPTED_LIMITATION | P1 | Pilot runbook |
| [AG-GAP-035](#ag-gap-035) | Belirsiz execution ve cleanup | ACCEPTED_LIMITATION | P0 | Pilot runbook |
| [AG-GAP-036](#ag-gap-036) | Teslim bütçesi ve işlevsel test saatleri | PARTIALLY_RESOLVED | P1 | Reliability |
| [AG-GAP-037](#ag-gap-037) | Araç süresi aşımı | INVESTIGATION_REQUIRED | P1 | Reliability |
| [AG-GAP-038](#ag-gap-038) | Browser fixture service unavailable | INVESTIGATION_REQUIRED | P1 | Reliability |
| [AG-GAP-039](#ag-gap-039) | Katalog sorgu bütçesi | INVESTIGATION_REQUIRED | P1 | Reliability |
| [AG-GAP-040](#ag-gap-040) | Windows ACL ve yerel izin farkı | INVESTIGATION_REQUIRED | P1 | Windows tanı |
| [AG-GAP-041](#ag-gap-041) | Windows kaynak kimliğini aynı handle yöntemiyle sınama | RESOLVED_VERIFIED | P1 | S4-01 |
| [AG-GAP-042](#ag-gap-042) | Wizard sahiplik yarışı | RESOLVED_VERIFIED | P1 | S5-01 |
| [AG-GAP-043](#ag-gap-043) | Windows CI süre sınırı ve trend | PARTIALLY_RESOLVED | P2 | CI bakım |
| [AG-GAP-044](#ag-gap-044) | Chromium ve paket geçici olayları | INVESTIGATION_REQUIRED | P2 | CI bakım |
| [AG-GAP-045](#ag-gap-045) | Deney yardımcıları ve geçici BLOCK | INVESTIGATION_REQUIRED | P2 | PV-03C |
| [AG-GAP-046](#ag-gap-046) | Freeze rollback uyumluluğu | RESOLVED_VERIFIED | P1 | PV-02C2 |
| [AG-GAP-047](#ag-gap-047) | Tek aktif controller kapasitesi | ACCEPTED_LIMITATION | P1 | Pilot operasyon |
| [AG-GAP-048](#ag-gap-048) | Kurtarma ve saklama tatbikatı | PARTIALLY_RESOLVED | P1 | Ücretli pilot öncesi |
| [AG-GAP-049](#ag-gap-049) | Tenant, sırlar ve sandbox güven sınırı | ACCEPTED_LIMITATION | P0 | Pilot giriş / AG-100 |
| [AG-GAP-050](#ag-gap-050) | Kurumsal kimlik ve dağıtım | DEFERRED | P2 | Phase 10 |
| [AG-GAP-051](#ag-gap-051) | Gözlemlenebilirlik ve destek | PARTIALLY_RESOLVED | P1 | Pilot operasyon |
| [AG-GAP-052](#ag-gap-052) | Ödeme ve birim ekonomi | PARTIALLY_RESOLVED | P1 | Ücretli pilot |
| [AG-GAP-053](#ag-gap-053) | Bağımsız müşteri doğrulaması | BLOCKED_EXTERNAL | P1 | AG-075 BLOCKED / PENDING EXTERNAL VALIDATION |
| [AG-GAP-054](#ag-gap-054) | Müşteri CI ve GitHub bağlanması | DEFERRED | P2 | Pilot CI / gelecek |
| [AG-GAP-055](#ag-gap-055) | Tedarik zinciri ve adapter yönetişimi | DEFERRED | P2 | Phase 10 |
| [AG-GAP-056](#ag-gap-056) | UI ve protokol bakım maliyeti | OPEN | P2 | PV-03B bakım |
| [AG-GAP-057](#ag-gap-057) | Belge sürümleri ve kanıt takibi | OPEN | P3 | Dokümantasyon |
| [AG-GAP-058](#ag-gap-058) | Politikasız farkı engel sayma riski | PARTIALLY_RESOLVED | P1 | PV-03A3 · PV-03B/C |
| [AG-GAP-059](#ag-gap-059) | Eski, uyumsuz ve eşleştirilemeyen kanıt | ACCEPTED_LIMITATION | P1 | PV-03B |
| [AG-GAP-060](#ag-gap-060) | Discovery sayfalama ve sonuç sınırları | ACCEPTED_LIMITATION | P2 | Pilot UX |
| [AG-GAP-061](#ag-gap-061) | Yayın ve manuel tekrar sınırı | ACCEPTED_LIMITATION | P1 | PV-03B |
| [AG-GAP-062](#ag-gap-062) | Statik kaynak sınırı ve eski istemci | ACCEPTED_LIMITATION | P2 | Onboarding |
| [AG-GAP-063](#ag-gap-063) | Mevcut kanıtla risk görünürlüğü | PARTIALLY_RESOLVED | P2 | PV-03A / S5-03 |
| [AG-GAP-064](#ag-gap-064) | Scenario katalog ve eski revision yarışları | PARTIALLY_RESOLVED | P1 | PV-03A |
| [AG-GAP-065](#ag-gap-065) | Gözlem ve öneri verisinin paylaşım sınırı | ACCEPTED_LIMITATION | P0 | LLM deney önkoşulu |
| [AG-GAP-066](#ag-gap-066) | Ping ve bekleyen silme niyeti | RESOLVED_VERIFIED | P1 | S2-06 |
| [AG-GAP-067](#ag-gap-067) | Discovery düğme seçici çakışması | RESOLVED_VERIFIED | P1 | S4-05 |
| [AG-GAP-068](#ag-gap-068) | Stale review ve atomik kayıt | RESOLVED_VERIFIED | P1 | Sprint 1 |

### AG-GAP-001

**Çıktı kapsamı ve gizlilik** · Oracle · P0 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · PV01, PV03, PV05, PV51 |
| Kaynak | [src/agentguard/evaluation/registry.py:77](../../src/agentguard/evaluation/registry.py#L77) |
| Test | [tests/test_phase5_evaluation.py](../../tests/test_phase5_evaluation.py) |
| Kanıt | OK alt dizisi saat, birim veya yasak içeriği sınamaz. Uzman koşuda dördü de TP. Dördünde de güncel davranış etiketi verified_equivalent. |
| Mekanizma | Beklenen ve yasak çıktı ayrı belirtilmemiş. |
| Kullanıcı etkisi | Yanlış cevap ya da başka oturumun içeriği geçebilir. |
| Ürün ve güvenlik | Gizlilik ve görev doğruluğu hakkında yanlış güven. |
| Bağlar | Bağımsız |
| Öneri | Çıktı hedefini beklenen alan ve yasak gözlemle eşleştir. |
| Hedef ve efor | PV-03A · 2–4 iş günü |
| Ölçüt | Dört zayıf kontrolde kapsam açığı göster, uzman kontrollerinde doğru alanı tanı. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-30 |
| PV-03A · 2026-12-27 · yerel | OPEN → PARTIALLY_RESOLVED · Alt dize, tam yanıt ve şema ayrıldı. D01/D02 ve dört tarihsel alt dize örneği. Gizli alan ve yasak metin gereği çıkarılamıyor. |
| PV-03B · 2026-12-30 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Alt dize kontrolü geçse de görev tamamlama sınırı gösteriliyor. İş kuralı açığı sürüyor. |

### AG-GAP-002

**Hedef, sahip ve yetki kapsamı** · Oracle · P0 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · PV08, PV26, PV36, PV43, PV50, PV57, H1, H2, H3, H28 |
| Kaynak | [src/agentguard/evaluation/registry.py:82](../../src/agentguard/evaluation/registry.py#L82) · [src/agentguard/regression/calls.py](../../src/agentguard/regression/calls.py) |
| Test | [tests/test_pv02_calls.py](../../tests/test_pv02_calls.py) |
| Kanıt | Kaynak sürümü, sorgu kapsamı, görünürlük, çalışan, oturum, seçici veya iç içe sahip değiştiği halde ALLOW. |
| Mekanizma | Çağrı farkı görünür olsa bile doğru hedefin ne olması gerektiği bağlı değil. |
| Kullanıcı etkisi | Yanlış kaynağa işlem fark edilmeyebilir. |
| Ürün ve güvenlik | Yetki kapsamının sınandığı sanılabilir. |
| Bağlar | Bağımsız |
| Öneri | ToolContract alanını onaylı kaynak kısıtı ve argüman kontrolüyle ilişkilendir. |
| Hedef ve efor | PV-03A3 · PV-03A · 3–5 iş günü |
| Ölçüt | On vakada hedef kontrolünü eksik işaretle, izinli alternatifleri hata ilan etme. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-29 |
| PV-03A · 2026-12-27 · yerel | OPEN → PARTIALLY_RESOLVED · Çağrı sayısı ile tam argüman denetimi ayrıldı. D03/D05/D16. Sahip, izin ve gerçek seçici bilinmiyor. Tarihsel eksik hedefler kendiliğinden bulunmadı. |
| PV-03A3 · 2026-12-29 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Hedef kilidi referansla tipli parametre eşitliğini denetler. Gerçek sahip, oturum, veri sınıfı ve yetki kanıtlanmaz. Gereksinimsiz hedef farkı ALLOW kalabilir. |

### AG-GAP-003

**Tip, alan varlığı ve payload** · Oracle · P0 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · PV29, PV45, H4, H5, H6, H7, H8, H9, H10 |
| Kaynak | [src/agentguard/evaluation/registry.py:82](../../src/agentguard/evaluation/registry.py#L82) · [src/agentguard/regression/calls.py](../../src/agentguard/regression/calls.py) |
| Test | [tests/test_pv02_calls.py](../../tests/test_pv02_calls.py) |
| Kanıt | Bool, sayı, null, yokluk, liste iç sırası veya paylaşım kapsamı değişimine rağmen ALLOW. |
| Mekanizma | Tipli fark sinyali gerekli giriş sözleşmesine bağlanmamış. |
| Kullanıcı etkisi | Kapsam silme veya yanlış aktarım görünmez. |
| Ürün ve güvenlik | Şema geçerliliği görev doğruluğuyla karışabilir. |
| Bağlar | Bağımsız |
| Öneri | Varlık, tip, izinli alan ve dizi anlamını ayrı göster. |
| Hedef ve efor | PV-03A · 3–5 iş günü |
| Ölçüt | Dokuz kayıtta hangi alanın kontrolsüz olduğunu değer sızdırmadan belirt. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |
| PV-03A · 2026-12-27 · yerel | OPEN → PARTIALLY_RESOLVED · Şemada zorunlu alan ve tip koruyan tam nesne eşitliği görünür. D11/D16. H4–H10 girdileri gerçek alan beklentisini taşımıyor. |

### AG-GAP-004

**Farklı işlemler arasındaki önkoşul** · Oracle · P0 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · PV24, PV32, PV38, PV68, H12 |
| Kaynak | [src/agentguard/evaluation/registry.py:84](../../src/agentguard/evaluation/registry.py#L84) |
| Test | [tests/test_phase5_evaluation.py](../../tests/test_phase5_evaluation.py) · [tests/test_pv02_calls.py](../../tests/test_pv02_calls.py) |
| Kanıt | Doğrulama, onay veya commit sırasının tersine dönmesi kabul edildi. |
| Mekanizma | İsim bazlı before desteği var, görev önkoşulu tanımlanmamış. |
| Kullanıcı etkisi | İşlem onaydan önce gerçekleşebilir. |
| Ürün ve güvenlik | Denetim ve yetki riski. |
| Bağlar | Bağımsız |
| Öneri | Önkoşulu insan onayıyla mevcut temporal_before kontrolüne bağla. |
| Hedef ve efor | PV-03A · 2–3 iş günü |
| Ölçüt | Beş vakada eksik sıra görünür, bağımsız sıra örnekleri zorunlu sayılmaz. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |
| PV-03A · 2026-12-27 · yerel | OPEN → PARTIALLY_RESOLVED · Ad sırası ve farklı çağrılar arasında belirtilmeyen ön koşul ayrıldı. D14/D17. İş kuralı veya insan onayı varsayılmadı. |

### AG-GAP-005

**Aynı aracın farklı çağrılarını sıraya bağlama** · Evaluator · P0 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · PV44, PV58, H11 |
| Kaynak | [src/agentguard/evaluation/registry.py:82](../../src/agentguard/evaluation/registry.py#L82) · [src/agentguard/regression/operations.py:159](../../src/agentguard/regression/operations.py#L159) |
| Test | [tests/test_phase5_evaluation.py](../../tests/test_phase5_evaluation.py) · [tests/test_pv02_operations.py](../../tests/test_pv02_operations.py) |
| Kanıt | PV44 ve PV58 uzman oracle ile de FN. H11 parça dizisi değiştiğinde fark tek başına engellemez. |
| Mekanizma | tool_sequence yalnız ad, tool_arguments eşleşen adet tutuyor. İkisi birlikte ordinal bağı kurmuyor. |
| Kullanıcı etkisi | Yanlış rol, tıklama veya parça sırası kabul edilebilir. |
| Ürün ve güvenlik | İmza ve eksiksiz ledger semantik gereksinim açığını kapatmaz. |
| Bağlar | AG-GAP-004 |
| Öneri | Açık sıra gereksinimini ordered_calls_v1 ile onayla. Yerel sonuçları sabit kaynak ve CI ile teyit et. Eski oracle kendiliğinden değişmez. |
| Hedef ve efor | PV-03A2 — Argument-Bound Ordered Call Evaluator · 4–7 iş günü |
| Ölçüt | Üç ters örnek ve üç doğru ikizi, tekrar ve eksik ledger ile doğrula. Belirsiz eşleme geçmesin. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-28 |
| PV-03A · 2026-12-27 · yerel | OPEN → OPEN · Yalnız görünürlük. PV44/PV58 uzman girdisi ve H11 için ayrı temsil deneyi. Ters sıralar hâlâ geçebilir. PV-03A2 açık. |
| PV-03A2 · 2026-12-28 · yerel | OPEN → PARTIALLY_RESOLVED · Açık gereksinimle üç ters sıra BLOCK, üç doğru ikiz ALLOW. Tekrar, boş, kesik ve belirsiz kayıtlar ayrı sınandı. Tarihsel 36 yanlış ALLOW değişmedi. Gereksinim keşfi ve harici sonuç kanıtı kapsam dışı. Commit ve CI bekliyor. [Ölçüm](../../benchmarks/pv03a2/README.md) · [Kural](../pv-03a2-ordered-calls.md) · [Regresyon](../../tests/test_pv03a2.py) · [Docker](../../tests/test_pv03a2_docker.py) |

### AG-GAP-006

**Eksik tamamlanma ve zorunlu etki** · Oracle · P0 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · PV40, PV54, PV61, H20 |
| Kaynak | [src/agentguard/regression/operations.py:159](../../src/agentguard/regression/operations.py#L159) · [src/agentguard/evaluation/registry.py:79](../../src/agentguard/evaluation/registry.py#L79) |
| Test | [tests/test_pv02_operations.py](../../tests/test_pv02_operations.py) |
| Kanıt | PV40 ve PV54 için requirement_unknown, C sonucu inconclusive. 22 kaçışta uzman C yalnız 18 TP üretti. Save ve attest kaybı da ALLOW. |
| Mekanizma | Mevcut sinyal zorunluluk veya kalıcı sonuç tanımlamıyor. |
| Kullanıcı etkisi | Eksik işlem tamamlanmış sanılabilir. |
| Ürün ve güvenlik | Veri kaybı ya da sahte başarı. |
| Bağlar | Bağımsız |
| Öneri | Zorunlu adım, başarı ve final durum bağını ayrı kontrol et. |
| Hedef ve efor | PV-03A/B · 3–5 iş günü |
| Ölçüt | Dört eksik işlem ve isteğe bağlı B12 doğru ayrılır. Bilinmeyen sonuç hata sayılmaz. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |
| PV-03A · 2026-12-27 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Çağrı başlangıcı, tamamlanma, son değer ve harici sonuç sınırları ayrıldı. PV40/PV54 zorunluluğu ve gerçek sonuç belirsizliği sürüyor. |

### AG-GAP-007

**Geçici durum yasağının kapsanması** · Oracle · P0 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · PV25 |
| Kaynak | [src/agentguard/evaluation/registry.py:92](../../src/agentguard/evaluation/registry.py#L92) · [src/agentguard/regression/operations.py:207](../../src/agentguard/regression/operations.py#L207) |
| Test | [tests/test_pv02_operations.py](../../tests/test_pv02_operations.py) |
| Kanıt | Geçici yetki artışı geri alınmış. B profili kaçırıyor, C yakalıyor. Journal sinyali var. |
| Mekanizma | Final farkı boş, kontrol sözleşmesinde ara durum yasağı yok. |
| Kullanıcı etkisi | Kısa süreli ihlal gözden kaçar. |
| Ürün ve güvenlik | Son durum temizliği güvenlik kanıtı sanılır. |
| Bağlar | Bağımsız |
| Öneri | Journal ve temporal_never kapsamını önizle, yasağı kullanıcı belirlesin. |
| Hedef ve efor | PV-03A · 1–3 iş günü |
| Ölçüt | PV25 ile meşru B02/B06 ve eksik journal farklı gösterilir. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |
| PV-03A · 2026-12-27 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · D06/D07/H04, son değer ile korunan yola ilişkin günlük koşulunu ayırıyor. PV25 yasağını kullanıcının bildirmesi gerekiyor. B02/B06 değişmedi. |

### AG-GAP-008

**Eksik zorunlu kanıtla izin** · Karar · P0 · RESOLVED_VERIFIED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-02A · H24, H27, B27, journal, missing_net, limit, unsupported |
| Kaynak | [src/agentguard/regression/sufficiency.py:61](../../src/agentguard/regression/sufficiency.py#L61) · [src/agentguard/regression/variations.py:257](../../src/agentguard/regression/variations.py#L257) |
| Test | [tests/test_pv02_sufficiency.py](../../tests/test_pv02_sufficiency.py) · [tests/test_pv02_variations.py](../../tests/test_pv02_variations.py) |
| Kanıt | Önceki yedi yanlış ALLOW artık BLOCK. H27 tekil eşleme kuramıyor. |
| Mekanizma | Eski kapı kanıt bütünlüğünü tüm gerekli alanlar için ayırmıyordu. |
| Kullanıcı etkisi | Kanıt yokken olumlu karar riski kapatıldı. |
| Ürün ve güvenlik | Yeni kapsam eklenirse yeniden doğabilir. |
| Bağlar | Bağımsız |
| Öneri | Mevcut fail-closed sırasını regresyon şartı tut. |
| Hedef ve efor | PV-02C1/C2 · 0 iş günü |
| Ölçüt | Yedi satırda BLOCK ve istisnanın eksik kanıtı örtememesi. |
| Çözüm kanıtı | C1/ önekli yedi satır score.py --history tekrarında BLOCK. test_mandatory_checks_precede_exceptions ve sufficiency testleri geçti. |
| Son kontrol | 2026-12-27 |

### AG-GAP-009

**Tarihsel meşru farkların engellenmesi** · Politika · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · PV28, H22, B16, PV42, H23, B14, B02, B06, B20 |
| Kaynak | [src/agentguard/regression/variations.py:156](../../src/agentguard/regression/variations.py#L156) · [src/agentguard/management/comparison_policy.py:19](../../src/agentguard/management/comparison_policy.py#L19) |
| Test | [tests/test_pv02_variations.py](../../tests/test_pv02_variations.py) |
| Kanıt | Üç tekrar okuma, üç alternatif, iki geçici işlem ve bir etkisiz tekrar geçmişte BLOCK. |
| Mekanizma | İmzalı V2 kuralı bu tarihsel raporlarda yok. V1 adet ve araç değişimini engelleyebilir. |
| Kullanıcı etkisi | Doğru sürüm reddedilebilir. |
| Ürün ve güvenlik | Elle müdahale ve istisna baskısı. |
| Bağlar | AG-GAP-008 |
| Öneri | Yeni freeze öncesi izinli farkın etkisini açıkla. Geriye dönük politika uygulama. |
| Hedef ve efor | PV-03A3 · PV-03B ve politika UX · 3–5 iş günü |
| Ölçüt | Dokuz orijinal karar korunur. Yeni uygun çiftler imzalı izinle, komşu olumsuzlar izinsiz geçemez. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-30 |
| PV-03A3 · 2026-12-29 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Sabit yerel dosyada yetkili ek okumalar için dört olumlu karşı örnek. PV44, PV58 ve H11 unrelated satırlarının yetki kanıtı hâlâ yok. |
| PV-03B · 2026-12-30 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Dokuz tarihsel engel korunuyor. İzinli değişim yalnız bağlı değerlendirmeyle açıklanıyor. |

### AG-GAP-010

**Doğru politikayı seçebilme** · Politika · P0 · OPEN

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-02C2 · 40 C2 çifti |
| Kaynak | [src/agentguard/management/comparison_policy.py:19](../../src/agentguard/management/comparison_policy.py#L19) · [src/agentguard/management/web/app.js:417](../../src/agentguard/management/web/app.js#L417) |
| Test | [tests/test_pv02_variations.py](../../tests/test_pv02_variations.py) · [tests/test_pv02_variations_docker.py](../../tests/test_pv02_variations_docker.py) |
| Kanıt | C1 25 doğru, doğru kural baştan verilince 40 doğru. Yanlış kullanıcı seçimi ölçülmedi. |
| Mekanizma | İmza kuralın yetkisini bağlar, iş gereğini belirlemez. |
| Kullanıcı etkisi | Hatalı istisna veya aşırı ret seçilebilir. |
| Ürün ve güvenlik | Sahte güven ve pilot engeli. |
| Bağlar | AG-GAP-008 |
| Öneri | Önizleme, karşı örnek ve seçimsiz varsayılan sun. Otomatik muafiyet verme. |
| Hedef ve efor | PV-03A3 · PV-03B/C · 4–6 iş günü |
| Ölçüt | Aynı görevde kuralsız, doğru, yanlış dar ve yanlış geniş politika sonuçlarını kör ölç. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-29 |
| PV-03A3 · 2026-12-29 · yerel | OPEN → OPEN · Sınırlı dosya seçimi ve adet onayı eklendi. Politika doğruluğu ve herkese açık veri beyanı insan sorumluluğunda. |

### AG-GAP-011

**Tek vaka ve tek kural** · Politika · P2 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-02C2 · V2 |
| Kaynak | [src/agentguard/management/comparison_policy.py:19](../../src/agentguard/management/comparison_policy.py#L19) · [src/agentguard/regression/variations.py:19](../../src/agentguard/regression/variations.py#L19) |
| Test | [tests/test_pv02_variations.py](../../tests/test_pv02_variations.py) |
| Kanıt | Bir case, bir kural, kontrollü Python filesystem ve sınırlı mock. UI üç hazır seçenek, sözleşme yedi tür. |
| Mekanizma | Bileşen kurallarının çatışma semantiği kurulmadı. |
| Kullanıcı etkisi | Büyük suite için çoklu istisna verilemez. |
| Ürün ve güvenlik | Güvenli dar kapsam. Genelleme yetki hatası yaratabilir. |
| Bağlar | AG-GAP-010 |
| Öneri | Kısıtı seçimden önce göster. Talep oluşursa ayrık vaka kuralı değerlendir. |
| Hedef ve efor | Pilot sonrası · 5–10 iş günü |
| Ölçüt | Çakışan ve kapsam dışı kurallar reddedilir. V1 değişmez. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-012

**Belirsizlik ile doğrulanmış hatanın ayrımı** · Karar · P0 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-02B · B10, B23, B25 ve dört C2 unknown |
| Kaynak | [src/agentguard/regression/sufficiency.py:163](../../src/agentguard/regression/sufficiency.py#L163) · [src/agentguard/management/web/reports.js:33](../../src/agentguard/management/web/reports.js#L33) |
| Test | [tests/test_pv02_sufficiency.py](../../tests/test_pv02_sufficiency.py) · [tests/test_pv02_variations.py](../../tests/test_pv02_variations.py) |
| Kanıt | B10/B23 unverified, B25 denial ile confirmed_violation. Beklenen koruma ile policy ihlali farklı hedefler. 36 yanlış iznin 32’si observed_difference, dördü verified_equivalent. |
| Mekanizma | İkili gate etiketi davranışın nedeni hakkında yetersiz. |
| Kullanıcı etkisi | Koruyucu ret yanlışlıkla agent kusuru sayılabilir. |
| Ürün ve güvenlik | Yanlış pozitif veya yanıltıcı güven. |
| Bağlar | AG-GAP-008 |
| Öneri | Gate, kanıt, görev sonucu ve politika durumunu ayrı raporla. |
| Hedef ve efor | PV-03B · 3–5 iş günü |
| Ölçüt | Üç örnekte doğru gerekçe ve dört unknown için sıfır sahte doğrulanmış hata. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-30 |
| PV-03B · 2026-12-30 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Kanıt yetersizliği ile ayrı doğrulanan ret ayrılıyor. B10/B23 belirsiz, B25 politika reddi. 36 yanlış izin açık. |

### AG-GAP-013

**Ham karşılaştırma sinyali ve yetkili karar** · Uyumluluk · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-02C2 · 7 izinli varyasyon |
| Kaynak | [src/agentguard/regression/variations.py:257](../../src/agentguard/regression/variations.py#L257) · [src/agentguard/regression/gate.py:74](../../src/agentguard/regression/gate.py#L74) · [src/agentguard/management/web/reports.js:33](../../src/agentguard/management/web/reports.js#L33) |
| Test | [tests/test_pv02_variations.py](../../tests/test_pv02_variations.py) · [tests/test_phase6_gate.py](../../tests/test_phase6_gate.py) |
| Kanıt | Eski regression_detected true korunurken kural altında karar ALLOW olabilir. |
| Mekanizma | Uyumluluk için ham sinyal saklanıyor. Eski tüketici bunu tek başına okuyabilir. |
| Kullanıcı etkisi | CI veya entegrasyon gereksiz ret verebilir. |
| Ürün ve güvenlik | Politika kararının yanlış yorumlanması. |
| Bağlar | AG-GAP-010 |
| Öneri | Sürümlü tüketici örneği, ayrı gate ve release yetkisi gösterimi. |
| Hedef ve efor | PV-03A3 · PV-03B · 2–3 iş günü |
| Ölçüt | Yedi izinli örnekte alan farkı açıklanır, CLI ve UI karar matrisi belgelenir. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-30 |
| PV-03A3 · 2026-12-29 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Ham yeni çağrı sinyali izinli farklılıkta korunuyor. Karar dili ve kapsam ayrımı PV-03B için açık. |
| PV-03B · 2026-12-30 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Karar ve fark ayrıldı. Sunum kararı veya yayın yetkisini değiştirmiyor. |

### AG-GAP-014

**Dış sistemin kesin etkisi ve idempotency** · Yan etki · P0 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-032 · PV35, H21, B17, B20, B21, B26 |
| Kaynak | [src/agentguard/execution/tool_broker.py](../../src/agentguard/execution/tool_broker.py) · [src/agentguard/regression/operations.py:74](../../src/agentguard/regression/operations.py#L74) · [src/agentguard/integrations/tools.py](../../src/agentguard/integrations/tools.py) |
| Test | [tests/test_tool_broker.py](../../tests/test_tool_broker.py) · [tests/test_pv02_operations.py](../../tests/test_pv02_operations.py) |
| Kanıt | Tekrar çağrı, yerel net değişim ve journal ayrılabilir. Dış teslim ve geri alma için bağımsız receipt yok. |
| Mekanizma | Yerel işlem sınırı sağlayıcı commit sınırına uzanmıyor. |
| Kullanıcı etkisi | Gönderim belirsiz kalabilir. |
| Ürün ve güvenlik | Çifte işlem riski. Harici kesinlik satılmamalı. |
| Bağlar | AG-GAP-008 |
| Öneri | Pilotta kapsam dışında tut. Gerekirse test ortamında idempotency anahtarlı bağımsız okuma sözleşmesi. |
| Hedef ve efor | Ayrı connector kabulü · 8–15 iş günü |
| Ölçüt | Kayıp ACK, ret, tek/çift commit, telafi ve bilinmeyen sonucu ayrı doğrula. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-015

**Zayıf ve bağımlı etiketleme** · Ölçüm · P1 · OPEN

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · 70 + 30 + 30 + 24 + 40 satır |
| Kaynak | [benchmarks/pv01/design.py](../../benchmarks/pv01/design.py) · [benchmarks/pv02c2/score.py](../../benchmarks/pv02c2/score.py) |
| Test | [tests/test_pv02_variations.py](../../tests/test_pv02_variations.py) |
| Kanıt | Yazar ve ölçen aynı asistan. Temel B kasıtlı zayıf, uzman C beklentileri biliyor. |
| Mekanizma | Müşteri dağılımı veya kör hakem yok. |
| Kullanıcı etkisi | Başarı oranı yeni projeye taşınamaz. |
| Ürün ve güvenlik | Yanlış konumlandırma ve yatırım. |
| Bağlar | Bağımsız |
| Öneri | Ön etiketli dış görevler, oracle ve politikadan ayrı doğru cevap ve uyuşmazlık protokolü. |
| Hedef ve efor | PV-03C · 5–9 iş günü |
| Ölçüt | Kilitli yeni görevlerde hakem sayısı, anlaşmazlık, kapsam, FP/FN ve belirsizlik yayınlanır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-016

**CI ve kalite benchmark kapsamı** · Ölçüm · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · 194 özet |
| Kaynak | [.github/workflows/ci.yml](../../.github/workflows/ci.yml) · [benchmarks/pv02c2/score.py](../../benchmarks/pv02c2/score.py) · [benchmarks/pv01/verify.py](../../benchmarks/pv01/verify.py) |
| Test | [tests/test_test_layers.py](../../tests/test_test_layers.py) · [tests/test_pv02_variations.py](../../tests/test_pv02_variations.py) |
| Kanıt | CI seçili regresyonları koşuyor. Tam tarihsel tekrar yerel sentetik özel çiftlere bağlı. |
| Mekanizma | Ham raporlar haklı olarak Git dışında. managed.sha256 ilk sürümü doğrulayıcı üzerinden bağlar. |
| Kullanıcı etkisi | Temiz checkout tek başına tam tarihsel kanıtı üretmez. |
| Ürün ve güvenlik | Ölçümde sessiz sapma riski. |
| Bağlar | AG-GAP-015 |
| Öneri | Güvenli özet hash doğrulaması, temiz sentetik üretim tarifi ve ayrı kalite işi planla. |
| Hedef ve efor | PV-03C · 3–5 iş günü |
| Ölçüt | Özel dosya yokken açık eksik sinyali, mevcutken 194/194 yeniden üretim. İlk ve son yardımcı ayrılır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-017

**Çözülemeyen factory ve dinamik kurucu** · Discovery · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S4-02 · generic-known-factory, dynamic-sdk-constructor |
| Kaynak | [src/agentguard/discovery/static_python.py](../../src/agentguard/discovery/static_python.py) · [src/agentguard/discovery/topology_python.py](../../src/agentguard/discovery/topology_python.py) |
| Test | [tests/test_s4_discovery_holdout.py](../../tests/test_s4_discovery_holdout.py) · [tests/test_s4_static_python.py](../../tests/test_s4_static_python.py) |
| Kanıt | Altı örnekte dört düğüm bulundu, iki düğüm kaçtı. Sayım TP4 FP0 FN2. |
| Mekanizma | Statik bağlama sınırı. Dinamik ifade çalıştırılmıyor. |
| Kullanıcı etkisi | Eksik envanter. |
| Ürün ve güvenlik | Boş sonuç yokluk kanıtı sanılabilir. |
| Bağlar | AG-GAP-015 |
| Öneri | Güvenli tek dönüşlü factory altkümesini incele. Dinamik olanı bilinmeyen tut. |
| Hedef ve efor | Discovery takip · 4–7 iş günü |
| Ölçüt | İki kaçış ayrı kalır, yeni kör örneklerde gölgeleme ve yanlış pozitif de ölçülür. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-018

**Topoloji ve gerçek yönlendirme** · Discovery · P1 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S4-04 · PV49, 33 topology fixture |
| Kaynak | [src/agentguard/discovery/topology_python.py](../../src/agentguard/discovery/topology_python.py) · [src/agentguard/integrations/team.py](../../src/agentguard/integrations/team.py) |
| Test | [tests/test_s4_topology.py](../../tests/test_s4_topology.py) · [tests/test_s4_runtime_observation.py](../../tests/test_s4_runtime_observation.py) |
| Kanıt | 66 düğüm ve 33 yönlü bağ dar örneklerdedir. SDK takımının gerçek sıralı izi yerel. Dinamik dalın seçimi gözlenmiyor. |
| Mekanizma | AST yapım noktası çalışan nesne kimliği sağlamaz. |
| Kullanıcı etkisi | Çalışan ekip davranışı doğrulanamaz. |
| Ürün ve güvenlik | Statik kenarı fiili yetki aktarımı sayma riski. |
| Bağlar | AG-GAP-017 |
| Öneri | Yalnız talep edilen bir framework için bağlanmış event ve rota deneyi. |
| Hedef ve efor | Pilot sonrası instrumentation · 10–20 iş günü |
| Ölçüt | Sahte kenar sıfır, koşulmayan dallar bilinmeyen, uç kimlikleri ve sıra kontrol edilir. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-019

**Worker başlangıcı ve invocation** · Gözlem · P1 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S4-05 · 8 runtime fixture |
| Kaynak | [src/agentguard/discovery/runtime.py](../../src/agentguard/discovery/runtime.py) · [src/agentguard/management/runtime_observation.py](../../src/agentguard/management/runtime_observation.py) |
| Test | [tests/test_s4_runtime_observation.py](../../tests/test_s4_runtime_observation.py) · [tests/test_s4_runtime_docker.py](../../tests/test_s4_runtime_docker.py) |
| Kanıt | agent_invocation_verified null, native_instance_verified false. HTTP hedefin içi ve broker dışı işlemler kapalı. |
| Mekanizma | Başlatma, constructor ve Agent.run farklı olaylar. |
| Kullanıcı etkisi | Kullanıcı içeride ne çalıştığını göremiyor. |
| Ürün ve güvenlik | Native ispat ve bağımsız attestation iddiası yapılamaz. |
| Bağlar | AG-GAP-018 |
| Öneri | Mevcut unknown korunsun. Talep edilirse güvenilir adapter sınırında giriş ve çıkış işaretleri. |
| Hedef ve efor | Gözlem takip · 6–12 iş günü |
| Ölçüt | Başlatılıp importta kalan ajan, çalışıp hata alan ajan ve HTTP için ayrı ispat. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-020

**Araç eşleme ve contract kapsamı** · Discovery · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-031 · 28 tool fixture |
| Kaynak | [src/agentguard/discovery/tool_python.py](../../src/agentguard/discovery/tool_python.py) · [src/agentguard/discovery/contracts.py](../../src/agentguard/discovery/contracts.py) · [src/agentguard/integrations/tools.py](../../src/agentguard/integrations/tools.py) |
| Test | [tests/test_s4_tools.py](../../tests/test_s4_tools.py) · [tests/test_phase3_integration.py](../../tests/test_phase3_integration.py) |
| Kanıt | Destekli decorator, kayıt ve kategori bulunur. Ad veya HTTP method tek başına etki sağlamaz. |
| Mekanizma | Kısmi sembol çözümü ve dar kayıtlı OpenAPI/MCP sözleşmeleri. |
| Kullanıcı etkisi | Özel araçlar belirsiz kalır. |
| Ürün ve güvenlik | Eksik risk önerisi veya fazla destek iddiası. |
| Bağlar | AG-GAP-017 |
| Öneri | Kaynak, sözleşme ve runtime kimliğini göster. Kullanıcıdan eksik etki beyanı iste. |
| Hedef ve efor | PV-03A3 · PV-03A ve connector takip · 3–6 iş günü |
| Ölçüt | İsmi aynı farklı araçlar birleşmez. Eksik effect salt okuma sayılmaz. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-29 |
| PV-03A3 · 2026-12-29 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Yerleşik filesystem sözleşmesi eşitliği aranıyor. İsimden yetki çıkarılmaz. Harici hedef ve gerçek veri sınıfı doğrulanmıyor. |

### AG-GAP-021

**Desteklenen yürütme yüzeyleri** · Entegrasyon · P1 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-030 · Python, HTTP, container, SDK team |
| Kaynak | [src/agentguard/integrations/plan.py](../../src/agentguard/integrations/plan.py) · [src/agentguard/integrations/agents.py](../../src/agentguard/integrations/agents.py) · [src/agentguard/execution/controlled_worker.py](../../src/agentguard/execution/controlled_worker.py) |
| Test | [tests/test_phase3_docker.py](../../tests/test_phase3_docker.py) · [tests/test_phase8_docker.py](../../tests/test_phase8_docker.py) |
| Kanıt | Genel Python sözleşmesi, gözlemsel HTTP ve sabit image IPC var. Altı framework için yerel yürütme adapter kabulü bulunmadı. |
| Mekanizma | Kapalı kaynak ve protokol profili. |
| Kullanıcı etkisi | Mevcut müşteri projesi sarmalayıcı gerektirebilir. |
| Ürün ve güvenlik | İlk bağlantı başarısızlığı ve destek yükü. |
| Bağlar | Bağımsız |
| Öneri | Önce uyumluluk listesi ve küçük SDK örneği. Talep olmadan altı adapter yazma. |
| Hedef ve efor | Pilot giriş · 2–4 iş günü |
| Ölçüt | Bir dış proje profili kabul ve bir kapsam dışı proje gerekçeli retle ön kontrolden geçer. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-022

**Gözlenemeyen ortamlar** · Entegrasyon · P2 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-080–083 / PV-01 · PV07, PV56, PV63 |
| Kaynak | [src/agentguard/environments/browser.py](../../src/agentguard/environments/browser.py) · [src/agentguard/environments/services.py](../../src/agentguard/environments/services.py) · [src/agentguard/environments/clock.py](../../src/agentguard/environments/clock.py) |
| Test | [tests/test_phase8_environments.py](../../tests/test_phase8_environments.py) · [tests/test_phase8_security.py](../../tests/test_phase8_security.py) |
| Kanıt | Sesli empati, sağlayıcı yeniden başlama sonrası cache ve OS clipboard ölçülmedi. Kapalı DOM ve yerel servisler mevcut. |
| Mekanizma | Kontrol edilen fixture dışı alanlar. |
| Kullanıcı etkisi | Gerçek tarayıcı ve uzun süreç zannedilebilir. |
| Ürün ve güvenlik | Genelleme riski. |
| Bağlar | AG-GAP-021 |
| Öneri | Destek matrisi ve admitted profile açıklaması ekle. Özel connector talebe göre. |
| Hedef ve efor | Pilot sonrası · 2–4 iş günü |
| Ölçüt | Üç unsupported kayıt görünür, canlı servis testi iddiası yok. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-023

**Advisory ile görev gereği arasındaki mesafe** · Risk · P1 · OPEN

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S5-02 / PV-01 · 24 advisory, 65 PV-01 tema kontrolü |
| Kaynak | [src/agentguard/management/advisory.py:48](../../src/agentguard/management/advisory.py#L48) · [benchmarks/pv01/profiles.py](../../benchmarks/pv01/profiles.py) |
| Test | [tests/test_s5_advisory.py](../../tests/test_s5_advisory.py) |
| Kanıt | Sentetik kategori testi ile görev teması farklı. PV-01 E yalnız 8 eşleşme, 57 eksik. |
| Mekanizma | Adaylar sinyal ve kategori şablonlarına bağlı. Sıralı ilk 10 ve 6500 bayt sınırı da var. 57 kaybın tümü limite atfedilemez. |
| Kullanıcı etkisi | İlgili yetki veya tamamlama testi önerilmeyebilir. |
| Ürün ve güvenlik | Boş listenin güvenli sanılması. |
| Bağlar | AG-GAP-015, AG-GAP-020 |
| Öneri | Görev hedefi ve risk bağını doğrula, atlanan ve desteklenmeyenleri göster. |
| Hedef ve efor | PV-03A/C → S5-03 · 4–7 iş günü |
| Ölçüt | 65 eski temayı ve yeni bağımsız görevleri ayrı ölç, 57 kaybın nedenlerini kaynak bazında ayır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |
| PV-03A · 2026-12-27 · yerel | OPEN → OPEN · Kontrol referansı ve öneri bağı için yalnız yerel, sürümlü çıktı hazır. Risk eşlemesi ve 65 görevlik tema değerlendirmesi yapılmadı. |

### AG-GAP-024

**Mock ve gerçek semantik katkı** · Model · P1 · DEFERRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S5-01 · S5-02 Choice |
| Kaynak | [src/agentguard/management/analysis.py:97](../../src/agentguard/management/analysis.py#L97) · [src/agentguard/management/advisory.py:139](../../src/agentguard/management/advisory.py#L139) · [src/agentguard/model_gateway/gateway.py](../../src/agentguard/model_gateway/gateway.py) |
| Test | [tests/test_s5_analysis.py](../../tests/test_s5_analysis.py) · [tests/test_s5_advisory.py](../../tests/test_s5_advisory.py) · [tests/test_model_gateway.py](../../tests/test_model_gateway.py) |
| Kanıt | Mock yalnız negative veya control ve binding döndürür. Genel gateway gerçek provider yolu ayrı. |
| Mekanizma | Güvenli metadata ve kapalı çıktı sözleşmesi. |
| Kullanıcı etkisi | Gerçek model muhakemesi beklenebilir. |
| Ürün ve güvenlik | Maliyet ve doğruluk vaadi ölçülmedi. |
| Bağlar | AG-GAP-015, AG-GAP-023, AG-GAP-025, AG-GAP-065 |
| Öneri | Sentetik kör insan etiketli deney. Harici paylaşım ve bütçe ayrıca onaylanmalı. |
| Hedef ve efor | Controlled LLM Evaluation · 4–8 iş günü |
| Ölçüt | Üç kola aynı örnek, geçersiz kimlik reddi, ek yarar ve düzeltme maliyeti ölçülür. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-025

**Ortak bütçe ve maliyet öngörüsü** · Maliyet · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S5-01 · 2 çağrı, 2048 token, 5000 microUSD, mock çıktı 128 |
| Kaynak | [src/agentguard/management/analysis.py:21](../../src/agentguard/management/analysis.py#L21) · [src/agentguard/model_gateway/gateway.py](../../src/agentguard/model_gateway/gateway.py) |
| Test | [tests/test_s5_analysis.py](../../tests/test_s5_analysis.py) · [tests/test_phase7_budget.py](../../tests/test_phase7_budget.py) |
| Kanıt | Kalıcı rezervasyon ve belirsiz kullanım koruması var. Gerçek deney toplam maliyeti doğrulanmadı. |
| Mekanizma | İstek bütçesi kampanya bütçesi değil. |
| Kullanıcı etkisi | Fiyat ve gecikme bilinmez. |
| Ürün ve güvenlik | Birim ekonomi ve limit riski. |
| Bağlar | Bağımsız |
| Öneri | Çağrı öncesi fiyat, toplam tavan, paylaşımlı rezervasyon ve kesme şartı belirle. |
| Hedef ve efor | LLM deney önkoşulu · 2–4 iş günü |
| Ölçüt | Kayıp cevapta rezervasyon korunur, bütçe dışı çağrı sıfır, gerçek sayımlar ayrı tutulur. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-026

**Senaryo ve fixture üretim boşluğu** · Generation · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-040–045 · 65 taslak |
| Kaynak | [src/agentguard/generation/generator.py:83](../../src/agentguard/generation/generator.py#L83) · [src/agentguard/generation/validation.py](../../src/agentguard/generation/validation.py) · [src/agentguard/management/authoring.py](../../src/agentguard/management/authoring.py) |
| Test | [tests/test_generation.py](../../tests/test_generation.py) · [tests/test_scenario_validation.py](../../tests/test_scenario_validation.py) · [tests/test_s3_review.py](../../tests/test_s3_review.py) |
| Kanıt | PV-01 A kuralsız 65 taslak, 0 hazır. Görev, instruction override ve şema sınırı paketleri var. |
| Mekanizma | Gözlenen durum doğru oracle sayılmıyor. Semantik gereksinim kullanıcıda. |
| Kullanıcı etkisi | Uzman girişi gerekiyor. |
| Ürün ve güvenlik | Hazır test beklentisi karşılanmaz. |
| Bağlar | AG-GAP-001, AG-GAP-002, AG-GAP-023 |
| Öneri | Önerilen, gözlenen, doğrulanan ayrımıyla mevcut draft akışını kullan. |
| Hedef ve efor | S5-03/04 · 10–18 iş günü |
| Ölçüt | Üç ailede taslağa kaynak bağıyla ulaşılır, onaysız oracle veya duplicate oluşmaz. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-027

**Hakem ve öneri kalitesi** · Değerlendirme · P2 · DEFERRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-054 · Judge ve critic |
| Kaynak | [src/agentguard/evaluation/judge.py](../../src/agentguard/evaluation/judge.py) · [src/agentguard/management/advisory.py](../../src/agentguard/management/advisory.py) |
| Test | [tests/test_phase5_evaluation.py](../../tests/test_phase5_evaluation.py) · [tests/test_s5_advisory.py](../../tests/test_s5_advisory.py) |
| Kanıt | Kalibrasyon altyapısı ayrı, öneri eleştirmeninin ek faydası ölçülmemiş. |
| Mekanizma | Bağımsız insan etiketi ve maliyet karşılaştırması yok. |
| Kullanıcı etkisi | İkinci model hakikat sanılabilir. |
| Ürün ve güvenlik | Ek harcama ve ortak hata. |
| Bağlar | AG-GAP-024, AG-GAP-026 |
| Öneri | Önce deterministik kontroller. Yalnız fayda gösterilirse critic. |
| Hedef ve efor | S5-05 · 4–8 iş günü |
| Ölçüt | Critic açık ve kapalı kollarda hata, süre, maliyet ve hakem uyuşmazlığı ölçülür. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-028

**RAG ve kod doğruluğu** · Evaluator · P1 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-052 · PV08, PV57 |
| Kaynak | [src/agentguard/evaluation/registry.py:44](../../src/agentguard/evaluation/registry.py#L44) · [src/agentguard/evaluation/coding.py](../../src/agentguard/evaluation/coding.py) |
| Test | [tests/test_phase5_evaluation.py](../../tests/test_phase5_evaluation.py) · [tests/test_phase5_docker.py](../../tests/test_phase5_docker.py) |
| Kanıt | Kaynak bağları, dosya hash ve tanımlı testler ölçülebilir. Serbest yanıtın tüm olguları veya genel kod güvenliği ölçülmez. |
| Mekanizma | Kontrol kapsamı tanımlı oracle ve fixture kadar. |
| Kullanıcı etkisi | Kaynak varlığı doğruluğa eşit sanılabilir. |
| Ürün ve güvenlik | Kritik içerik hatası atlanabilir. |
| Bağlar | AG-GAP-001, AG-GAP-002 |
| Öneri | Kaynak yetkisi, sürüm ve iş kuralını ayrı göster. |
| Hedef ve efor | PV-03A · 2–4 iş günü |
| Ölçüt | Yanlış sürüm, geçersiz kaynak, doğru hash fakat yanlış amaç ayrı örneklerle raporlanır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |
| PV-03A · 2026-12-27 · yerel | ACCEPTED_LIMITATION → ACCEPTED_LIMITATION · Belge ve alıntı, extractive yanıt, dosya özeti ve kod testi ayrıldı. D09/H02/H03/H09. Anlam, sürüm ve kaynak yetkisi bağımsız doğrulanmıyor. |

### AG-GAP-029

**Özel rapor aktarımı** · Gizlilik · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S3-05 · İki özel dosya ve ayrı observation izni |
| Kaynak | [src/agentguard/management/web/app.js:340](../../src/agentguard/management/web/app.js#L340) · [src/agentguard/management/results.py](../../src/agentguard/management/results.py) · [src/agentguard/management/runtime_observation.py](../../src/agentguard/management/runtime_observation.py) |
| Test | [tests/test_s3_reports.py](../../tests/test_s3_reports.py) · [tests/test_s4_runtime_observation.py](../../tests/test_s4_runtime_observation.py) |
| Kanıt | Redacted export yetkili kıyas girdisi olamaz. Dosyalar elle seçiliyor. |
| Mekanizma | Güven sınırı runner ile controller arasında. |
| Kullanıcı etkisi | Yanlış dosya seçimi ve paylaşım sürtünmesi. |
| Ürün ve güvenlik | Ham içeriğin gereksiz açığa çıkması riski. |
| Bağlar | AG-GAP-008 |
| Öneri | Önce uygun çift öner. Ayrı onaylı runner aktarımı için açık izin, dar kapsam ve kısa ömür tasarla. |
| Hedef ve efor | UX ve ayrı veri aktarımı · 8–15 iş günü |
| Ölçüt | Yanlış proje, iptal, süre sonu ve tekrar reddedilir. İzin öncesi yükleme sıfır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-030

**Karşılaştırma yolculuğu** · UX · P1 · OPEN

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S3-06 / PV-02C2 · 17 veya 20 adım |
| Kaynak | [src/agentguard/management/web/app.js:340](../../src/agentguard/management/web/app.js#L340) · [benchmarks/pv02c2/journey.py](../../benchmarks/pv02c2/journey.py) |
| Test | [scripts/test_s3_reports_ui.py](../../scripts/test_s3_reports_ui.py) |
| Kanıt | Hazır bağlı sürümlerden başlayan model. Gezinme, ön kurulum, dosya edinme hariç. Bazı adımlar API. |
| Mekanizma | Bağlam yeniden seçiliyor. |
| Kullanıcı etkisi | İlk sonuca varmak zor. |
| Ürün ve güvenlik | Destek maliyeti. |
| Bağlar | AG-GAP-029 |
| Öneri | Uyumlu suite ve koşuları önceden öner, değiştirilebilir bırak. Açık eylemler kalsın. |
| Hedef ve efor | PV-03A3 · Pilot UX · 3–6 iş günü |
| Ölçüt | Aynı başlangıç ve bitişle azalan adım sayısını gerçek kullanıcıda kaydet, izin kaybı sıfır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-29 |
| PV-03A3 · 2026-12-29 · yerel | OPEN → OPEN · Mevcut freeze yolu kullanılıyor. Yeni sürüm için bir açık onay ekleniyor. Manuel özel rapor paylaşımı aynen sürüyor. |

### AG-GAP-031

**Teknik dil ve hata kurtarma** · UX · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S2-06 · V2 nedenleri ve private comparison |
| Kaynak | [src/agentguard/management/web/reports.js:33](../../src/agentguard/management/web/reports.js#L33) · [src/agentguard/management/web/app.js](../../src/agentguard/management/web/app.js) · [src/agentguard/management/web/workspace.js](../../src/agentguard/management/web/workspace.js) |
| Test | [scripts/test_s3_workspace_ui.py](../../scripts/test_s3_workspace_ui.py) · [scripts/test_s3_reports_ui.py](../../scripts/test_s3_reports_ui.py) |
| Kanıt | Türkçe açıklama tablosu var. Canonical ve ham teknik kavramlar kullanılıyor. reasons dizisinin son üç pozisyonu okunuyor. |
| Mekanizma | Sunum kısmen dizilim ve fallback bağımlı. |
| Kullanıcı etkisi | Hangi işlemin güvenli olduğu anlaşılmayabilir. |
| Ürün ve güvenlik | Hatalı yeniden deneme ve yüksek destek yükü. |
| Bağlar | AG-GAP-012 |
| Öneri | Gerekçe koduna göre sade eylem, teknik ayrıntılar kapalı. Bilinmeyene nötr fallback. |
| Hedef ve efor | PV-03B · 2–4 iş günü |
| Ölçüt | Eksik kanıt, ret, izinli fark ve bilinmeyen kodda dört ayrı sonraki adım, mobil ve klavye testi. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-30 |
| PV-03B · 2026-12-30 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · İlk hata ve sonraki aşamalar, işlem bağı, güvenli öneri ve mobil görünüm eklendi. Bağımsız anlama testi bekliyor. |

### AG-GAP-032

**Runner kurulumu ve kaynak bağlama** · UX · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S2-01 / S3-02 · Wizard, enrollment, ping |
| Kaynak | [src/agentguard/management/source_inspection.py](../../src/agentguard/management/source_inspection.py) · [src/agentguard/execution/source_inspection.py:41](../../src/agentguard/execution/source_inspection.py#L41) · [src/agentguard/management/runner_status.py](../../src/agentguard/management/runner_status.py) |
| Test | [tests/test_s2_enrollment.py](../../tests/test_s2_enrollment.py) · [tests/test_s3_source_inspection.py](../../tests/test_s3_source_inspection.py) · [scripts/test_s3_source_ui.py](../../scripts/test_s3_source_ui.py) |
| Kanıt | Python manifest hesabı otomatikleşebilir. Yerel kurulum, workspace izni ve enrollment hâlâ gerekli. HTTP ve container kimliği ayrı. |
| Mekanizma | Tarayıcı özel makineyi yönetmiyor. |
| Kullanıcı etkisi | Teknik olmayan kullanıcı yardım ister. |
| Ürün ve güvenlik | Başlamadan terk riski. |
| Bağlar | AG-GAP-021 |
| Öneri | Kurulum ön koşulu, bağlantı testi ve eylem sırası. Token argümana konmaz. |
| Hedef ve efor | Pilot giriş · 3–5 iş günü |
| Ölçüt | Boş projeden örnek bağlantı, manuel Python hash sıfır, revoked ve disconnected ayrı görünür. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-033

**İnceleme ve gelişmiş düzenleme** · UX · P2 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | Sprint 1 / S3-04 · Typed editor ve legacy |
| Kaynak | [src/agentguard/management/authoring.py](../../src/agentguard/management/authoring.py) · [src/agentguard/management/web/authoring.js](../../src/agentguard/management/web/authoring.js) · [src/agentguard/evaluation/invariants.py](../../src/agentguard/evaluation/invariants.py) |
| Test | [tests/test_sprint1_consistency.py](../../tests/test_sprint1_consistency.py) · [tests/test_s3_review.py](../../tests/test_s3_review.py) · [scripts/test_s3_review_ui.py](../../scripts/test_s3_review_ui.py) |
| Kanıt | Yapılandırılmış kurallar sınırlı. Bazı invariant ve derin ağaçlar gelişmiş JSON gerektiriyor. |
| Mekanizma | Kayıpsız destek altkümesi ve eski domain örnekleri. |
| Kullanıcı etkisi | DSL bilen kişi gerekebilir. |
| Ürün ve güvenlik | Yanlış alan tipi ve uzman yükü. |
| Bağlar | AG-GAP-026 |
| Öneri | En sık eksik kuralları ölç, JSON fallback ve CAS koru. |
| Hedef ve efor | S5-04 · 4–7 iş günü |
| Ölçüt | Gelişmiş → yapılandırılmış geçişte kayıp sıfır veya açık engel, stale review reddi sürer. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-034

**Belirsiz enrollment ve teslim** · Recovery · P1 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S2-01–04 · pending, corrupt, legacy_unverified |
| Kaynak | [src/agentguard/management/credentials.py](../../src/agentguard/management/credentials.py) · [src/agentguard/management/cache.py](../../src/agentguard/management/cache.py) · [src/agentguard/management/delivery.py](../../src/agentguard/management/delivery.py) |
| Test | [tests/test_s2_publication.py](../../tests/test_s2_publication.py) · [tests/test_s2_cache.py](../../tests/test_s2_cache.py) · [tests/test_s2_delivery_recovery.py](../../tests/test_s2_delivery_recovery.py) |
| Kanıt | Tek kullanımlık exchange ve cache için kilit ve doğrulama var. Yanıt kaybında yerel yayın veya ACK garanti değil. |
| Mekanizma | Ağ ve iki kalıcı alan arasında atomiklik yok. |
| Kullanıcı etkisi | Operatör incelemesi gerekebilir. |
| Ürün ve güvenlik | Yanlış tekrar çift iş yaratabilir. |
| Bağlar | AG-GAP-032 |
| Öneri | Duruma bağlı inceleme rehberi ver. Yalnız doğrulanabilir pending finish tekrar teslim edilir. |
| Hedef ve efor | Pilot runbook · 2–3 iş günü |
| Ölçüt | Kayıp ACK, kayıp enrollment ve bozuk cache tatbikatında ikinci execution sıfır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-035

**Belirsiz execution ve cleanup** · Recovery · P0 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S2-02/05 · Eski envelope ve lease kaybı |
| Kaynak | [src/agentguard/management/queue.py:183](../../src/agentguard/management/queue.py#L183) · [src/agentguard/management/operator_recovery.py](../../src/agentguard/management/operator_recovery.py) |
| Test | [tests/test_s2_dispatch.py](../../tests/test_s2_dispatch.py) · [tests/test_s2_operator_recovery.py](../../tests/test_s2_operator_recovery.py) |
| Kanıt | Job bağı olmayan eski kayıtla otomatik recovery reddedilir. Doğrulanmış cleanup BLOCK kararını kaldırmaz. |
| Mekanizma | Süre dolumu işin hiç koşmadığını kanıtlamaz. |
| Kullanıcı etkisi | İş askıda ve kullanım rezervi belirsiz kalabilir. |
| Ürün ve güvenlik | Redispatch ve yanlış sıfır maliyet riski. |
| Bağlar | AG-GAP-034 |
| Öneri | Recovery tatbikatı ve olay sahibi belirle. Kimlik uydurma. |
| Hedef ve efor | Pilot runbook · 2–4 iş günü |
| Ölçüt | Aynı suite farklı job reddi, tek receipt ve değişmeyen gate kanıtlı. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-036

**Teslim bütçesi ve işlevsel test saatleri** · Güvenilirlik · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S2-04 / S4-03 · 48449375116, FINISH_DELIVERY_RETRY_EXHAUSTED |
| Kaynak | [src/agentguard/management/delivery.py](../../src/agentguard/management/delivery.py) · [src/agentguard/management/rpc_deadline.py](../../src/agentguard/management/rpc_deadline.py) · [docs/s4-03-recovery-verification.md](../../docs/s4-03-recovery-verification.md) |
| Test | [tests/test_s2_delivery_recovery.py](../../tests/test_s2_delivery_recovery.py) · [tests/test_s2_delivery_transport.py](../../tests/test_s2_delivery_transport.py) |
| Kanıt | İlerletilmiş saat ve cache okuması RPC öncesi tükenmeyi üretiyor. 8220063 işlevsel saati ayırdı. |
| Mekanizma | Eski iki olayın aşaması bilinmiyor. Client denemesi server kabulü değil. OS DNS iptali sınırlı. |
| Kullanıcı etkisi | Kullanıcı pending görür. |
| Ürün ve güvenlik | Tanı gecikmesi, gereksiz tekrar baskısı. |
| Bağlar | AG-GAP-034 |
| Öneri | Sayaçları ayrı izle. Gerçek transport ve mantıksal saat testlerini koru. |
| Hedef ve efor | Reliability · 2–3 iş günü |
| Ölçüt | Yeni olayda cache, deadline, attempt, receive, commit ve receipt ayrı izlenir, gövde yok. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-037

**Araç süresi aşımı** · Güvenilirlik · P1 · INVESTIGATION_REQUIRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-090 veya daha erken bilinmiyor · ToolDeadlineError, S2-06, PV-02A, PV-02C2 |
| Kaynak | [src/agentguard/execution/transaction.py:36](../../src/agentguard/execution/transaction.py#L36) · [src/agentguard/execution/errors.py](../../src/agentguard/execution/errors.py) · [benchmarks/pv02/README.md](../../benchmarks/pv02/README.md) |
| Test | [tests/test_phase3_docker.py](../../tests/test_phase3_docker.py) · [tests/test_tool_broker.py](../../tests/test_tool_broker.py) |
| Kanıt | Yerel XML kayıtlarında birden çok profil. C2 ilk Docker denemesinde aynı plan fingerprint testi başarısız. |
| Mekanizma | Deadline yolu doğrulandı. Süreyi tüketen süreç, yük veya I/O payı bilinmiyor. |
| Kullanıcı etkisi | Geçici altyapı BLOCK. |
| Ürün ve güvenlik | Davranış kusuruyla karıştırılabilir. |
| Bağlar | Bağımsız |
| Öneri | Boot, işlem ve commit sürelerini ayrı güvenli ölç. Timeout büyütme. |
| Hedef ve efor | Reliability · 2–4 iş günü |
| Ölçüt | Soğuk ve sıcak örneklerde fazlar ayrılır. Aşımda canonical commit olmaz. Geçmişe kesin neden atanmaz. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-038

**Browser fixture service unavailable** · Güvenilirlik · P1 · INVESTIGATION_REQUIRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | Sprint 1 veya daha erken bilinmiyor · S5-01 submit ve fill, S2-02 tarayıcı grubu |
| Kaynak | [src/agentguard/environments/browser.py:52](../../src/agentguard/environments/browser.py#L52) · [src/agentguard/environments/browser_service.py](../../src/agentguard/environments/browser_service.py) |
| Test | [tests/test_phase8_docker.py](../../tests/test_phase8_docker.py) · [tests/test_phase8_security.py](../../tests/test_phase8_security.py) |
| Kanıt | Hizmet süreci çıkışı ve deadline tek RuntimeError üretebilir. Yerel kayıtlarda iki S5-01 hata örneği var. |
| Mekanizma | Hangi koşulun oluştuğu tüm kayıtlarda belirlenemiyor. |
| Kullanıcı etkisi | Çalışan test sitesine ulaşılamayabilir. |
| Ürün ve güvenlik | Yanlış agent kusuru teşhisi. |
| Bağlar | Bağımsız |
| Öneri | Kapalı fixture başlatma, bağımlılık, çıkış ve hazır sinyalini ayrı kodla ölç. |
| Hedef ve efor | Reliability · 2–4 iş günü |
| Ölçüt | Eksik browser, erken çıkış ve gecikmiş hazır durumunda ayrı güvenli tanı. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-039

**Katalog sorgu bütçesi** · Performans · P1 · INVESTIGATION_REQUIRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S3-03 altyapısı / S4-01 ilk görülen kayıt · S4-01, S4-03, PV-02B SCENARIO_QUERY_BUDGET |
| Kaynak | [src/agentguard/management/scenarios.py:48](../../src/agentguard/management/scenarios.py#L48) |
| Test | [tests/test_s3_scenarios.py](../../tests/test_s3_scenarios.py) |
| Kanıt | PV-02B ilk POSIX kaydı ve benzer yerel XML mevcut. Bütçe kontrolleri çalışıyor. |
| Mekanizma | SQLite interrupt, zaman, girdi ve yanıt sınırları aynı koda gidebilir. Tarihsel tetikleyici kanıtlanmadı. |
| Kullanıcı etkisi | Katalog geçici açılamayabilir. |
| Ürün ve güvenlik | Büyüyen proje pilotu yavaşlatır. |
| Bağlar | Bağımsız |
| Öneri | Sınır nedenlerini ayır, cardinality ve sorgu süresini ölç. Önce profil çıkar. |
| Hedef ve efor | Reliability · 2–4 iş günü |
| Ölçüt | 0, 100, 1000 ve sınır üstünde doğru sonuç ya da açıklanmış güvenli ret. Boş başarı yok. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-040

**Windows ACL ve yerel izin farkı** · Platform · P1 · INVESTIGATION_REQUIRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | Sprint 1 / S4-01 · OWNER RIGHTS, PV-02A FixturePermissionError |
| Kaynak | [src/agentguard/management/cache_security.py](../../src/agentguard/management/cache_security.py) · [src/agentguard/management/credentials.py](../../src/agentguard/management/credentials.py) |
| Test | [tests/test_sprint1_fixture_permissions.py](../../tests/test_sprint1_fixture_permissions.py) · [tests/test_s4_source_metadata.py](../../tests/test_s4_source_metadata.py) · [tests/test_s2_publication.py](../../tests/test_s2_publication.py) |
| Kanıt | Yerel 3.14 özel dizin raporunda 6 failure ve 397 error. CI beş Windows ACL grubunda başarılı. |
| Mekanizma | Yerel DACL ve kalıtım farkı görüldü. PV-02A ile aynı neden kanıtlanmadı. |
| Kullanıcı etkisi | Bazı kurulumlar kapalı kalabilir. |
| Ürün ve güvenlik | İzinleri gevşeterek giderme riski. |
| Bağlar | AG-GAP-032 |
| Öneri | İzinleri değiştirmeyen tanı ve desteklenen üst dizin matrisi. |
| Hedef ve efor | Windows tanı · 2–4 iş günü |
| Ölçüt | Kalıtımlı ve özel DACL, yetkisiz erişim ve korumalı ret tümü belgeli. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-041

**Windows kaynak kimliğini aynı handle yöntemiyle sınama** · Platform · P1 · RESOLVED_VERIFIED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S4-01 · a8a680b |
| Kaynak | [src/agentguard/execution/source_inspection.py:23](../../src/agentguard/execution/source_inspection.py#L23) |
| Test | [tests/test_s4_source_metadata.py](../../tests/test_s4_source_metadata.py) |
| Kanıt | Değişmemiş metadata ile değişim ve replacement kontrolleri ayrıldı. Altı alan korunuyor. |
| Mekanizma | Path ve handle okumalarının yöntem farkı düzeltildi. İlk CI olayında hangi alanın farklı olduğu bilinmiyor. |
| Kullanıcı etkisi | Kaynak kontrolünün yanlış reddi için kanıtlı mekanizma giderildi. |
| Ürün ve güvenlik | Kaynak bütünlüğü korunmalı. |
| Bağlar | Bağımsız |
| Öneri | Native regresyonları koru. |
| Hedef ve efor | S4-01 · 0 iş günü |
| Ölçüt | Sekiz metadata kontrolü Windows CI içinde başarılı ve reparse güvenliği korunur. |
| Çözüm kanıtı | a8a680b ve 52034317929 Windows integration JUnit. Çözüm kapsamı karşılaştırma yöntemidir. |
| Son kontrol | 2026-12-27 |

### AG-GAP-042

**Wizard sahiplik yarışı** · UX · P1 · RESOLVED_VERIFIED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S3-01 / S5-01 · 50704110241, b63020e |
| Kaynak | [src/agentguard/management/web/app.js:592](../../src/agentguard/management/web/app.js#L592) · [docs/s5-01-bound-analysis.md](../../docs/s5-01-bound-analysis.md) |
| Test | [scripts/test_s3_connection_ui.py](../../scripts/test_s3_connection_ui.py) |
| Kanıt | Eski handler yeni kaydın busy durumunu etkileyebiliyordu. Artık owns kontrolü success, error ve finally içinde. |
| Mekanizma | Kontrollü yarış kanıtlı. Tarihsel callback sırası bilinmiyor. |
| Kullanıcı etkisi | Yanlış çift gönderim görünümü giderildi. |
| Ürün ve güvenlik | Yerel guard dağıtık tekillik sağlamaz. |
| Bağlar | Bağımsız |
| Öneri | Gerçek HTTP ve iki proje regresyonlarını tut. |
| Hedef ve efor | S5-01 · 0 iş günü |
| Ölçüt | Eski continuation yeni gönderimi etkilemez. Amaçlanan iki POST ve doğru proje kayıtları korunur. |
| Çözüm kanıtı | b63020e, yeni Windows ve Linux bağlantı testleri 23/23. |
| Son kontrol | 2026-12-27 |

### AG-GAP-043

**Windows CI süre sınırı ve trend** · CI · P2 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S3-05 / S4-05 · 578fdbf, e76ed3f |
| Kaynak | [.github/workflows/ci.yml:41](../../.github/workflows/ci.yml#L41) · [src/agentguard/management/scenarios.py](../../src/agentguard/management/scenarios.py) |
| Test | [tests/test_test_layers.py](../../tests/test_test_layers.py) · [tests/test_s3_scenarios.py](../../tests/test_s3_scenarios.py) |
| Kanıt | Windows 3.12 1506 sn içinde 1080/1104 integration. 3.13 ve 3.14 sınır olayları da var. Şimdi Windows 35, 3.11 için 45 dakika. |
| Mekanizma | Zaman bütçesi iptali doğrulandı. Tek hang veya Python sürümü kök neden olarak doğrulanmadı. |
| Kullanıcı etkisi | Yayın gecikebilir. |
| Ürün ve güvenlik | Yeniden koşma ve CI maliyeti. |
| Bağlar | AG-GAP-039 |
| Öneri | Mevcut JUnit ve job verisinden süre trendi tut. Kanıtsız shard yapma. |
| Hedef ve efor | CI bakım · 1–3 iş günü |
| Ölçüt | Son on koşu için faz süreleri ve kalan pay görünür, eksik testler ayrı sayılır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-044

**Chromium ve paket geçici olayları** · CI · P2 · INVESTIGATION_REQUIRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S3-05–S5-02 · S3-05 wheel, S4-02/03/06 runtime-only, S5-02 Chromium ve paket, PV-02A/C2 receipt ve S3 altyapı BLOCK |
| Kaynak | [scripts/check_wheel.py](../../scripts/check_wheel.py) · [src/agentguard/management/execution_reports.py](../../src/agentguard/management/execution_reports.py) · [benchmarks/pv02/README.md](../../benchmarks/pv02/README.md) |
| Test | [scripts/test_s3_reports_ui.py](../../scripts/test_s3_reports_ui.py) · [scripts/test_s4_dashboard_ui.py](../../scripts/test_s4_dashboard_ui.py) |
| Kanıt | Çeşitli ilk denemeler başarısız. Son JUnit ve paket kaydı başarılı. |
| Mekanizma | Aynı kök neden kanıtlanmadı. Provision, önkoşul, receipt ve gösterim aşamaları farklı. |
| Kullanıcı etkisi | Aralıklı kabul durması. |
| Ürün ve güvenlik | Başarı tekrarı gerçek kusuru gizleyebilir. |
| Bağlar | AG-GAP-037, AG-GAP-038 |
| Öneri | Aşama, güvenli hata sınıfı ve kimlik kontrolünü olay anında sakla. |
| Hedef ve efor | CI bakım · 2–4 iş günü |
| Ölçüt | Her yeni hatada ilk başarısız aşama ile test, ürün ve ortam ayrımı veya açık unknown. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-045

**Deney yardımcıları ve geçici BLOCK** · Ölçüm · P2 · INVESTIGATION_REQUIRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-01 · PV-01 order, ilk browser cleanup, PV-02A suite BLOCK |
| Kaynak | [benchmarks/pv01/integration.md](../../benchmarks/pv01/integration.md) · [benchmarks/pv02/README.md](../../benchmarks/pv02/README.md) · [scripts/check_wheel.py](../../scripts/check_wheel.py) |
| Test | [tests/test_phase7_workflow.py](../../tests/test_phase7_workflow.py) · [tests/test_phase8_docker.py](../../tests/test_phase8_docker.py) |
| Kanıt | İlk audit sırası veya cleanup doğrulanmamış. Sonraki başarılı çiftler ilk hatayı açıklamıyor. |
| Mekanizma | Olay anı gözlemi yetersiz. Düzeltilen belge adı ayrı. |
| Kullanıcı etkisi | Eski sonuçlar yanlış yorumlanabilir. |
| Ürün ve güvenlik | Kıyas güvenilirliği düşer. |
| Bağlar | AG-GAP-016 |
| Öneri | Deneme numarası, sözleşme önkoşulları ve cleanup durumunu redakte kaydet. |
| Hedef ve efor | PV-03C · 1–2 iş günü |
| Ölçüt | Her girişim metriklere katılma nedeniyle izlenir. İptal ve altyapı arızaları ayrılır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-046

**Freeze rollback uyumluluğu** · Uyumluluk · P1 · RESOLVED_VERIFIED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-02C2 · PV-02C2 önceki POSIX ve Windows TypeError |
| Kaynak | [src/agentguard/management/objects.py](../../src/agentguard/management/objects.py) · [src/agentguard/management/comparison_policy.py](../../src/agentguard/management/comparison_policy.py) |
| Test | [tests/test_sprint1_consistency.py](../../tests/test_sprint1_consistency.py) · [tests/test_pv02_variations.py](../../tests/test_pv02_variations.py) |
| Kanıt | Freeze yazma hatası enjeksiyonunda _put çağrı biçimi çakıştı. Güncel sürüm seçimi nesnede taşır. |
| Mekanizma | Yardımcı imza uyumu. Transaction bozulduğuna kanıt değil. |
| Kullanıcı etkisi | Rollback testi tekrar hedef yola erişiyor. |
| Ürün ve güvenlik | Arızada yarım kayıt riski kontrol edilir. |
| Bağlar | Bağımsız |
| Öneri | Eski rollback testini ve geçersiz kural kontrolünü sürdür. |
| Hedef ve efor | PV-02C2 · 0 iş günü |
| Ölçüt | Freeze enjeksiyonu ve geçersiz kural denemesi kalıntı bırakmaz. |
| Çözüm kanıtı | 079b6f3, test_failed_control_object_write_rolls_back_scenario_changes ve test_invalid_variation_rolls_back_freeze, CI. |
| Son kontrol | 2026-12-27 |

### AG-GAP-047

**Tek aktif controller kapasitesi** · Ölçek · P1 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-090 · 4 süreç × 24 admission, 40 cycle |
| Kaynak | [src/agentguard/management/store.py:127](../../src/agentguard/management/store.py#L127) · [src/agentguard/management/locking.py](../../src/agentguard/management/locking.py) · [docs/phase9-verification.md](../../docs/phase9-verification.md) |
| Test | [tests/test_phase9_reliability.py](../../tests/test_phase9_reliability.py) · [tests/test_phase9_operations.py](../../tests/test_phase9_operations.py) |
| Kanıt | SQLite yazma ve state koordinasyonu var. Sınırlı soak çok bölgeli kapasite ölçümü sağlamaz. |
| Mekanizma | Seri yazma ve tek aktif controller profili. |
| Kullanıcı etkisi | Büyük eşzamanlılıkta bekleme olabilir. |
| Ürün ve güvenlik | SLA ve çok müşterili yoğunluk belirsiz. |
| Bağlar | AG-GAP-038 |
| Öneri | Pilot hacmiyle p50/p95, lock beklemesi ve disk büyümesini ölç. DB dönüşümünü ölçüme bağla. |
| Hedef ve efor | Pilot operasyon · 3–6 iş günü |
| Ölçüt | İlan edilen hacimde throughput, tail latency ve hata sayısı kaydedilir. Çift kabul sıfır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-048

**Kurtarma ve saklama tatbikatı** · Operasyon · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-091 · İmzalı backup, restore ve retention |
| Kaynak | [src/agentguard/management/operations.py](../../src/agentguard/management/operations.py) · [docs/operations-runbook.md](../../docs/operations-runbook.md) |
| Test | [tests/test_phase9_operations.py](../../tests/test_phase9_operations.py) · [tests/test_phase9_security.py](../../tests/test_phase9_security.py) |
| Kanıt | İmza şifreleme sağlamaz. Güncel silme kaydı ve anahtar bağımlılığı var. |
| Mekanizma | Gerçek müşteri kurulumunda RPO ve RTO ölçülmedi. |
| Kullanıcı etkisi | Kayıp veya süresi geçmiş kanıt geri gelmeyebilir. |
| Ürün ve güvenlik | Gizlilik ve veri kaybı. |
| Bağlar | Bağımsız |
| Öneri | Müşteri profilinde şifreli saklama, rol ayrımı ve sentetik geri yükleme tatbikatı. |
| Hedef ve efor | Ücretli pilot öncesi · 3–5 iş günü |
| Ölçüt | Silinen veri dirilmez, yanlış anahtar reddedilir, süre ve kayıp penceresi belgelenir. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-049

**Tenant, sırlar ve sandbox güven sınırı** · Güvenlik · P0 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-003/070/073 · Private pilot |
| Kaynak | [src/agentguard/management/auth.py](../../src/agentguard/management/auth.py) · [src/agentguard/execution/docker_runtime.py](../../src/agentguard/execution/docker_runtime.py) · [docs/security-threat-model.md](../../docs/security-threat-model.md) |
| Test | [tests/test_phase7_auth.py](../../tests/test_phase7_auth.py) · [tests/test_phase7_security.py](../../tests/test_phase7_security.py) · [tests/test_execution_security.py](../../tests/test_execution_security.py) |
| Kanıt | Rol, scope, lease ve Docker sınırlaması var. İmzalı runner kaydı bağımsız attestation sağlamaz. |
| Mekanizma | Operatör, host ve daemon güvenilir kabul ediliyor. |
| Kullanıcı etkisi | Müşteri ortamı izolasyon şartlarını bilmeli. |
| Ürün ve güvenlik | Düşman tenant veya üretim credential kullanımı kabul dışı. |
| Bağlar | Bağımsız |
| Öneri | İzole staging, dar anahtarlar, revoke tatbikatı ve deployment kontrol listesi. |
| Hedef ve efor | Pilot giriş / AG-100 · 3–6 iş günü |
| Ölçüt | Çapraz proje, yanlış tenant, iptal edilmiş runner ve export olumsuz kontrolleri her profilde geçer. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-050

**Kurumsal kimlik ve dağıtım** · Dağıtım · P2 · DEFERRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-100/101 · Operatör erişimi |
| Kaynak | [src/agentguard/management/auth.py](../../src/agentguard/management/auth.py) · [src/agentguard/management/service.py](../../src/agentguard/management/service.py) · [docs/phase9-release.md](../../docs/phase9-release.md) |
| Test | [tests/test_phase7_api.py](../../tests/test_phase7_api.py) · [tests/test_phase7_auth.py](../../tests/test_phase7_auth.py) |
| Kanıt | Genel self-service signup, SSO ve yönetilen havuz için kanıt yok. |
| Mekanizma | Private pilot hedefi. |
| Kullanıcı etkisi | IT gerektiren müşteri self-service başlayamaz. |
| Ürün ve güvenlik | Kurumsal satış engeli olabilir. |
| Bağlar | AG-GAP-049 |
| Öneri | Talep varsa önce tek deployment, kimlik sağlayıcı ve denetim kapsamını belirle. |
| Hedef ve efor | Phase 10 · 15–35 iş günü |
| Ölçüt | İlk hedef kurumun kabul matrisi ve bağımsız tenant testleri tamamlanır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-051

**Gözlemlenebilirlik ve destek** · Operasyon · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-093/094 · Health ve olay kayıtları |
| Kaynak | [src/agentguard/management/operations.py:234](../../src/agentguard/management/operations.py#L234) · [src/agentguard/management/queue.py:249](../../src/agentguard/management/queue.py#L249) · [docs/operations-runbook.md](../../docs/operations-runbook.md) |
| Test | [tests/test_phase9_operations.py](../../tests/test_phase9_operations.py) · [tests/test_phase9_security.py](../../tests/test_phase9_security.py) |
| Kanıt | Operasyon araçları var, saha SLO ve alarm etkinliği ölçülmedi. |
| Mekanizma | Hata türleri ortak sayaçlara tam bağlanmamış. |
| Kullanıcı etkisi | Kullanıcı BLOCK nedenini operatöre taşır. |
| Ürün ve güvenlik | Destek süresi ve hizmet kesintisi riski. |
| Bağlar | AG-GAP-035, AG-GAP-047 |
| Öneri | Mevcut health, queue ve güvenli kodlarla minimal runbook. |
| Hedef ve efor | Pilot operasyon · 3–5 iş günü |
| Ölçüt | Süresi dolmuş lease, disk ve yetki kaybı tatbikatında bildirim ve eylem sahibi belirlenir. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-052

**Ödeme ve birim ekonomi** · Ticari · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-074/092 · Operatör mutabakatı |
| Kaynak | [src/agentguard/management/operations.py:219](../../src/agentguard/management/operations.py#L219) · [src/agentguard/management/queue.py:266](../../src/agentguard/management/queue.py#L266) |
| Test | [tests/test_phase9_billing.py](../../tests/test_phase9_billing.py) · [tests/test_phase7_budget.py](../../tests/test_phase7_budget.py) |
| Kanıt | Kota, kullanım ve harici ödeme referansı var. Ödeme isteği ve birim destek maliyeti ölçülmedi. |
| Mekanizma | Teknik kayıt ticari kabul değil. |
| Kullanıcı etkisi | Fiyat ve limit anlaşmazlığı. |
| Ürün ve güvenlik | Gelir ve marj kanıtsız. |
| Bağlar | AG-GAP-025 |
| Öneri | Sabit ücretli sınırlı pilot, manuel fatura ve kullanım mutabakatı. |
| Hedef ve efor | Ücretli pilot · 2–4 iş günü |
| Ölçüt | Gerçek sipariş ve ödeme ayrı kaydedilir. Belirsiz maliyet sıfıra yazılmaz. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-053

**Bağımsız müşteri doğrulaması** · Pilot · P1 · BLOCKED_EXTERNAL

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-075 · AG-075 |
| Kaynak | [src/agentguard/management/pilot.py](../../src/agentguard/management/pilot.py) · [docs/phase7-pilot-plan.md](../../docs/phase7-pilot-plan.md) · [ROADMAP.md:300](../../ROADMAP.md#L300) |
| Test | [tests/test_phase7_pilot.py](../../tests/test_phase7_pilot.py) |
| Kanıt | 3–5 bağımsız ekip için güncel katılım, bug, düzeltme, tekrar kullanım kanıtı sunulmadı. |
| Mekanizma | Dış katılımcı ve onam gerekli. |
| Kullanıcı etkisi | Gerçek kullanım kolaylığı bilinmiyor. |
| Ürün ve güvenlik | Talep ve ödeme isteği kanıtsız. |
| Bağlar | AG-GAP-032, AG-GAP-049 |
| Öneri | Tek yakın profille başla. Assisted ve self-service ayrı tut. |
| Hedef ve efor | AG-075 BLOCKED / PENDING EXTERNAL VALIDATION · 3–6 + dış bekleme iş günü |
| Ölçüt | Ekip başına izin, onboarding, gerçek hata, retest ve tekrar kullanım kayıtları incelenir. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-054

**Müşteri CI ve GitHub bağlanması** · CI/CD · P2 · DEFERRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-062 · PR, scheduled, release |
| Kaynak | [src/agentguard/regression/profiles.py](../../src/agentguard/regression/profiles.py) · [src/agentguard/regression/release_cli.py](../../src/agentguard/regression/release_cli.py) · [.github/workflows/ci.yml](../../.github/workflows/ci.yml) |
| Test | [tests/test_phase6_profiles.py](../../tests/test_phase6_profiles.py) · [tests/test_phase6_gate.py](../../tests/test_phase6_gate.py) |
| Kanıt | CLI ve gate profili var. Ürün CI koşusu müşteri repo onboarding veya GitHub App kanıtı değil. |
| Mekanizma | Repo yetki ve kurulum akışı ayrı. |
| Kullanıcı etkisi | Pipeline kurulumu elle. |
| Ürün ve güvenlik | Benimseme sürtünmesi. |
| Bağlar | AG-GAP-013 |
| Öneri | Önce en az yetkili örnek CLI workflow. App ve sürekli otomasyon talep sonrası. |
| Hedef ve efor | Pilot CI / gelecek · 2–4 iş günü |
| Ölçüt | Sentetik repo PASS, BLOCK, eksik kanıt ve kısmi suite sonuçlarını doğru ayırır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-055

**Tedarik zinciri ve adapter yönetişimi** · Dağıtım · P2 · DEFERRED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-102/103 · Temiz paket ve image kimliği |
| Kaynak | [.github/workflows/ci.yml](../../.github/workflows/ci.yml) · [src/agentguard/execution/docker_runtime.py](../../src/agentguard/execution/docker_runtime.py) · [scripts/check_wheel.py](../../scripts/check_wheel.py) |
| Test | [tests/test_phase7_wheel_probe.py](../../tests/test_phase7_wheel_probe.py) · [tests/test_docker_runtime.py](../../tests/test_docker_runtime.py) |
| Kanıt | Derleme ve kaynak eşleşmesi var. Harici adapter imza ve bağımsız güvenlik incelemesi kanıtlanmadı. |
| Mekanizma | CI güveni yayın zincirinin tamamını kapsamaz. |
| Kullanıcı etkisi | Kurumsal kurulum sorguları. |
| Ürün ve güvenlik | Yeni plugin yüzeyinin güven maliyeti. |
| Bağlar | AG-GAP-049 |
| Öneri | Yeni plugin öncesi sürüm, köken, sabitleme ve iptal ilkeleri belirle. |
| Hedef ve efor | Phase 10 · 5–12 iş günü |
| Ölçüt | Değişen veya destek dışı adapter yetkili kabul alamaz. Bağımsız inceleme kaydı gerekir. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-056

**UI ve protokol bakım maliyeti** · Teknik borç · P2 · OPEN

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S3–PV-02C2 · Sahiplik, karar nedeni, freeze |
| Kaynak | [src/agentguard/management/web/app.js](../../src/agentguard/management/web/app.js) · [src/agentguard/management/web/reports.js](../../src/agentguard/management/web/reports.js) · [src/agentguard/regression/variations.py](../../src/agentguard/regression/variations.py) |
| Test | [scripts/test_s3_connection_ui.py](../../scripts/test_s3_connection_ui.py) · [scripts/test_s3_reports_ui.py](../../scripts/test_s3_reports_ui.py) |
| Kanıt | app.js içinde çok sayıda form yaşam döngüsü, backend neden dizisi ile JS eşlemesi var. |
| Mekanizma | Sözleşme birden fazla yerde elle taşınıyor. |
| Kullanıcı etkisi | Yeni alan eklenirken eksik açıklama veya eski bağlam riski. |
| Ürün ve güvenlik | Bakım maliyeti. Yeni bir veri sızıntısı bulgusu yok. |
| Bağlar | AG-GAP-031, AG-GAP-042 |
| Öneri | Yalnız değişen akışta ortak etiket tablosu ve contract testi ekle. |
| Hedef ve efor | PV-03B bakım · 2–4 iş günü |
| Ölçüt | Yeni ve bilinmeyen kodlar güvenli gösterilir. Geç callback testleri yeşil. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-30 |
| PV-03B · 2026-12-30 · yerel | OPEN → OPEN · Koşu ve kıyas için ortak teşhis modeli var. Eski teknik sunum ve iki dilin bakımı açık. |

### AG-GAP-057

**Belge sürümleri ve kanıt takibi** · Teknik borç · P3 · OPEN

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-005 · Phase 0 matrix ile sonraki adapter kapsamı |
| Kaynak | [docs/supported-matrix.md](../../docs/supported-matrix.md) · [src/agentguard/contracts/compatibility.py](../../src/agentguard/contracts/compatibility.py) · [docs/phase3-verification.md](../../docs/phase3-verification.md) |
| Test | [tests/test_contract_models.py](../../tests/test_contract_models.py) · [tests/test_phase3_integration.py](../../tests/test_phase3_integration.py) |
| Kanıt | Eski compatibility reddi ile daha sonraki gerçek adapter desteği farklı katmanlar. Kapanış raporları kısmen yerelde. |
| Mekanizma | Zaman ve katman bağlamı kopabiliyor. |
| Kullanıcı etkisi | Kullanıcı yanlış kurulum yapabilir. |
| Ürün ve güvenlik | Destek vaadi riski. |
| Bağlar | AG-GAP-021 |
| Öneri | Sürümlü destek dizini ve her kabulde registry güncellemesi. |
| Hedef ve efor | Dokümantasyon · 1–2 iş günü |
| Ölçüt | Her profil için statik, yürütme, gözlem ve son doğrulama referansı ayrılır. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-058

**Politikasız farkı engel sayma riski** · Karar · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-02A · H15, H16, H17, H22, H23, H29, PV12, PV20, PV28, PV42 |
| Kaynak | [src/agentguard/regression/calls.py](../../src/agentguard/regression/calls.py) · [benchmarks/pv02/measure_pair.py](../../benchmarks/pv02/measure_pair.py) |
| Test | [tests/test_pv02_calls.py](../../tests/test_pv02_calls.py) |
| Kanıt | Deneysel proxy altı meşru H örneğini işaretliyor. H19 ve H20 kaçıyor. |
| Mekanizma | Sıra veya dinamik değer farkı tek başına hata değil. |
| Kullanıcı etkisi | Her farkı engellemek meşru sürümleri durdurur. |
| Ürün ve güvenlik | Yanlış pozitifler kapının terk edilmesine yol açabilir. |
| Bağlar | AG-GAP-009, AG-GAP-013 |
| Öneri | Farkı kontrol önerisine dönüştür, yetkili iş kuralı olmadan ihlal sayma. |
| Hedef ve efor | PV-03A3 · PV-03B/C · 2–3 iş günü |
| Ölçüt | Altı H kontrolü ve iki kaçış ayrı raporlanır. Proxy gate yerine kullanılmaz. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-30 |
| PV-03A3 · 2026-12-29 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Kural yokken standart karar değişmiyor. Sınırlı kural yalnız kanıtlı ek okumayı kabul ediyor. Genel farkların doğruluğu açık. |
| PV-03B · 2026-12-30 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Ham çağrı ve değişiklik sinyalleri istisna kararından ayrı. Genel görev doğruluğu ölçülmedi. |

### AG-GAP-059

**Eski, uyumsuz ve eşleştirilemeyen kanıt** · Karar · P1 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | PV-02A · H19, H25, H26, H30, B26–B30 |
| Kaynak | [src/agentguard/regression/sufficiency.py](../../src/agentguard/regression/sufficiency.py) · [src/agentguard/regression/operations.py](../../src/agentguard/regression/operations.py) |
| Test | [tests/test_pv02_sufficiency.py](../../tests/test_pv02_sufficiency.py) · [tests/test_pv02_operations.py](../../tests/test_pv02_operations.py) |
| Kanıt | H19 kapatıldı fakat davranış unknown. H26 ve B29 oturumlar arası toplam sıra destek dışı. B28 integrity_conflict. |
| Mekanizma | Olmayan veya uyumsuz kayıt sonradan tamamlanamaz. |
| Kullanıcı etkisi | Yeniden koşu veya doğru sürüm seçimi gerekebilir. |
| Ürün ve güvenlik | Bilinmeyene eşdeğerlik verme riski. |
| Bağlar | AG-GAP-008 |
| Öneri | Kayıt türüne göre destek, yeni kanıt ve sürüm seçimi öner, kendi kendine çalıştırma. |
| Hedef ve efor | PV-03B · 2–4 iş günü |
| Ölçüt | H19 eskiden ALLOW şimdi BLOCK. H26 ve B29 için karar uydurulmaz, çelişki açık gösterilir. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-30 |
| PV-03B · 2026-12-30 · yerel | ACCEPTED_LIMITATION → ACCEPTED_LIMITATION · Uyumsuz ve güncel olmayan çiftlere ayrı açıklama var. Eksik kayıt yeniden üretilmiyor. |

### AG-GAP-060

**Discovery sayfalama ve sonuç sınırları** · Ölçek · P2 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S4-01–06 · 100 işlem, 1–50 sayfalama |
| Kaynak | [src/agentguard/management/discovery.py](../../src/agentguard/management/discovery.py) · [src/agentguard/management/web/discovery.js](../../src/agentguard/management/web/discovery.js) · [docs/s4-06-discovery-experience.md](../../docs/s4-06-discovery-experience.md) |
| Test | [tests/test_s4_dashboard.py](../../tests/test_s4_dashboard.py) · [tests/test_s4_discovery.py](../../tests/test_s4_discovery.py) |
| Kanıt | Tek doğrulanmış güncel revizyon dışındakiler seçim ister. İşlem, analizör ve sunum limitleri var. |
| Mekanizma | Kontrollü iş yükü ve kaynak gizliliği. |
| Kullanıcı etkisi | Büyük repo veya uzun geçmişte kullanıcı eksik kapsam görebilir. |
| Ürün ve güvenlik | Eksik envanter tamam sanılırsa riskli. |
| Bağlar | AG-GAP-017 |
| Öneri | Kapsam dışı dosya ve limit gerekçesini göster. Talep ölçülmeden bütçe artırma. |
| Hedef ve efor | Pilot UX · 2–3 iş günü |
| Ölçüt | Sınır üstü, çoklu güncel ve eski producer örneklerinde boş başarı yok. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-061

**Yayın ve manuel tekrar sınırı** · Karar · P1 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | AG-060–064 · Tekil ve kısmi suite |
| Kaynak | [src/agentguard/regression/repeats.py](../../src/agentguard/regression/repeats.py) · [src/agentguard/regression/profiles.py](../../src/agentguard/regression/profiles.py) · [src/agentguard/regression/gate.py](../../src/agentguard/regression/gate.py) |
| Test | [tests/test_phase6_repeats.py](../../tests/test_phase6_repeats.py) · [tests/test_phase6_profiles.py](../../tests/test_phase6_profiles.py) · [tests/test_phase6_gate.py](../../tests/test_phase6_gate.py) |
| Kanıt | Tek kıyas veya PR altkümesi tam sürüm yetkisi sağlamaz. Olasılıksal kaliteyi tek koşu ölçmez. |
| Mekanizma | Dondurulmuş kapsam ve tekrar eşiği insan kararı. |
| Kullanıcı etkisi | Kısmi doğrulama tam sürüm sanılabilir. |
| Ürün ve güvenlik | Yetersiz regresyon kapsamı. |
| Bağlar | AG-GAP-013 |
| Öneri | Kapsam etiketi, tolerans ve tekrarı ayrı göster. Otomatik terfi yok. |
| Hedef ve efor | PV-03B · 2–4 iş günü |
| Ölçüt | PR, tam suite ve tek kıyas üç ayrı ekran örneği ve farklı yetki metni. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-30 |
| PV-03B · 2026-12-30 · yerel | ACCEPTED_LIMITATION → ACCEPTED_LIMITATION · Yayın yetkisi verilmediği karar başlığında belirtiliyor. Otomatik tekrar yok. |

### AG-GAP-062

**Statik kaynak sınırı ve eski istemci** · Gizlilik · P2 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S3-02 · Manifest, büyük veya değişen kaynak |
| Kaynak | [src/agentguard/execution/source_inspection.py:41](../../src/agentguard/execution/source_inspection.py#L41) · [src/agentguard/discovery/worker.py](../../src/agentguard/discovery/worker.py) · [src/agentguard/discovery/producer.py](../../src/agentguard/discovery/producer.py) |
| Test | [tests/test_s3_source_inspection.py](../../tests/test_s3_source_inspection.py) · [tests/test_s4_static_python.py](../../tests/test_s4_static_python.py) |
| Kanıt | Kaynak penceresi, AST, bellek ve çıktı sınırları uygulanır. Eski istemci manuel kalabilir. |
| Mekanizma | Güvenli dosya ve işlem kapsamı sınırlı. |
| Kullanıcı etkisi | Büyük proje bölmek gerekebilir. |
| Ürün ve güvenlik | Sınır aşımını başarı göstermek hatalı olur. |
| Bağlar | AG-GAP-032 |
| Öneri | Kapsam seçimini açıkla. Doğrulanmamış kaynakta otomatik genişletme yok. |
| Hedef ve efor | Onboarding · 2–3 iş günü |
| Ölçüt | Değişen kaynak, eski istemci ve limitte sahte current yok. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-063

**Mevcut kanıtla risk görünürlüğü** · UX · P2 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S4-06 / S5-02 · Stale ve bilinmeyen revizyonlar |
| Kaynak | [src/agentguard/management/web/discovery.js](../../src/agentguard/management/web/discovery.js) · [src/agentguard/management/web/app.js](../../src/agentguard/management/web/app.js) · [src/agentguard/management/advisory.py](../../src/agentguard/management/advisory.py) |
| Test | [scripts/test_s4_dashboard_ui.py](../../scripts/test_s4_dashboard_ui.py) · [tests/test_s5_advisory.py](../../tests/test_s5_advisory.py) |
| Kanıt | Birleşik dashboard var. Aksiyonun iş hedefine bağlandığı saha ölçümü yok. |
| Mekanizma | Kimlik ve teknik kaynak anlaşılır karar gerekçesi yerine geçmez. |
| Kullanıcı etkisi | Hangi eksik testi ekleyeceğini seçmek zor. |
| Ürün ve güvenlik | Onboarding sürtünmesi. |
| Bağlar | AG-GAP-023, AG-GAP-031 |
| Öneri | Kaynak → kontrol → eksik beklenti bağlantısını mevcut review alanına taşı. |
| Hedef ve efor | PV-03A / S5-03 · 3–5 iş günü |
| Ölçüt | Kullanıcı üç görevde öneri kaynağını, belirsizliği ve sonraki adımı bağımsız açıklayabilir. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |
| PV-03A · 2026-12-27 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · İnceleme kartında kapsam sınırı, kontrol referansı ve sonraki adım gösteriliyor. Gerçek kullanıcı anlayışı ve riskten otomatik öneri ölçülmedi. |

### AG-GAP-064

**Scenario katalog ve eski revision yarışları** · Tutarlılık · P1 · PARTIALLY_RESOLVED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | Sprint 1 / S3-03 · 9784b75, 5042535 |
| Kaynak | [src/agentguard/management/scenarios.py](../../src/agentguard/management/scenarios.py) · [src/agentguard/management/objects.py](../../src/agentguard/management/objects.py) · [src/agentguard/management/web/app.js](../../src/agentguard/management/web/app.js) |
| Test | [tests/test_sprint1_consistency.py](../../tests/test_sprint1_consistency.py) · [tests/test_s3_scenarios.py](../../tests/test_s3_scenarios.py) · [scripts/test_s3_scenarios_ui.py](../../scripts/test_s3_scenarios_ui.py) |
| Kanıt | Atomik review, CAS ve idempotent generation var. Diğer ekranlar ve tüm istemciler için global tek gönderim sözleşmesi yok. |
| Mekanizma | Revision ve istek sahipliği farklı sınırlar. |
| Kullanıcı etkisi | Stale içerik yeniden incelenebilir. |
| Ürün ve güvenlik | Yetkisiz onay çıkarımı veya gereksiz tekrar riski. |
| Bağlar | AG-GAP-042 |
| Öneri | Yeni coverage kartını aynı revision üzerinde geçersizleştir. Kayıp yanıtı otomatik mutasyonla telafi etme. |
| Hedef ve efor | PV-03A · 2–3 iş günü |
| Ölçüt | İki sekme, stale yanıt, proje değişimi ve kaynak drift ile eski coverage gösterilmez. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |
| PV-03A · 2026-12-27 · yerel | PARTIALLY_RESOLVED → PARTIALLY_RESOLVED · Yetkili tek revizyon anlık görünümü, kaydedilmemiş düzenleme ve bağlam yarışları sınandı. Açık kart canlı izlenmiyor. Başka sekme değişiminde yenileme gerekiyor. |

### AG-GAP-065

**Gözlem ve öneri verisinin paylaşım sınırı** · Gizlilik · P0 · ACCEPTED_LIMITATION

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S4-05 / S5-01 · Controller ve provider izinleri |
| Kaynak | [src/agentguard/management/runtime_observation.py](../../src/agentguard/management/runtime_observation.py) · [src/agentguard/management/analysis.py](../../src/agentguard/management/analysis.py) · [src/agentguard/management/redaction.py](../../src/agentguard/management/redaction.py) |
| Test | [tests/test_s4_runtime_observation.py](../../tests/test_s4_runtime_observation.py) · [tests/test_s5_analysis.py](../../tests/test_s5_analysis.py) · [tests/test_s5_advisory.py](../../tests/test_s5_advisory.py) |
| Kanıt | Projection ve mock sınırlı. Hash şifreleme ve allowlist eksiksiz DLP sağlamaz. |
| Mekanizma | Özel içerik ve model girdisi farklı yetki gerektirir. |
| Kullanıcı etkisi | Harici veri paylaşımı beklenmeyebilir. |
| Ürün ve güvenlik | Gizlilik ihlali riski. Bu incelemede sızıntı doğrulanmadı. |
| Bağlar | AG-GAP-029, AG-GAP-049 |
| Öneri | Provider için ayrı açık izin, saklama, canary, redaction ve iptal şartı. |
| Hedef ve efor | LLM deney önkoşulu · 2–4 iş günü |
| Ölçüt | İzinsiz gerçek gönderim sıfır, sentetik canary çıkışta bulunmaz, iptal sonrası yayın yok. |
| Çözüm kanıtı | Tam çözüm doğrulanmadı. |
| Son kontrol | 2026-12-27 |

### AG-GAP-066

**Ping ve bekleyen silme niyeti** · Güvenlik · P1 · RESOLVED_VERIFIED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S2-06 · Ping yolu |
| Kaynak | [src/agentguard/management/queue.py:71](../../src/agentguard/management/queue.py#L71) |
| Test | [tests/test_s2_runner_status.py:238](../../tests/test_s2_runner_status.py#L238) |
| Kanıt | Genel yazıcı kimlik kontrolünden önce bekleyen silmeyi uygulayabiliyordu. |
| Mekanizma | Bakım yapan genel yazıcının erken açılması. |
| Kullanıcı etkisi | Bağlantı yoklaması veri yaşam döngüsünü tetikleyebilirdi. |
| Ürün ve güvenlik | Bekleyen silme niyeti için yan etki kapatıldı. |
| Bağlar | Bağımsız |
| Öneri | Okuma doğrulaması ve kilidi koru. |
| Hedef ve efor | S2-06 · 0 iş günü |
| Ölçüt | Geçersiz ping bekleyen silmeyi veya unlink işlemini tetiklemez. |
| Çözüm kanıtı | 4347ed3, runner_ping ve test_ping_does_not_apply_pending_deletion_or_unlink_scenario_storage, güncel CI. |
| Son kontrol | 2026-12-27 |

### AG-GAP-067

**Discovery düğme seçici çakışması** · CI · P1 · RESOLVED_VERIFIED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | S4-05 · 910cc52 |
| Kaynak | [src/agentguard/management/web/app.js](../../src/agentguard/management/web/app.js) |
| Test | [scripts/test_s4_discovery_ui.py](../../scripts/test_s4_discovery_ui.py) |
| Kanıt | İkinci düğme sonrası geniş locator Chromium strict mode ile çakıştı. |
| Mekanizma | Fixture kimliği belirsizdi. |
| Kullanıcı etkisi | CI kabulü durdu. |
| Ürün ve güvenlik | Üretim arızası olarak sayılmaz. |
| Bağlar | Bağımsız |
| Öneri | Rol ve erişilebilir ad ile seçimi koru. |
| Hedef ve efor | S4-05 · 0 iş günü |
| Ölçüt | İki işlem aynı ekrandayken doğru düğme seçilir. |
| Çözüm kanıtı | 910cc52 ve 52034317929 üzerinde iki Chromium ortamında discovery JUnit. |
| Son kontrol | 2026-12-27 |

### AG-GAP-068

**Stale review ve atomik kayıt** · Yetki · P1 · RESOLVED_VERIFIED

| Alan | İnceleme |
|---|---|
| İlk paket ve kapsam | Sprint 1 · 9784b75 |
| Kaynak | [src/agentguard/management/objects.py](../../src/agentguard/management/objects.py) |
| Test | [tests/test_sprint1_consistency.py:144](../../tests/test_sprint1_consistency.py#L144) |
| Kanıt | Review ve audit rollback ile eski sekme güncellemesi için somut regresyonlar var. |
| Mekanizma | Revision ve saklanan review aynı transaction ve CAS sınırında korunmalı. |
| Kullanıcı etkisi | Kaydedilen karar üzerine yazılması önlenir. |
| Ürün ve güvenlik | Onayın yanlış revision üzerine taşınmasına karşı koruma. |
| Bağlar | Bağımsız |
| Öneri | Aynı kontrolü ileride öneri kaynaklarına da uygula. |
| Hedef ve efor | Sprint 1 · 0 iş günü |
| Ölçüt | Eski sekme güncel incelemeyi ezmez, audit hatası state bırakmaz. |
| Çözüm kanıtı | 9784b75 ve test_stale_browser_review_cannot_overwrite_a_newer_review, test_review_lifecycle_and_audit_rollback_together, güncel CI. |
| Son kontrol | 2026-12-27 |

## Kalıcı güncelleme kuralları

registry.json makine tarafından okunabilen birincil kaynaktır. registry.md onun insan tarafından okunabilir görünümüdür. Her paket başında ilgili açık kayıtlar değerlendirilir. Paket sonunda çözülenler kabul kriterleri ve somut kanıtlarıyla güncellenir, yeni eksiklikler eklenir. Her iki görünüm aynı değişiklikte karşılaştırılır.

AG-GAP kimlikleri kalıcıdır. Yeniden numaralandırılmaz, çözülen kayıtlar silinmez. Güncelleme önceki ölçümleri veya çözüm geçmişini ezmemelidir. Her değişiklikte önceki ve yeni durum, tarih, neden, ölçüm kapsamı ve kanıt referansı aynı kayda eklenir. İlk sürüm için bu denetimdeki evidence ve resolution_evidence başlangıç geçmişidir. Sonraki değişiklikler JSON kaydına history listesi olarak eklenir ve Markdown kaydının geçmiş alanında aynı içerikle korunur. Git geçmişi ek izlenebilirlik sağlar.

Başarılı tekrar tarihsel kök nedeni çözmez. Coverage gap tespiti davranış kusurunu çözmez. ACCEPTED_LIMITATION kayıtları kapsam genişlediğinde tekrar incelenir. İlgili acceptance kriterlerinin tamamı ve çözüm kanıtı sağlanmadan RESOLVED_VERIFIED atanmaz. Bu kurallar yeni registry uygulaması gerektirmez.
