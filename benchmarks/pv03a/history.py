"""Replay saved assertion definitions, never run a candidate or read execution payloads."""
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from agentguard.evaluation.coverage import assess_controls


def replay():
    old = runpy.run_path(str(HERE.parent / "pv01/measure.py"))
    scenarios = {r["id"]:r for r in old["load"]("oracle")}
    results = json.loads((HERE.parent / "pv02c2/results.json").read_bytes())
    registry = json.loads((ROOT / "docs/gap-audit/registry.json").read_bytes())["entries"]
    # Primary mapping was recorded in the prior audit, never an analyzer input.
    keys = {k:r for r in registry[:7] for k in r["scope"].split(", ")}
    assert len(keys) == 36
    lines = ["# Tarihsel yanlış izinler · 36 tekrar", "",
        "PV girdisi sentetik görev, başlangıç ve temel alt dize kuralı. H girdisi yalnız sabit durum eşitliği. "
        "H hedefleri ve çağrı çiftleri senaryo gereksinimi olarak verilmedi. "
        "Bu tablo görev etiketi ile açıklama arasındaki farkı denetçi olarak karşılaştırır. "
        "Her satırda tarihsel karar ALLOW. Hiçbiri çözülmedi.", "",
        "C sütunu yalnız PV-01 önceden hazırlanmış uzman kontrollerinin ayrı okuması. "
        "H için uzman koşu yok. Öneriler koşulludur, otomatik iş kuralı değildir.", "",
        "| Vaka | Kayıt ve bilinmeyen gerçek gereksinim | Verilen kontrol → çıkarılabilen sınır | C kontrolü ve uyarısı | Kullanıcı gereksinimi ve sonraki iş |",
        "|---|---|---|---|---|"]
    missing = {}
    for line in (ROOT / "docs/gap-audit/cases.md").read_text(encoding="utf8").split("## PV-01 ·")[0].splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 5 and cells[1] in keys:
            missing[cells[1]] = cells[3]
    assert missing.keys() == keys.keys()
    for ident, goal in missing.items():
        assert results["current"][ident]["gate"] == "ALLOW"
        record = keys[ident]
        if ident in scenarios:
            basic, expert = [assess_controls(old["oracle"](scenarios[ident], v).model_dump(mode="json"),
                                             "python","memory") for v in (False, True)]
            assert basic.checks == ("output_contains",) and "fragment" in basic.signals
            result = "Alt dize → tam çıktı ve görev bitişi bilinmiyor"
            other = ", ".join(dict.fromkeys(expert.checks))+" · "+(", ".join(expert.signals) or "ek sinyal yok")
        else:
            # tests/test_pv02_calls.py::sample fixture, without constructing any run.
            basic = assess_controls(dict(name="pair", task="check", initial_state={"ok":True},
                                    expected_state=[dict(path="ok",value=True)]), "python","memory")
            assert basic.checks == ("expected",)
            result = "ok=true → yalnız son değer, araç koşulu yok"
            other = "—"
        advice = {
            "001":"Gerekli alanı veya izinli tam yanıtı tanımla. Yasak içerik için ayrı kontrol gerekebilir.",
            "002":"İzinli hedefi ve kapsamı belirt. Parametre ve adet denetimini incele.",
            "003":"Alan varlığı, tipi ve tam nesne beklentisini kullanıcı belirlemeli.",
            "004":"Ön koşulu doğrula. Ayrı araçlarda temporal_before kullan. İnsan onayını ayrıca doğrula.",
            "005":"PV-03A2 · Kullanıcı adım seçicilerini ve sırasını belirtmeli. Ad dizisi yetersiz.",
            "006":"Zorunlu eylemi ve sonucu tanımla. PV-03B eksik sonucu ayrı göstermeli.",
            "007":"Korunacak yolu ve geçici değişiklik yasağını belirt. temporal_never ve günlük gerekir.",
        }[record["id"][-3:]]
        lines.append(f"| {ident} | {record['id']} · {goal} | {result} | {other} | {advice} |")
    lines.extend(["", "PV25 son değer geri alınsa da geçici yetki değişimiyle ilgilidir. PV40 doğrulama adımını, "
        "PV54 kalıcı tercih kaydını gerektirir. İki uzman sonucu da sonuçsuzdur. "
        "PV44 ve PV58 uzman kurallarında araç adları ve ayrı parametre kontrolleri var. "
        "H11 asıl girdisinde sıra kuralı bile yok. Ayrı temsil deneyi, aynı ad iki kez yazılsa dahi "
        "parça sırasının bağlanmayacağını gösterir. Bu deney tarihsel girdiye eklenmedi.", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    print(replay(), end="")
