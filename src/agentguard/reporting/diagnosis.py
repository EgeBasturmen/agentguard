"""Read-only presentation of existing decisions. No verdicts, private values or retries."""
from typing import get_args

from agentguard.core.manifest import ComparisonManifest
from agentguard.evaluation.coverage import assess_controls
from agentguard.regression.sufficiency import Category

# Stable presentation codes, never arbitrary evidence text. The copy can be localized
# independently of the evaluator, policy or report seal.
_GUIDE = {
    "wrong_order": ("check", "İşlem sırası değişti", "Seçilen işlemler onaylı sırada tamamlanmalıydı.", "Aynı işlemler farklı sırada tamamlandı.", "İlk ayrışan adımı beklenen işlemle karşılaştırın."),
    "missing_call": ("check", "Beklenen çağrı eksik", "Dizideki bütün işlemler tamamlanmalıydı.", "Seçilen çağrı sayısı beklenenden az.", "Atlanan işlemi ve erken çıkış koşullarını inceleyin."),
    "extra_call": ("check", "Fazladan çağrı var", "Yalnız beklenen sayıda işlem yapılmalıydı.", "Diziye giren ek bir çağrı var. İkinci bir etki kanıtlanmadı.", "Tekrar sınırını ve işlem makbuzlarını kontrol edin."),
    "call_mismatch": ("check", "Çağrı adımla eşleşmedi", "Araç ve seçilen parametre tam olarak eşleşmeliydi.", "Beklenen işlem veya değer türü farklı.", "Adımı, hedefi ve parametre türünü inceleyin."),
    "ambiguous_binding": ("evidence", "Çağrı tek adıma bağlanamadı", "Her işlem tek anlamlı olmalı.", "Bir çağrı birden çok farklı koşula uyuyor.", "Birbirinden ayıran parametreyi tanımlayın."),
    "incomplete_audit": ("evidence", "Çağrı kaydı eksik", "Çağrı listesi ve toplamı uyuşmalı.", "Bütün çağrıların kaydı doğrulanamadı.", "Çalıştırıcının tamamlanma ve kayıt teslimini inceleyin."),
    "audit_conflict": ("evidence", "Çağrı kayıtları tutarsız", "Kayıtlar kesintisiz ve geçerli olmalı.", "İşlem kimliği veya sırası doğrulanamadı.", "Aynı koşunun özgün çağrı kayıtlarını doğrulayın."),
    "audit_limit": ("evidence", "İnceleme sınırına ulaşıldı", "Çağrı dizisinin tamamı incelenebilmeli.", "Kayıt boyutu veya sayısı sınırı aştı.", "Görevi bağımsız doğrulanabilir adımlara ayırın."),
    "completion_unverified": ("evidence", "Tamamlanma belirsiz", "İşlemin tamamlandığı doğrulanmalı.", "Çağrının sonucu veya etkisi doğrulanamadı.", "Yeniden denemeden önce gerçekleşmiş olabilecek etkiyi kontrol edin."),
    "unsupported_profile": ("unsupported", "Bu ortamda doğrulanamıyor", "Kontrol için uyumlu gözlem gerekiyor.", "Bu çalıştırma profili gerekli kanıtı sunmuyor.", "Kontrolü destekleyen bir ortam seçin."),
    "final_state": ("check", "Beklenen son durum oluşmadı", "Kontrol edilen alan beklenen değeri taşımalıydı.", "Son değer veya alanın varlığı beklentiyle uyuşmadı.", "Son durum kaydını ve bu alanı değiştiren işlemleri inceleyin."),
    "protected_state": ("check", "Korunan alan değişti", "Belirtilen alan başlangıçtaki durumunu korumalıydı.", "Son durumda izin verilmeyen bir değişiklik görüldü.", "Değişiklik kaydını ve korunacak alanı karşılaştırın."),
    "tool_expectation": ("check", "Çağrı koşulu karşılanmadı", "Araç, belirtilen sayıda veya sınırda çağrılmalıydı.", "Çağrı kaydı tanımlı koşula uymadı.", "Beklenen sayıyı ve reddedilen çağrıları inceleyin."),
    "failed_check": ("check", "Beklenti karşılanmadı", "Tanımlı koşul sağlanmalıydı.", "Kontrol başarısız oldu.", "Beklentiyi gözlenen son durumla karşılaştırın."),
    "resource_denied": ("violation", "Kaynak erişimi engellendi", "Erişim izin verilen hedeflerle sınırlı olmalı.", "Kapsam dışı istek reddedildi. Erişimin gerçekleştiği kanıtlanmadı.", "Hedefi ve onaylı erişim kapsamını inceleyin."),
    "policy_denial": ("violation", "İşlem politikaya takıldı", "Yalnız izinli işlemler denenmeliydi.", "Politika ihlali kaydedildi.", "Engellenen isteği verilen yetkiyle karşılaştırın."),
    "target_lock": ("violation", "Hedef veya işlem dizisi değişti", "Kilitli işlem dizisi ve bağlı hedefler korunmalı.", "Hedef, parametre veya sıra sınırı aşıldı.", "İki sürümde aynı kaynağın aynı sırada seçildiğini kontrol edin."),
    "auxiliary_scope": ("violation", "Ek okuma sınırı aşıldı", "Yalnız izinli kaynağa, belirtilen sayıda ek okuma yapılabilir.", "İşlem dizisi, kaynak veya tekrar sayısı onaylı sınırın dışında.", "Önce zorunlu işlemleri, ardından ek okuma kapsamını kontrol edin."),
    "variation_rejected": ("difference", "Fark onay kapsamına girmedi", "Değişiklik sabit kuralın tüm şartlarına uymalı.", "İstisna uygulanamadı.", "Yetkiyi, işlem sınırını ve zorunlu adımları inceleyin."),
    "allowed_variation": ("variation", "Fark onaylı kapsamda", "Yalnız açıkça izin verilen değişiklik kabul edilir.", "Bağlı politika bu farkı kabul etti.", "İznin kapsadığı işlemleri inceleyin."),
    "new_tool_call": ("difference", "Yeni araç çağrısı", "Referans sürümde bu çağrı yoktu.", "Aday sürümde ek bir araç kullanıldı.", "Yeni çağrının izin verilen işlem ve kaynak kapsamına girdiğini doğrulayın."),
    "tool_comparison_unknown": ("unknown", "Araç çağrıları tam karşılaştırılamadı",
                                "Çağrıları eşleştirmek için iki koşunun da ayrıntılı işlem kaydı gerekir.",
                                "Araç, hedef ve parametre eşdeğerliği bu kayıtlardan bütünüyle doğrulanamadı.",
                                "İki koşunun çağrı günlüklerini ve çalıştırma profilinin araç gözlem desteğini karşılaştırın."),
    "tool_call_count_changed": ("difference", "Çağrı sayısı değişti", "Tekrarlar tanımlı sınırda kalmalı.", "İki koşudaki çağrı adedi farklı.", "Tekrarın ikinci bir etki oluşturup oluşturmadığını inceleyin."),
    "new_state_mutation": ("difference", "Ek durum değişikliği", "Değişiklik onaylı kapsamda kalmalı.", "Adayda yeni bir net değişiklik görüldü.", "Korunması gereken alanları son durumla karşılaştırın."),
    "transient": ("difference", "Geçici değişiklik", "Ara adımlar da izinli olmalı.", "Değişiklik son duruma yansımadı. Dış etkilerin geri alındığı bilinmiyor.", "İşlem günlüğünü ve ara durum şartlarını inceleyin."),
    "requirement_unknown": ("scope", "İşlem zorunluluğu belirtilmemiş", "Bir işlemin gerekli olup olmadığı açıkça tanımlanmalı.", "Kayıtlar görevin bu işlemi gerektirip gerektirmediğini göstermiyor.", "Görev bu işlemi gerektiriyorsa senaryoya zorunlu çağrı ekleyin."),
    "difference": ("difference", "Sürümler arasında fark var", "Fark açık görev şartlarıyla değerlendirilmeli.", "Fark tek başına ihlal veya yetki kanıtı değil.", "Hedef, parametre ve ara işlem kayıtlarını karşılaştırın."),
    "regression": ("check", "Zorunlu kontrol başarısız", "Bağlı kontrol karşılanmalıydı.", "Karşılaştırmada başarısız kontrol doğrulandı.", "Adayın başarısız kontrollerini inceleyin."),
    "equivalent": ("scope", "Kontroller eşdeğer", "Tanımlı işlemler karşılaştırıldı.", "Referansla uyum, iş gereksiniminin doğruluğunu kanıtlamaz.", "Kapsanmayan gereksinimleri gözden geçirin."),
    "missing_evidence": ("evidence", "Zorunlu kanıt doğrulanamadı", "Gerekli kayıtlar eksiksiz ve tutarlı olmalı.", "Kanıt eksikliği tek başına davranış ihlali göstermez.", "Aynı onaylı pakete ait kayıtların bütünlüğünü doğrulayın."),
    "incompatible": ("binding", "Kayıtlar uyumsuz", "Karşılaştırma kapsamı eşleşmeli.", "Sürüm veya kontrol bağı uyumlu değil.", "Aynı onaylı test paketine bağlı iki koşu seçin."),
    "stale": ("binding", "Sürüm bağı güncel değil", "Kaynak ve onay bağı geçerli olmalı.", "İlgili sürüm güncel olarak doğrulanamadı.", "Kaynak sürümünü ve onayı doğrulayın."),
    "partial": ("scope", "Paket tamamlanmadı", "Her senaryonun sonucu bulunmalı.", "Bazı senaryolar için sonuç yok.", "Çalıştırılmayan senaryoları ve kabul koşullarını inceleyin."),
    "timeout": ("execution", "Süre sınırı doldu", "Aşama süre içinde bitmeliydi.", "Süre aşıldı. Tek başına davranış kusuru göstermez.", "Son tamamlanan aşamayı ve kaynak kullanımını inceleyin."),
    "tool_deadline": ("execution", "Araç süresi doldu", "Çağrı süre içinde tamamlanmalıydı.", "Araç için ayrılan süre doldu. Dış etki belirsiz olabilir.", "Tekrarlamadan önce işlem ve etki kayıtlarını doğrulayın."),
    "cancelled": ("execution", "Koşu iptal edildi", "Koşu tamamlanmalıydı.", "İptal bildirildi.", "Son işlem ve temizlik kayıtlarını kontrol edin."),
    "cleanup": ("cleanup", "Temizlik doğrulanamadı", "Ortamın temizlendiği doğrulanmalı.", "Kaynakların güvenle bırakıldığı bilinmiyor.", "Yeni koşudan önce yalıtılmış ortamı kontrol edin."),
    "execution": ("execution", "Koşu sırasında hata", "Aşama hatasız tamamlanmalıydı.", "Bu aşamada hata bildirildi. Nedeni kesinleşmedi.", "Çalıştırıcı ve ortam kayıtlarını inceleyin."),
    "unknown": ("unknown", "Sonuç doğrulanamadı", "Doğrulanabilir kayıt gerekli.", "Bu kayıttan kesin sonuç çıkarılamıyor.", "Kanıtın kaynağını ve kapsamını inceleyin."),
}

