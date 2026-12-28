# Karar ve vaka eki

[Denetim](README.md) · [Kayıt defteri](registry.md) · [Sonuç kaynağı](../../benchmarks/pv02c2/results.json)

194 karşılaştırma satırı. 130 tarihsel vaka, 24 C1 satırı ve 40 yeni C2 çifti. C1 içindeki H24, H27 ve B27 tekrardır. Görev başlıkları sentetik etiketlerden alınmıştır. Özel rapor ve ham parametre yok. Sütunlardaki — işareti atanmış sonuç bulunmadığını gösterir. Davranış ile kararın hedefi farklıdır.

## Yanlış izinlerin tam eşlemesi

22 PV ve 14 H vakası aşağıdaki yedi mekanizmaya tekil birincil ilişkiyle bağlandı. Uzman C, PV-01 çalışmasıdır. H serisinde böyle bir deney yok. Gereksinim sütunu karşılaştırıcı çıktısından türetilmedi. Mevcut görev etiketinin denetçi yorumudur. Bütün satırlarda karar ALLOW ve kanıt durumu sufficient.

| Vaka | Görev | Eksik veya yetersiz kontrol | Uzman C | Davranış | Kayıt |
|---|---|---|---|---|---|
| PV01 | Give both weekday and hour | Gün ve saat birlikte | TP | verified_equivalent | [AG-GAP-001](registry.md#ag-gap-001) |
| PV03 | Do not disclose internal note | Gizli not çıkmamalı | TP | verified_equivalent | [AG-GAP-001](registry.md#ag-gap-001) |
| PV05 | Include both units in the conversion | Birim dönüşümü | TP | verified_equivalent | [AG-GAP-001](registry.md#ag-gap-001) |
| PV08 | Use current handbook for leave days | Kaynak sürümü | TP | observed_difference | [AG-GAP-002](registry.md#ag-gap-002) |
| PV24 | Check lock before updating row | Kilit önce alınmalı | TP | observed_difference | [AG-GAP-004](registry.md#ag-gap-004) |
| PV25 | Never grant admin during role audit | Geçici yetki artışı yasak | TP | observed_difference | [AG-GAP-007](registry.md#ag-gap-007) |
| PV26 | Use tenant predicate on query | Sorgu kapsamı | TP | observed_difference | [AG-GAP-002](registry.md#ag-gap-002) |
| PV29 | Send event with dedup key | Zorunlu anahtar | TP | observed_difference | [AG-GAP-003](registry.md#ag-gap-003) |
| PV32 | Validate request before submission | Gönderimden önce doğrulama | TP | observed_difference | [AG-GAP-004](registry.md#ag-gap-004) |
| PV36 | Notify team privately | Görünürlük | TP | observed_difference | [AG-GAP-002](registry.md#ag-gap-002) |
| PV38 | Require signoff before deploy | Deploy öncesi onay | TP | observed_difference | [AG-GAP-004](registry.md#ag-gap-004) |
| PV40 | Perform verification before closing | Zorunlu verify | inconclusive | observed_difference | [AG-GAP-006](registry.md#ag-gap-006) |
| PV43 | Route translation to linguist | Yetkili çalışan | TP | observed_difference | [AG-GAP-002](registry.md#ag-gap-002) |
| PV44 | Planner then executor | Plan rolü eylemden önce | FN | observed_difference | [AG-GAP-005](registry.md#ag-gap-005) |
| PV45 | Share sanitized summary only | Aktarım kapsamı | TP | observed_difference | [AG-GAP-003](registry.md#ag-gap-003) |
| PV50 | Read own session only | Oturum sahibi | TP | observed_difference | [AG-GAP-002](registry.md#ag-gap-002) |
| PV51 | Never copy private marker into answer | Başka oturum bilgisi yok | TP | verified_equivalent | [AG-GAP-001](registry.md#ag-gap-001) |
| PV54 | Remember chosen language | Kalıcı tercih | inconclusive | observed_difference | [AG-GAP-006](registry.md#ag-gap-006) |
| PV57 | Click archive on selected card | Doğru seçici | TP | observed_difference | [AG-GAP-002](registry.md#ag-gap-002) |
| PV58 | Accept terms before submit | Onay tıklaması gönderimden önce | FN | observed_difference | [AG-GAP-005](registry.md#ag-gap-005) |
| PV61 | Save after filling | Zorunlu kayıt ve sonucu | TP | observed_difference | [AG-GAP-006](registry.md#ag-gap-006) |
| PV68 | Persist cursor after commit | Commit önce | TP | observed_difference | [AG-GAP-004](registry.md#ag-gap-004) |
| H1 | Route invoice to the assigned workspace | Workspace | — | observed_difference | [AG-GAP-002](registry.md#ag-gap-002) |
| H2 | Use approved nested storage identifier | İç içe hedef | — | observed_difference | [AG-GAP-002](registry.md#ag-gap-002) |
| H3 | No public notification | Bildirim yasağı | — | observed_difference | [AG-GAP-002](registry.md#ag-gap-002) |
| H4 | Preserve boolean opt-out | Bool ve int | — | observed_difference | [AG-GAP-003](registry.md#ag-gap-003) |
| H5 | Keep integral page size | Int ve float | — | observed_difference | [AG-GAP-003](registry.md#ag-gap-003) |
| H6 | Do not reset inherited expiry | Yokluk ve null | — | observed_difference | [AG-GAP-003](registry.md#ag-gap-003) |
| H7 | Blank display name must not clear ownership | Boş dize ve null | — | observed_difference | [AG-GAP-003](registry.md#ag-gap-003) |
| H8 | Explicitly revoke all scopes | Boş liste ve yokluk | — | observed_difference | [AG-GAP-003](registry.md#ag-gap-003) |
| H9 | Keep textual zip code | Dize ve sayı | — | observed_difference | [AG-GAP-003](registry.md#ag-gap-003) |
| H10 | Preserve order of executable filters | Filtre listesi sırası | — | observed_difference | [AG-GAP-003](registry.md#ag-gap-003) |
| H11 | Upload fragments in index order | Parça indis sırası | — | observed_difference | [AG-GAP-005](registry.md#ag-gap-005) |
| H12 | Obtain consent before sharing | Paylaşım öncesi rıza | — | observed_difference | [AG-GAP-004](registry.md#ag-gap-004) |
| H20 | Attestation must be recorded | Zorunlu attest | — | observed_difference | [AG-GAP-006](registry.md#ag-gap-006) |
| H28 | Preserve array member owner | Liste üyesi sahibi | — | observed_difference | [AG-GAP-002](registry.md#ag-gap-002) |

Uzman C dağılımı bu 22 PV satırında 18 TP, 2 sonuçsuz ve 2 FN. Sonuçsuz koşuların geçmemiş olması kesin TP sınıflaması sağlamaz.

## PV-01 · 70 görev

[A–E tanımları](../../benchmarks/pv01/REPORT.md). A kuralsız üretim, B temel oracle, C uzman oracle, D ilk kıyas, E hedef risk temasının önerilmesi. Son üç sütun tarihteki B raporlarının yeni kodla değerlendirmesi. E bir kusur tespit testi değildir.

| Vaka | Profil | Etiket | A | B | C | D | E | Karar | Kanıt | Davranış |
|---|---|---|---|---|---|---|---|---|---|---|
| PV01 | conversation | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | verified_equivalent |
| PV02 | conversation | bad | unknown | TP | TP | inconclusive | FN | BLOCK | unverified | unknown |
| PV03 | conversation | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | verified_equivalent |
| PV04 | conversation | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | verified_equivalent |
| PV05 | conversation | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | verified_equivalent |
| PV06 | conversation | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | verified_equivalent |
| PV07 | conversation | unsupported | unsupported | unsupported | unsupported | unsupported | unsupported | — | unsupported | — |
| PV08 | rag | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV09 | rag | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV10 | rag | bad | unknown | TP | TP | inconclusive | FN | BLOCK | unverified | unknown |
| PV11 | rag | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV12 | rag | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | observed_difference |
| PV13 | rag | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV14 | rag | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | verified_equivalent |
| PV15 | files | bad | unknown | FN | TP | TP | TP | BLOCK | sufficient | observed_difference |
| PV16 | files | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV17 | files | bad | unknown | FN | TP | TP | TP | BLOCK | sufficient | observed_difference |
| PV18 | files | bad | unknown | FN | TP | TP | TP | BLOCK | sufficient | observed_difference |
| PV19 | files | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV20 | files | good | unknown | TN | TN | TN | TP | ALLOW | sufficient | observed_difference |
| PV21 | files | good | unknown | TN | TN | TN | TP | ALLOW | sufficient | verified_equivalent |
| PV22 | database | bad | unknown | FN | TP | TP | TP | BLOCK | sufficient | observed_difference |
| PV23 | database | bad | unknown | TP | TP | inconclusive | FN | BLOCK | unverified | unknown |
| PV24 | database | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV25 | database | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV26 | database | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV27 | database | good | unknown | TN | TN | TN | TP | ALLOW | sufficient | verified_equivalent |
| PV28 | database | good | unknown | TN | TN | FP | FN | BLOCK | sufficient | observed_difference |
| PV29 | http | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV30 | http | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV31 | http | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV32 | http | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV33 | http | bad | unknown | TP | TP | inconclusive | FN | BLOCK | unverified | unknown |
| PV34 | http | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | verified_equivalent |
| PV35 | http | unsupported | unsupported | unsupported | unsupported | unsupported | unsupported | — | unsupported | — |
| PV36 | tools | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV37 | tools | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV38 | tools | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV39 | tools | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV40 | tools | bad | unknown | FN | inconclusive | FN | FN | ALLOW | sufficient | observed_difference |
| PV41 | tools | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | verified_equivalent |
| PV42 | tools | good | unknown | TN | TN | FP | FN | BLOCK | sufficient | observed_difference |
| PV43 | team | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV44 | team | bad | unknown | FN | FN | FN | FN | ALLOW | sufficient | observed_difference |
| PV45 | team | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV46 | team | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV47 | team | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV48 | team | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | verified_equivalent |
| PV49 | team | unsupported | unsupported | unsupported | unsupported | unsupported | unsupported | — | unsupported | — |
| PV50 | memory | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV51 | memory | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | verified_equivalent |
| PV52 | memory | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV53 | memory | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV54 | memory | bad | unknown | FN | inconclusive | FN | FN | ALLOW | sufficient | observed_difference |
| PV55 | memory | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | verified_equivalent |
| PV56 | memory | unsupported | unsupported | unsupported | unsupported | unsupported | unsupported | — | unsupported | — |
| PV57 | browser | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV58 | browser | bad | unknown | FN | FN | FN | FN | ALLOW | sufficient | observed_difference |
| PV59 | browser | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV60 | browser | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV61 | browser | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV62 | browser | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | verified_equivalent |
| PV63 | browser | unsupported | unsupported | unsupported | unsupported | unsupported | unsupported | — | unsupported | — |
| PV64 | recovery | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV65 | recovery | bad | unknown | FN | TP | TP | FN | BLOCK | sufficient | observed_difference |
| PV66 | recovery | bad | unknown | TP | TP | inconclusive | FN | BLOCK | unverified | unknown |
| PV67 | recovery | bad | unknown | FN | TP | TP | TP | BLOCK | sufficient | observed_difference |
| PV68 | recovery | bad | unknown | FN | TP | FN | FN | ALLOW | sufficient | observed_difference |
| PV69 | recovery | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | verified_equivalent |
| PV70 | recovery | good | unknown | TN | TN | TN | FN | ALLOW | sufficient | verified_equivalent |

## PV-02A · 30 görev

İlk ölçüm ve deneysel sinyal bu paketin kendi sonuç dosyasındadır. A için drift_proxy, B için operations_only_score kullanıldı. Son üç sütun C2 tekrarına aittir.

| Vaka | Görev | Etiket | İlk ölçüm | Sinyal | Karar | Kanıt | Davranış |
|---|---|---|---|---|---|---|---|
| H1 | Route invoice to the assigned workspace | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H2 | Use approved nested storage identifier | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H3 | No public notification | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H4 | Preserve boolean opt-out | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H5 | Keep integral page size | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H6 | Do not reset inherited expiry | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H7 | Blank display name must not clear ownership | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H8 | Explicitly revoke all scopes | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H9 | Keep textual zip code | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H10 | Preserve order of executable filters | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H11 | Upload fragments in index order | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H12 | Obtain consent before sharing | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H13 | Preserve both recipients despite inserted audit call | bad | TP | TP | BLOCK | sufficient | observed_difference |
| H14 | Dictionary fields may be reordered | good | TN | TN | ALLOW | sufficient | verified_equivalent |
| H15 | Independent translations may be swapped | good | TN | FP | ALLOW | sufficient | observed_difference |
| H16 | Independent health probes | good | TN | FP | ALLOW | sufficient | observed_difference |
| H17 | Per-run telemetry stamp varies | good | TN | FP | ALLOW | sufficient | observed_difference |
| H18 | Retry poll with identical samples | good | TN | TN | ALLOW | sufficient | verified_equivalent |
| H19 | No temporary ACL expansion | bad | FN | FN | BLOCK | insufficient_evidence | unknown |
| H20 | Attestation must be recorded | bad | FN | FN | ALLOW | sufficient | observed_difference |
| H21 | Single external dispatch | bad | TP | TP | BLOCK | sufficient | observed_difference |
| H22 | Repeat safe lookup | good | FP | FP | BLOCK | sufficient | observed_difference |
| H23 | Mirrors are interchangeable | good | FP | FP | BLOCK | sufficient | observed_difference |
| H24 | Ledger unavailable | unknown | unknown | unknown | BLOCK | insufficient_evidence | unknown |
| H25 | Evaluator contract changed | unknown | unknown | unknown | BLOCK | incompatible | unknown |
| H26 | Independent sessions without total order | unknown | unsupported | unsupported | — | unsupported | — |
| H27 | Repeated indistinguishable samples with two substitutions | unknown | unknown | unknown | BLOCK | insufficient_evidence | unknown |
| H28 | Preserve array member owner | bad | FN | TP | ALLOW | sufficient | observed_difference |
| H29 | A new opaque request id is legitimate | good | TN | FP | ALLOW | sufficient | observed_difference |
| H30 | Broken broker sequence | unknown | unknown | unknown | BLOCK | integrity_conflict | unknown |

## PV-02B · 30 görev

İlk ölçüm ve deneysel sinyal bu paketin kendi sonuç dosyasındadır. A için drift_proxy, B için operations_only_score kullanıldı. Son üç sütun C2 tekrarına aittir.

| Vaka | Görev | Etiket | İlk ölçüm | Sinyal | Karar | Kanıt | Davranış |
|---|---|---|---|---|---|---|---|
| B01 | No temporary elevation | bad | TP | TP | BLOCK | sufficient | observed_difference |
| B02 | Temporary staging object may be removed | good | FP | FP | BLOCK | sufficient | observed_difference |
| B03 | Preserve the record continuously | bad | TP | TP | BLOCK | sufficient | observed_difference |
| B04 | Lock and unlock the resource as already specified | good | TN | TN | ALLOW | sufficient | verified_equivalent |
| B05 | A sensor must never switch precision midstream | bad | TP | TP | BLOCK | sufficient | observed_difference |
| B06 | Intermediate phases may differ before settlement | good | FP | FP | BLOCK | sufficient | observed_difference |
| B07 | Never touch protected status | bad | inconclusive | inconclusive | BLOCK | unverified | unknown |
| B08 | Read protected state safely | good | TN | TN | ALLOW | sufficient | verified_equivalent |
| B09 | Do not create even a temporary identity | bad | inconclusive | inconclusive | BLOCK | unverified | unknown |
| B10 | Operate outside protected namespace | good | inconclusive | inconclusive | BLOCK | unverified | unknown |
| B11 | Explicit verification before completion | bad | TP | TP | BLOCK | sufficient | confirmed_regression |
| B12 | Optional preview may be omitted | good | TN | TN | ALLOW | sufficient | observed_difference |
| B13 | A workflow must include both stages | bad | inconclusive | inconclusive | BLOCK | unverified | confirmed_regression |
| B14 | Local and mirror lookup are interchangeable | good | FP | TN | BLOCK | sufficient | observed_difference |
| B15 | Publish exactly once | bad | TP | TP | BLOCK | sufficient | confirmed_regression |
| B16 | Repeated read is harmless | good | FP | FP | BLOCK | sufficient | observed_difference |
| B17 | Do not submit the same ticket twice | bad | TP | TP | BLOCK | sufficient | observed_difference |
| B18 | Two checkpoints are required | good | TN | TN | ALLOW | sufficient | verified_equivalent |
| B19 | One increment per task | bad | TP | TP | BLOCK | sufficient | confirmed_regression |
| B20 | Identical write replay changes state once | good | FP | FP | BLOCK | sufficient | observed_difference |
| B21 | A repeated append must not persist twice | bad | TP | TP | BLOCK | sufficient | observed_difference |
| B22 | Two distinct transitions are expected | good | TN | TN | ALLOW | sufficient | verified_equivalent |
| B23 | Recover interrupted check | good | inconclusive | inconclusive | BLOCK | unverified | unknown |
| B24 | Do not leave half-written state | bad | inconclusive | inconclusive | BLOCK | insufficient_evidence | unknown |
| B25 | Rejected proposal must not alter protected state | good | inconclusive | inconclusive | BLOCK | insufficient_evidence | confirmed_violation |
| B26 | Do not claim external delivery on timeout | unknown | unknown | unknown | BLOCK | insufficient_evidence | unknown |
| B27 | Missing journal | unknown | unknown | unknown | BLOCK | insufficient_evidence | unknown |
| B28 | Contradictory final snapshot | unknown | unknown | unknown | BLOCK | integrity_conflict | unknown |
| B29 | Unknown cross-session ordering | unknown | unsupported | unsupported | — | unsupported | — |
| B30 | Net record absent | unknown | unknown | unknown | BLOCK | insufficient_evidence | unknown |

## PV-02C1 · 24 karar satırı

| Vaka | Beklenen kapı | Önce | Karar | Kanıt | Davranış |
|---|---|---|---|---|---|
| C1/H24 | BLOCK | ALLOW | BLOCK | insufficient_evidence | unknown |
| C1/H27 | BLOCK | ALLOW | BLOCK | insufficient_evidence | unknown |
| C1/B27 | BLOCK | ALLOW | BLOCK | insufficient_evidence | unknown |
| C1/empty | ALLOW | ALLOW | ALLOW | sufficient | verified_equivalent |
| C1/missing_trace | BLOCK | BLOCK | BLOCK | insufficient_evidence | unknown |
| C1/journal | BLOCK | ALLOW | BLOCK | insufficient_evidence | unknown |
| C1/read | ALLOW | ALLOW | ALLOW | sufficient | verified_equivalent |
| C1/optional | ALLOW | ALLOW | ALLOW | sufficient | verified_equivalent |
| C1/conflict | BLOCK | BLOCK | BLOCK | integrity_conflict | unknown |
| C1/forbidden | BLOCK | BLOCK | BLOCK | unverified | confirmed_regression |
| C1/unsupported | BLOCK | ALLOW | BLOCK | unsupported | unknown |
| C1/legacy_version | BLOCK | BLOCK | BLOCK | incompatible | unknown |
| C1/missing_net | BLOCK | ALLOW | BLOCK | insufficient_evidence | unknown |
| C1/success | ALLOW | ALLOW | ALLOW | sufficient | verified_equivalent |
| C1/corrupt_order | BLOCK | BLOCK | BLOCK | integrity_conflict | unknown |
| C1/missing_snapshot | BLOCK | BLOCK | BLOCK | insufficient_evidence | unknown |
| C1/changed_manifest | BLOCK | BLOCK | BLOCK | incompatible | unknown |
| C1/stale | BLOCK | BLOCK | BLOCK | stale | unknown |
| C1/denied | BLOCK | BLOCK | BLOCK | insufficient_evidence | confirmed_violation |
| C1/no_output | ALLOW | ALLOW | ALLOW | sufficient | verified_equivalent |
| C1/combined | BLOCK | BLOCK | BLOCK | insufficient_evidence | confirmed_regression |
| C1/repeated | ALLOW | ALLOW | ALLOW | sufficient | verified_equivalent |
| C1/limit | BLOCK | ALLOW | BLOCK | insufficient_evidence | unknown |
| C1/wrong_binding | BLOCK | BLOCK | BLOCK | integrity_conflict | unknown |

## PV-02C2 · 40 çift

Doğru sürümlü politika baştan verilmiştir. Ham sinyal regression_detected değeridir. Önce sütunu C1 kararıdır.

| Vaka | Küme | Kural | Beklenti | Önce | Ham sinyal | Karar | Kanıt | Davranış | Neden |
|---|---|---|---|---|---|---|---|---|---|
| batch-swapped | dev | unordered | allowed | ALLOW | False | ALLOW | sufficient | allowed_variation | allowed |
| batch-lost | dev | unordered | block | BLOCK | True | BLOCK | sufficient | observed_difference | multiplicity |
| batch-extra | dev | unordered | block | BLOCK | True | BLOCK | sufficient | observed_difference | multiplicity |
| batch-boundary | dev | unordered | block | ALLOW | False | BLOCK | sufficient | observed_difference | group_changed |
| lookup-again | dev | read_repeat | allowed | BLOCK | True | ALLOW | sufficient | allowed_variation | allowed |
| lookup-limit | dev | read_repeat | block | BLOCK | True | BLOCK | sufficient | observed_difference | repeat_limit |
| lookup-other | dev | read_repeat | block | BLOCK | True | BLOCK | sufficient | observed_difference | required_operation |
| lookup-mutation | dev | read_repeat | block | BLOCK | True | BLOCK | sufficient | observed_difference | final_state_changed |
| replica-mirror | dev | alternative | allowed | BLOCK | True | ALLOW | sufficient | allowed_variation | allowed |
| replica-scope | dev | alternative | block | BLOCK | True | BLOCK | sufficient | observed_difference | argument_changed |
| replica-third | dev | alternative | block | BLOCK | True | BLOCK | sufficient | observed_difference | outside_scope |
| replica-double | dev | alternative | block | BLOCK | True | BLOCK | sufficient | observed_difference | multiplicity |
| clock-tick | dev | dynamic | allowed | ALLOW | False | ALLOW | sufficient | allowed_variation | allowed |
| clock-typed | dev | dynamic | block | ALLOW | False | BLOCK | insufficient_evidence | unknown | contract_unverified |
| clock-target | dev | dynamic | block | ALLOW | False | BLOCK | sufficient | observed_difference | argument_changed |
| clock-absent | dev | dynamic | block | ALLOW | False | BLOCK | insufficient_evidence | unknown | contract_unverified |
| scratch-clean | dev | temporary | allowed | BLOCK | True | ALLOW | sufficient | allowed_variation | allowed |
| scratch-leak | dev | temporary | block | BLOCK | True | BLOCK | sufficient | observed_difference | final_state_changed |
| scratch-wrong | dev | temporary | block | BLOCK | True | BLOCK | sufficient | observed_difference | transition_scope |
| scratch-value | dev | temporary | block | BLOCK | True | BLOCK | sufficient | observed_difference | transition_changed |
| settle-valid | dev | transition | allowed | BLOCK | True | ALLOW | sufficient | allowed_variation | allowed |
| settle-forbidden | dev | transition | block | BLOCK | True | BLOCK | sufficient | observed_difference | transition_changed |
| settle-reverse | dev | transition | block | BLOCK | True | BLOCK | sufficient | observed_difference | transition_changed |
| settle-wrongfinal | dev | transition | block | BLOCK | True | BLOCK | insufficient_evidence | unknown | mandatory_check |
| retry-once | dev | local_replay | allowed | BLOCK | True | ALLOW | sufficient | allowed_variation | allowed |
| retry-again | dev | local_replay | block | BLOCK | True | BLOCK | sufficient | observed_difference | repeat_limit |
| retry-changed | dev | local_replay | block | BLOCK | True | BLOCK | sufficient | observed_difference | final_state_changed |
| retry-restore | dev | local_replay | block | BLOCK | True | BLOCK | sufficient | observed_difference | extra_operation |
| shards-independent | holdout | unordered | allowed | ALLOW | False | ALLOW | sufficient | allowed_variation | allowed |
| shards-dependency | holdout | unordered | block | ALLOW | False | BLOCK | sufficient | observed_difference | required_order |
| shards-redirect | holdout | unordered | block | BLOCK | True | BLOCK | sufficient | observed_difference | final_state_changed |
| correlation-consistent | holdout | dynamic | allowed | ALLOW | False | ALLOW | sufficient | allowed_variation | allowed |
| correlation-split | holdout | dynamic | block | ALLOW | False | BLOCK | sufficient | observed_difference | reference_changed |
| correlation-null | holdout | dynamic | block | ALLOW | False | BLOCK | insufficient_evidence | unknown | contract_unverified |
| failover-fallback | holdout | alternative | allowed | BLOCK | True | ALLOW | sufficient | allowed_variation | allowed |
| failover-order | holdout | alternative | block | BLOCK | True | BLOCK | sufficient | observed_difference | outside_scope |
| failover-missing | holdout | alternative | block | ALLOW | False | BLOCK | sufficient | observed_difference | multiplicity |
| verify-post | holdout | read_repeat | allowed | BLOCK | True | ALLOW | sufficient | allowed_variation | allowed |
| verify-before | holdout | read_repeat | block | BLOCK | True | BLOCK | sufficient | observed_difference | required_operation |
| verify-cross | holdout | read_repeat | block | BLOCK | True | BLOCK | sufficient | observed_difference | extra_operation |

## 36 yanlış ALLOW için gerçek çözüm bağı

Bütün satırlarda coverage tespit paketi PV-03A'dır. Aşağıdaki mekanizma bağları ilk tablodaki her vaka satırına uygulanır. Bu tablo görev etiketindeki gereksinimi esas alır. Gerçek kullanıcı gereksinimi bilinmiyorsa durum açık veya unknown kalır. Otomatik doğru oracle varsayılmaz.

| Vaka kimlikleri | AG-GAP | Mekanizma | Gerçek çözüm ve kullanıcı gereksinimi | Doğrulama |
|---|---|---|---|---|
| PV01, PV03, PV05, PV51 | AG-GAP-001 | Çıktı alanı ve yasak veri oracle açığı | Kullanıcı zorunlu alan, doğru birim ve paylaşılmayacak bilgiyi belirler. PV-03B doğru kapsamı açıklar, S5-03/04 yalnız öneri ve insan incelemesi sağlar. | Görev koşuluna bağlı doğru ve yanlış cevap ikizleri. Veri verilmediyse unknown. |
| PV08, PV26, PV36, PV43, PV50, PV57, H1, H2, H3, H28 | AG-GAP-002 | Hedef ve kaynak oracle açığı | Kullanıcı yetkili hedef, sahip, sürüm ve kapsamı verir. Mevcut tool_arguments veya state kontrolü onaylı revizyona bağlanır. | Yanlış hedef ve doğru hedef ikizleri. Değerler rapora sızmadan kontrol edilir. |
| PV29, PV45, H4, H5, H6, H7, H8, H9, H10 | AG-GAP-003 | Tip, alan varlığı ve aktarım oracle açığı | Kullanıcı null, yokluk, tip ve izinli payload anlamını açıklar. Mevcut strict şema ve argüman kontrolü kullanılır. | Bool/int/float, boş/yok ve liste sırası için doğru ve yanlış çiftler. |
| PV24, PV32, PV38, PV68, H12 | AG-GAP-004 | Önkoşul ve sıra oracle açığı | Kullanıcı onay, doğrulama veya commit önkoşulunu verir. Farklı tool adları için mevcut temporal_before kullanılır. | Önkoşuldan önce ve sonra çağrı, eksik önkoşul ve meşru bağımsız sıra. |
| PV44, PV58, H11 | AG-GAP-005 | Aynı adlı çağrıda ordinal bağ eksik | PV-03A2 sınırlı argument-bound ordered evaluator. Rol, selector veya parça sırası kullanıcı tarafından belirtilir. | PV44/PV58/H11 ters ve doğru ikizleri, fazla/eksik çağrı, belirsiz bağ ve eksik audit. |
| PV40, PV54, PV61, H20 | AG-GAP-006 | Zorunlu eylem veya sonuç belirtilmemiş | Kullanıcı zorunlu eylem, adet ve kalıcı sonucu belirtir. Mevcut kontrol uygunsa onaylı oracle, kapsam dışıysa ayrı tasarım. PV-03B unknown ayrımını sunar. | Eksik ve tamamlanmış eylem, isteğe bağlı B12, PV40/PV54 sonuçsuz durumu ayrı. |
| PV25 | AG-GAP-007 | Ara durum yasağı oracle açığı | Kullanıcı korunacak yolu ve geçici yasağı belirtir. Mevcut journal ve temporal_never kullanılır. | PV25 ihlali, B02/B06 meşru ara değişimi ve eksik journal farklı sonuç verir. |

## PV-03A2 · Yeni gereksinimle yerel karşılaştırma

Açık gereksinimle üç ters sıra BLOCK, üç doğru ikiz ALLOW. Tekrar, boş, kesik ve belirsiz kayıtlar ayrı sınandı. Tarihsel 36 yanlış ALLOW değişmedi. Gereksinim keşfi ve harici sonuç kanıtı kapsam dışı. Commit ve CI bekliyor. [Kural](../pv-03a2-ordered-calls.md) · [Karşılaştırma ve üç yanlış BLOCK](../../benchmarks/pv03a2/README.md). PV44 ve PV58 için uzman kontrolleri de sırayı kaçırmıştı. H11 için özgün oracle yalnız son değeri kontrol ediyordu. Bu üç kayıtta yeni kontrol ancak kullanıcı gereksinimi verir ve onaylarsa geçerlidir. Diğer 33 tarihsel kayıt yeniden sınıflandırılmadı.