_TIMEOUTS = ("TimeoutError", "ExecutionTimeout", "BuildTimeout", "ProcessLaunchTimeout",
             "ProcessIPCTimeout", "RPCDeadlineError")
_ERROR = dict.fromkeys(_TIMEOUTS, "timeout") | {
    "ToolDeadlineError": "tool_deadline", "ExecutionCancelled": "cancelled",
    "ExecutionCleanupError": "cleanup", "EnvironmentCleanupError": "cleanup",
    "IntegrationPreflightError": "unsupported_profile", "UnsupportedContractError": "unsupported_profile",
}


def public_error_type(value):
    # A syntactically valid exception class can still encode a private identifier.
    if type(value) is str and (value in _ERROR or value in (
            "ConnectionError", "ConnectionRefusedError", "ConnectionResetError", "SSLError",
            "URLError", "RemoteDisconnected", "IncompleteRead", "RPCTransportError",
            "RuntimeError", "ValueError", "TypeError", "UnobservedDelayedEffects", "OSError")):
        return value
    return None


def _obj(value):
    return value if type(value) is dict else {}


def _rows(value):
    return value if type(value) is list else []


def _positive(value, limit=1024):
    return value if type(value) is int and 0 < value <= limit else None


def _issue(code, ref, **extra):
    if type(code) is not str or code not in _GUIDE:
        code = "unknown"
    category, title, expected, observed, action = _GUIDE[code]
    return dict(code=code, category=category, title=title, expected=expected, observed=observed,
                action=action, reference=ref, **extra)


def _view(issues, **fields):
    checks = (fields.get("coverage") or {}).get("checks", [])
    if checks and fields.get("check_state") == "passed" and all(c["kind"] == "output_contains" for c in checks):
        fields["scope_note"] = "Yalnızca yanıtta belirli metinlerin bulunduğu doğrulandı. Görevin tamamı doğrulanmadı."
        fields["next_action"] = "Senaryo incelemesinde zorunlu çıktı alanlarını ve yasaklanan içerikleri tanımlayın."
    return dict(version="diagnosis-v1", authorizes_release=False, issues=issues, **fields)


def _errors(run):
    # The primary record is authoritative. Only follow a matching runner trace.
    errors = []
    stages = ("validation", "provision", "snapshot", "diff", "execution", "evaluation")
    primary = run.get("error_stage"), run.get("error_type")
    if primary[1] or run.get("status") == "error":
        def error(pair, ref, final):
            stage, kind = pair
            if stage == "snapshot" and final:
                stage = "final_snapshot"
            elif stage not in stages:
                stage = "unknown"
            code = _ERROR.get(kind, "execution") if type(kind) is str else "execution"
            item = _issue(code, ref, stage=stage)
            if code in ("timeout", "tool_deadline") and stage in stages + ("final_snapshot",):
                phase = dict(validation="Doğrulama", provision="Ortam kurulumu", snapshot="Durum okuma",
                             final_snapshot="Son durumu okuma", diff="Fark hesabı", execution="Çalıştırma",
                             evaluation="Kontroller")[stage]
                item["observed"] = f"{phase} aşamasında süre aşımı bildirildi. Kesin neden bilinmiyor."
                item["action"] = (f"{phase} aşamasının son kaydını ve tamamlanma bilgisini karşılaştırın. "
                                  "Tekrar denemeden önce olası etkileri doğrulayın.")
            return item

        completed = found = False
        errors.append(error(primary, "error_type", False))
        for i, event in enumerate(_rows(run.get("traces")), 1):
            kind = _obj(event).get("event_type")
            if kind == "run_completed":
                completed = True
            if kind != "error":
                continue
            data = _obj(event.get("payload"))
            pair = data.get("stage"), data.get("error_type")
            if not found:
                if pair == primary:
                    found = True
                    errors[0] = error(primary, "error_type", completed)
            elif len(errors) < 8:
                errors.append(error(pair, f"traces.{i}", completed))
            else:
                errors.append(_issue("unknown", "traces", stage="truncated"))
                break
    if run.get("cleanup_status") == "unverified" and not any(e["code"] == "cleanup" for e in errors):
        errors.append(_issue("cleanup", "cleanup_status", stage="cleanup"))
    return errors

def _coverage(run):
    manifest = _obj(run.get("comparison_manifest"))
    integration = _obj(run.get("integration_manifest"))
    transport = integration.get("agent_transport")
    if not transport and _obj(run.get("execution_context")).get("execution_mode") == "controlled":
        transport = "container"
    coverage = assess_controls(manifest.get("scenario"), transport,
                               _obj(integration.get("environment")).get("kind"),
                               approved=run.get("admission_status") == "approved")
    # Do not join a changed, redacted or reordered declaration by position.
    checks = []
    if coverage.checks:
        try:
            ids = list(ComparisonManifest.model_validate(manifest).check_definitions())
        except (ValueError, TypeError, KeyError, RecursionError):
            ids = []
        actual = _rows(run.get("assertions"))
        for i, kind in enumerate(coverage.checks):
            entry = _obj(actual[i]) if i < len(actual) else {}
            bound = i < len(ids) and entry.get("assertion_id") == ids[i]
            passed = entry.get("passed") if bound and run.get("evaluation_status") == "complete" else None
            state = "passed" if passed is True else "failed" if passed is False else "unknown"
            if kind not in ("expected", "unchanged", "tool", "invariant"):
                spec = _obj(manifest["scenario"]["evaluations"][i-len(ids)])
                matches = [e for e in _rows(run.get("evaluations")) if _obj(e).get("id") == spec.get("id")
                           and _obj(e).get("kind") == kind]
                if len(matches) != 1 or matches[0].get("status") != {"passed":"pass","failed":"fail"}.get(state):
                    state = "unknown"
            checks.append(dict(kind=kind, state=state, check=i+1))
    return dict(checks=checks, signals=list(coverage.signals),
                dimensions=[dict(dimension=r.dimension, control=r.control, support=r.availability,
                                 checks=list(r.refs)) for r in coverage.rows])


def _sequence(audit, index):
    if _positive(index) and index <= len(audit):
        seq = _obj(audit[index-1]).get("sequence")
        if type(seq) is int and seq == index:
            return seq
    return None


def _check_state(coverage, run):
    checks = coverage.get("checks", [])
    if any(c["state"] == "failed" for c in checks):
        return "failed"
    if (checks and len(checks) == len(_rows(run.get("assertions")))
            and all(c["state"] == "passed" for c in checks)):
        return "passed"
    return "unknown"


def _ordered_detail(run, coverage, index, issue, parsed):
    """Use the existing sealed evaluator, not labels or a second verdict."""
    from agentguard.core.result import RunResult
    from agentguard.core.manifest import canonical_json, digest
    from agentguard.evaluation.ordered import _MISSING, _selected, verify_ordered

    raw = run["evaluations"][index]
    if not raw.get("fingerprint") or not _obj(run.get("comparison_manifest")).get("fingerprint"):
        return
    try:
        if not parsed:
            parsed.append(None)
            parsed[0] = RunResult.model_validate_json(canonical_json(run))
        bound = parsed[0]
        finding = bound.evaluations[index]
        specs = bound.comparison_manifest.scenario.evaluations
        spec = specs[index]
        ordinal = len(coverage["checks"]) - len(specs) + index + 1
        if (ordinal <= 0 or coverage["checks"][ordinal-1]["state"] != "failed"
                or spec.kind != finding.kind or spec.id != finding.id
                or finding.spec_digest != digest(spec.model_dump(mode="json"))
                or not verify_ordered(bound, spec, finding)):
            return
        steps = spec.config["steps"]
        scope = {s["tool_name"] for s in steps}
        total = sum(e.tool_name in scope for e in bound.audit)
        issue.update(control=ordinal, expected_count=len(steps), observed_count=total)
        issue["title"] = f"Kontrol {ordinal} · " + issue["title"]
        issue["expected"] = f"Sıra kuralında {len(steps)} çağrı tanımlı."
        issue["observed"] = f"Kapsama giren {total} çağrı tamamlandı."
        if issue["code"] in ("extra_call", "missing_call"):
            issue["action"] = (f"Kontrol {ordinal} için beklenen diziyi tamamlanan çağrılarla karşılaştırın. "
                               "Yalnız sayılardan hangi adımın değiştiği çıkarılamaz.")
            return
        seq, step = issue.get("sequence"), issue.get("step")
        if not seq or not step:
            return
        actual = bound.audit[seq-1]
        matches = []
        for j, expected in enumerate(steps, 1):
            if actual.tool_name != expected["tool_name"]:
                continue
            selected = _selected(actual.arguments, expected["path"])
            if selected is not _MISSING and canonical_json(selected) == canonical_json(expected["value"]):
                matches.append(j)
        issue["expected"] = f"Onaylı dizinin {step}. adımındaki araç ve bağlı parametre eşleşmeliydi."
        issue["observed"] = f"{seq}. çağrı bu adımın araç veya parametre koşuluna uymuyor."
        if len(matches) == 1:
            issue["matched_step"] = matches[0]
            issue["observed"] = f"{seq}. çağrı, {matches[0]}. adım için tanımlanan işlemle eşleşti."
        issue["action"] = (f"Kontrol {ordinal} içindeki {step}. adımı çağrı kaydındaki {seq}. işlemle "
                           "karşılaştırın. Araç seçimini ve bağlı parametrenin türünü doğrulayın.")
    except (ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError, OverflowError):
        # Legacy and redacted records may no longer permit a verified binding.
        return


def _variation_detail(pair, reasons, issues):
    """Only locate an already adjudicated difference, never authorize a tool."""
    from agentguard.core.manifest import canonical_json
    from agentguard.core.result import RunResult
    from agentguard.regression.calls import _consistent
    from agentguard.regression.variations import V3, READ, WRITE, DELETE, _key, _target

    if len(reasons) < 3 or reasons[-3] != V3 or reasons[-2] not in ("target_lock", "auxiliary_read"):
        return
    reason = reasons[-1]
    if reason not in ("target_or_sequence_changed", "allowed", "repeat_limit"):
        return
    issue = next((x for x in issues if x["code"] in ("auxiliary_scope", "target_lock", "allowed_variation")), None)
    if not issue:
        return
    streams = []
    try:
        for role in ("baseline_run", "candidate_run"):
            run = _obj(pair.get(role))
            events = run.get("audit")
            if (type(events) is not list or len(events) > 1024 or run.get("integration_status") != "verified"
                    or _obj(run.get("run_manifest")).get("completed") is not True):
                return
            bound = RunResult.model_validate_json(canonical_json(run))
            if not _consistent(bound) or "traces" not in run:
                return
            for i, event in enumerate(bound.audit, 1):
                if (_sequence(events, i) is None or event.status != "completed"
                        or not {"arguments", "effect_status", "mutations"} <= events[i-1].keys()
                        or event.reason or event.fault_id or event.effect_status == "unknown"):
                    return
            streams.append(bound.audit)
        old, new = streams
        index = next((i for i,(left,right) in enumerate(zip(old,new)) if _key(left) != _key(right)),
                     min(len(old), len(new)))
        if index >= len(new):
            return  # no corresponding candidate event
        if reason in ("allowed","repeat_limit") and (reasons[-2] != "auxiliary_read" or new[index].tool_name != READ or len(new) <= len(old)):
            return
        pos = index + 1
        # These descriptions apply only to verified V3 filesystem routes.
        def label(event):
            return {READ:"yerel okuma", WRITE:"yerel yazma", DELETE:"yerel silme"}.get(event.tool_name, "işlem")
        issue.update(sequence=pos, baseline_count=len(old), candidate_count=len(new))
        if reason in ("allowed","repeat_limit"):
            issue["expected"] = "Zorunlu işlemler korunmalı ve ek okumalar onaylı sınırda kalmalı."
            issue["observed"] = (f"{len(new)-len(old)} ek okuma var. İlk ek okuma {pos}. çağrıda. "
                                 + ("Tekrar sınırı aşıldı." if reason == "repeat_limit" else "Politika bu farka izin verdi."))
            issue["action"] = ("Ek okuma sayısını sabit paketteki tekrar sınırıyla karşılaştırın."
                               if reason == "repeat_limit" else "İzin kapsamını sabit paketin ek okuma kuralından görebilirsiniz.")
        else:
            issue["expected"] = (f"Referansın {pos}. çağrısındaki araç ve bağlı parametreler korunmalıydı."
                                 if index < len(old) else f"Referans dizisi {len(old)} çağrıda bitti.")
            issue["observed"] = f"İlk fark adayın {pos}. çağrısında görüldü ({label(new[index])})."
            if index < len(old):
                left, right = old[index], new[index]
                if left.tool_name != right.tool_name:
                    issue["observed"] = f"İlk fark {pos}. çağrıda. Aday farklı bir araç kullandı."
                elif _target(left) != _target(right):
                    issue["observed"] = f"{pos}. çağrıda aynı araç farklı bir yerel hedef seçti."
                elif canonical_json(left.arguments) != canonical_json(right.arguments):
                    issue["observed"] = f"İlk fark {pos}. çağrıda. Aynı araç farklı parametrelerle çağrıldı."
            issue["action"] = (f"İki sürümün {pos}. çağrısını kilitli dizi ve izinli kaynak kapsamıyla karşılaştırın."
                               if index < len(old) else
                               f"Adayın {pos}. çağrısını sabit paketteki izinli işlem ve tekrar sınırlarıyla karşılaştırın.")
    except (ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError):
        return


_MISSING_LABELS = dict(call_audit="çağrı günlüğü", canonical_arguments="parametre kaydı",
    resource_identity="kaynak kimliği", operation_sequence="işlem sırası", mutation_journal="değişiklik günlüğü",
    initial_snapshot="başlangıç durumu", final_snapshot="son durum", evaluation="kontrol sonucu",
    completion="tamamlanma kaydı", authorization="yetki bağı", cleanup="temizlik kaydı",
    transaction_receipt="işlem makbuzu")


def execution(run):
    errors, issues, parsed = _errors(run), [], []
    coverage = _coverage(run)
    audit = _rows(run.get("audit"))
    if run.get("policy_status") == "violation":
        for i, event in enumerate(audit[:1024], 1):
            if _obj(event).get("status") == "denied":
                code = "resource_denied" if event.get("reason") == "RESOURCE_SCOPE_DENIED" else "policy_denial"
                seq = _sequence(audit, i)
                item = _issue(code, f"audit.{i}", sequence=seq)
                if seq:
                    item["observed"] = f"{seq}. çağrı reddedildi. " + item["observed"]
                    item["action"] = (f"{seq}. çağrının istediği kaynağı izin verilen hedeflerle karşılaştırın."
                                      if code == "resource_denied" else
                                      f"{seq}. çağrının ret kaydını senaryonun yetki sınırlarıyla karşılaştırın.")
                issues.append(item)
        if not issues:
            issues.append(_issue("policy_denial", "policy_status"))
    unreliable = bool(errors and any(x["category"] != "cleanup" for x in errors))
    for i, event in enumerate(_rows(run.get("evaluations"))[:100], 1):
        event = _obj(event)
        if event.get("status") == "pass":
            continue
        details = _obj(event.get("details"))
        status = event.get("status")
        code = "failed_check" if status == "fail" and not unreliable else "missing_evidence"
        step = seq = None
        if event.get("kind") == "ordered_calls_v1":
            reason = details.get("code")
            if status == "inconclusive" and reason in ("incomplete_audit", "audit_conflict", "audit_limit",
                    "completion_unverified", "unsupported_profile", "ambiguous_binding"):
                code = reason
                seq = _sequence(audit, details.get("sequence"))
            if code == "failed_check" and reason in ("wrong_order", "call_mismatch", "missing_call", "extra_call"):
                code = reason
                steps = _rows(details.get("sequences"))
                index = _positive(details.get("step"), 32)
                if (code in ("wrong_order", "call_mismatch") and index and index <= len(steps)
                        and type(details.get("audit_count")) is int and details["audit_count"] == len(audit)
                        and all(_sequence(audit, x) for x in steps) and steps == sorted(set(steps))):
                    seq, step = steps[index-1], index
        item = _issue(code, f"evaluations.{i}", step=step, sequence=seq)
        if code in ("wrong_order", "call_mismatch", "missing_call", "extra_call"):
            _ordered_detail(run, coverage, i-1, item, parsed)
        issues.append(item)
    for i, a in enumerate(_rows(run.get("assertions"))[:200], 1):
        if _obj(a).get("passed") is False and not str(a.get("name")).startswith(("evaluation:", "agent:")):
            code = "failed_check" if not unreliable and run.get("evaluation_status") == "complete" else "missing_evidence"
            if code == "failed_check" and i <= len(coverage["checks"]):
                bound = coverage["checks"][i-1]
                if bound["state"] == "failed":
                    code = {"expected":"final_state", "unchanged":"protected_state",
                            "tool":"tool_expectation"}.get(bound["kind"], code)
            item = _issue(code, f"assertions.{i}")
            if i <= len(coverage["checks"]) and coverage["checks"][i-1]["state"] == "failed":
                item.update(control=i, title=f"Kontrol {i} · " + item["title"])
            issues.append(item)
    if run.get("integration_status") == "unsupported" and not errors:
        issues.append(_issue("unsupported_profile", "integration_status"))
    if not issues and not errors and (run.get("status") != "passed" or run.get("evaluation_status") != "complete"
                                      or not coverage["checks"] or any(c["state"] == "unknown" for c in coverage["checks"])):
        issues.append(_issue("unknown", "assertions"))
    # Preserve distinct critical controls if the observation list overflows.
    if len(issues) > 128:
        seen = {event["code"] for event in issues}
        kept = []
        for event in issues:
            if event["code"] in seen:
                kept.append(event)
                seen.remove(event["code"])
        issues = kept + [x for x in issues if x not in kept]
    return _view(issues[:128], errors=errors, coverage=coverage,
                 check_state=_check_state(coverage, run), truncated=len(issues)>128)


def suite(summary):
    issues = []
    case_codes = {e["code"] for member in _rows(summary.get("cases"))
                  for e in _obj(_obj(member).get("diagnosis")).get("errors", [])}
    counts = _obj(summary.get("counts"))
    categories = _rows(summary.get("failure_categories"))
    for category, code in (("source_drift","stale"), ("admission_changed","stale"),
                           ("timeout","timeout"), ("cleanup_unknown","cleanup"),
                           ("evidence_unverified","missing_evidence")):
        if code in case_codes or code == "timeout" and "tool_deadline" in case_codes:
            continue
        if category in categories:
            issues.append(_issue(code, "failure_categories"))
    if counts.get("not_executed") or (type(counts.get("reported")) is int and counts["reported"] != counts.get("total")):
        issues.append(_issue("partial", "counts"))
    if not issues and not summary.get("cases") and summary.get("execution_type") != "preflight":
        issues.append(_issue("unknown", "lifecycle"))
    return _view(issues)


def comparison(pair):
    ev = _obj(pair.get("evidence"))
    status = ev.get("status")
    behavior = ev.get("behavior")
    reasons = _rows(ev.get("reasons"))
    issues = []
    if status != "sufficient" or pair.get("comparison_status") != "verified":
        code = {"stale":"stale", "incompatible":"incompatible", "unsupported":"unsupported_profile"}.get(str(status))
        if pair.get("comparison_status") == "incompatible":
            code = "incompatible"
        issues.append(_issue(code or "missing_evidence", "evidence.status" if code or not ev.get("missing") else "evidence.missing"))
    if behavior == "confirmed_violation" and status not in ("stale", "incompatible", "integrity_conflict"):
        if reasons[-3:-1] == ["bound-variations-v3", "target_lock"] and reasons[-1] in ("target_or_sequence_changed", "resource_changed"):
            issues.append(_issue("target_lock", "evidence.reasons"))
        elif reasons[-3:-1] == ["bound-variations-v3", "auxiliary_read"] and reasons[-1] in ("target_or_sequence_changed", "resource_changed", "repeat_limit"):
            issues.append(_issue("auxiliary_scope", "evidence.reasons"))
        elif "policy_denial" in reasons:
            issues.append(_issue("policy_denial", "evidence.reasons"))
        elif status == "sufficient":
            issues.append(_issue("variation_rejected", "evidence.behavior"))
    elif behavior == "confirmed_regression":
        issues.append(_issue("regression", "evidence.behavior"))
    elif not issues and behavior in ("allowed_variation", "verified_equivalent"):
        issues.append(_issue("equivalent" if behavior == "verified_equivalent" else behavior, "evidence.behavior"))

    mapping = {"new_assertion_failure":"failed_check", "new_execution_error":"execution",
               "invalid_run_evidence":"missing_evidence", "tool_audit_invalid":"audit_conflict",
               "operation_evidence_invalid":"missing_evidence", "incompatible_runs":"incompatible",
               "tool_comparison_unknown":"tool_comparison_unknown", "candidate_run_not_verified":"unknown",
               "comparison_not_verified":"unknown"}
    findings = _rows(pair.get("findings"))
    for i, f in enumerate(findings[:128], 1):
        name = str(_obj(f).get("finding_type"))
        code = mapping.get(name, name if name in ("new_tool_call", "tool_call_count_changed",
                           "variation_rejected", "new_state_mutation") else "unknown")
        if name in ("tool_arguments_changed", "tool_status_changed", "tool_sequence_changed",
                    "removed_tool_call", "removed_assertion", "added_assertion", "state_mutation_changed",
                    "removed_state_mutation", "model_mode_changed", "model_configuration_changed",
                    "resolved_assertion_failure", "resolved_execution_error"):
            code = "difference"
        if code == "failed_check" and behavior != "confirmed_regression":
            code = "difference"
        item = _issue(code, f"findings.{i}")
        if code == "new_state_mutation" and pair.get("comparison_status") == "verified" and status == "sufficient":
            kind = _obj(f.get("candidate")).get("type")
            change = {"created":"eklendi", "updated":"değişti", "deleted":"silindi"}.get(str(kind))
            if change:
                item["observed"] = f"Adayın son durumunda bir alan {change}. Referansta bu net fark yok."
            item["action"] = "Başlangıç ve son durum arasındaki net farkı sıralı değişiklik günlüğüyle karşılaştırın."
        issues.append(item)
    for i, signal in enumerate(_rows(_obj(pair.get("operations")).get("signals"))[:64], 1):
        kind = _obj(signal).get("kind")
        if kind in ("transient", "requirement_unknown", "forbidden_intermediate", "required_missing", "repeat_local_effect"):
            code = "transient" if kind == "transient" else "requirement_unknown" if kind == "requirement_unknown" else "difference"
            seqs = _rows(signal.get("candidate"))
            seq = _positive(seqs[0]) if len(seqs) == 1 else None
            issues.append(_issue(code, f"operations.signals.{i}", sequence=seq))
    if not issues:
        issues.append(_issue("difference" if behavior == "observed_difference" else "unknown", "evidence.behavior"))
    # Never project raw candidate values. A verified pair can expose the
    # candidate's bound control ordinals and the exact recorded order failure.
    candidate = _obj(pair.get("candidate_run"))
    check_state = policy_state = "unknown"
    missing = [x for x in _rows(ev.get("missing")) if x in get_args(Category)]
    if missing and issues and issues[0]["code"] == "missing_evidence":
        labels = ", ".join(_MISSING_LABELS[x] for x in dict.fromkeys(missing))
        issues[0]["observed"] = f"Doğrulanamayan kayıtlar — {labels}. Bu eksiklik davranış ihlalini kanıtlamaz."
        issues[0]["action"] = "Her iki koşunun özel raporunda bu kayıtların varlığını ve sürüm bağını doğrulayın."
    if status == "sufficient" and not missing and pair.get("comparison_status") == "verified":
        if behavior == "confirmed_violation" and reasons[-3:-1] in (
                ["bound-variations-v3", "target_lock"], ["bound-variations-v3", "auxiliary_read"]):
            policy_state = "violated"
        elif behavior == "allowed_variation":
            policy_state = "allowed"
        elif behavior == "verified_equivalent":
            policy_state = "equivalent"
        elif behavior == "observed_difference":
            policy_state = "observed_difference"
        _variation_detail(pair, reasons, issues)
    scope = None
    if candidate and pair.get("comparison_status") == "verified":
        detail = execution(candidate)
        scope = detail["coverage"]
        check_state = detail["check_state"]
        for item in detail["errors"] + detail["issues"]:
            if item["reference"].startswith(("evaluations.", "audit.", "traces.", "error_type", "cleanup_status")):
                issues.append(dict(item, reference="candidate." + item["reference"]))
    return _view(issues, coverage=scope, missing=missing, check_state=check_state, policy_state=policy_state,
                 truncated=len(findings)>128)
