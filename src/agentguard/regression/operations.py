"""Compare bounded private broker journals. Public results contain ordinals only."""
from collections import Counter, defaultdict
from copy import deepcopy

from agentguard.core.manifest import EVALUATOR_VERSION, canonical_json, check_id, digest
from agentguard.core.paths import parse_path, values_equal
from agentguard.evaluation.diff import diff_states
from agentguard.regression.calls import MAX_BYTES, MAX_CALLS, MAX_DETAILS, _consistent
from agentguard.regression.models import OperationReview, OperationSignal, OperationSummary

MAX_CHANGES = 4096
ABSENT = object()


class Limit(Exception):
    pass


class Conflict(Exception):
    pass


def presence(run):
    """Capture omissions before validated_copy materializes Pydantic defaults."""
    if len(run.audit) > MAX_CALLS or sum(len(e.mutations) for e in run.audit) > MAX_CHANGES:
        return "limit"
    if not {"audit", "traces"} <= run.model_fields_set:
        return "missing"
    if "mutations" not in run.model_fields_set:
        return "no_final"
    for event in run.audit:
        if not {"mutations", "effect_status"} <= event.model_fields_set:
            return "missing"
        if any(not {"before", "after"} <= m.model_fields_set for m in event.mutations):
            return "missing"
    if any(not {"before", "after"} <= m.model_fields_set for m in run.mutations):
        return "missing"
    return "present"


def _value(value):
    return None if value is ABSENT else canonical_json(value)


def _apply(state, change):
    path = parse_path(change.path)
    if not path or len(path) > 64:
        raise Limit
    parent = state
    for part in path[:-1]:
        if not isinstance(parent, dict) or part not in parent:
            raise Conflict
        parent = parent[part]
    if not isinstance(parent, dict):
        raise Conflict
    key = path[-1]
    prior = parent.get(key, ABSENT)
    if change.mutation_type == "created":
        if prior is not ABSENT or change.before is not None:
            raise Conflict
    elif prior is ABSENT or not values_equal(prior, change.before):
        raise Conflict
    if change.mutation_type == "deleted":
        if change.after is not None:
            raise Conflict
        del parent[key]
    else:
        if values_equal(prior, change.after):
            raise Conflict
        parent[key] = deepcopy(change.after)
    return path, _value(prior), _value(parent.get(key, ABSENT))


def _project(run, available):
    audit = run.audit
    if len(audit) > MAX_CALLS or len(run.traces) > MAX_CHANGES or len(run.mutations) > MAX_CHANGES:
        raise Limit
    if available == "limit":
        raise Limit
    if available == "missing":
        return None
    if any(e.sequence != i or not e.tool_name for i, e in enumerate(audit, 1)):
        raise Conflict
    started = [t.tool_name for t in run.traces if t.event_type == "tool_started"]
    completed = [t.tool_name for t in run.traces if t.event_type == "tool_completed"]
    if not audit and started:
        return None
    if completed != [e.tool_name for e in audit if e.status == "completed"]:
        raise Conflict
    if not any(e.status in {"denied", "error"} for e in audit) and started != [e.tool_name for e in audit]:
        raise Conflict
    scenario = run.comparison_manifest.scenario
    evidence = run.evaluation_evidence
    if sum(len(e.mutations) for e in audit) > MAX_CHANGES:
        raise Limit
    size = 0
    for obj in (scenario.model_dump(), evidence, [m.model_dump() for m in run.mutations]):
        size += len(canonical_json(obj).encode())
        if size > MAX_BYTES:
            raise Limit
    scope = "snapshot" if scenario.evaluations else "net_delta"
    if available == "no_final" or (scenario.evaluations and not {"before", "after", "audit"} <= evidence.keys()):
        scope = "missing"
    environment = run.integration_manifest.get("environment")
    if run.integration_manifest and (not isinstance(environment, dict) or
            environment.get("kind") not in {"filesystem", "memory", "dataset"} or
            "staging" in run.integration_manifest.get("modes", [])):
        scope = "different_scope"
    counts = Counter(e.status for e in audit)
    summary = OperationSummary(attempted=len(audit), started=len(started), completed=len(completed),
                               denied=counts["denied"], failed=counts["error"], final_snapshot=scope)
    if scope in ("missing", "different_scope"):
        return summary, [], {}, {}, {}
    if scenario.evaluations and (not values_equal(evidence["before"], scenario.initial_state)
                                or not values_equal(evidence["audit"], [e.model_dump() for e in audit])):
        raise Conflict

    state = deepcopy(scenario.initial_state)
    history, reverted, seen = [], {}, defaultdict(dict)
    calls, effects = defaultdict(list), defaultdict(list)
    for event in audit:
        size += len(canonical_json(event.model_dump()).encode())
        if size > MAX_BYTES:
            raise Limit
        # A denial may include proposed changes from the pre-commit policy check.
        if event.status != "completed":
            if event.effect_status == "observed":
                raise Conflict
            continue
        if event.effect_status == "unknown":
            return None
        if bool(event.mutations) != (event.effect_status == "observed"):
            raise Conflict
        signature = (event.tool_name, canonical_json(event.arguments))
        calls[signature].append(event.sequence)
        paths = set()
        for index, change in enumerate(event.mutations):
            path, old, new = _apply(state, change)
            if path in paths:
                raise Conflict
            paths.add(path)
            seen[path].setdefault(old, event.sequence)
            if new in seen[path]:
                reverted[path] = (seen[path][new], event.sequence)
            effects[signature, path].append(event.sequence)
            history.append(((signature, index, path, change.mutation_type, old, new), event.sequence))
    if run.status == "error" or counts["denied"] or any(e.effect_status == "unknown" for e in audit):
        return summary, [], {}, {}, {}
    if scope == "snapshot" and not values_equal(state, evidence["after"]):
        raise Conflict
    net = diff_states(scenario.initial_state, state)
    if not values_equal([m.model_dump() for m in net], [m.model_dump() for m in run.mutations]):
        raise Conflict
    summary.local_changes = len(history)
    summary.reverted_paths = len(reverted)
    return summary, history, reverted, calls, effects


def _requirements(before, after, old, new, emit):
    scenario = after.comparison_manifest.scenario
    left, right = defaultdict(list), defaultdict(list)
    for run, index in ((before, left), (after, right)):
        for event in run.audit:
            if event.status == "completed":
                index[event.tool_name].append(event.sequence)
    failed = {a.assertion_id for a in after.assertions if not a.passed}
    required, optional = {}, set()
    for i, spec in enumerate(scenario.tool_expectations, 1):
        if spec.times is None:
            optional.add(spec.tool_name)
        elif spec.times:
            required[spec.tool_name] = (spec.times, i, check_id("tool", spec.tool_name))
    for i, spec in enumerate(scenario.evaluations, len(scenario.tool_expectations)+1):
        cfg = spec.config
        aid = check_id("evaluation", spec.id)
        if spec.kind in {"tool_sequence", "ordered_calls_v1"}:
            names = cfg["tools"] if spec.kind == "tool_sequence" else [s["tool_name"] for s in cfg["steps"]]
            for name, count in Counter(names).items():
                if count > required.get(name, (0,))[0]:
                    required[name] = count, i, aid
        elif spec.kind == "temporal_before":
            for name in (cfg["before"], cfg["after"]):
                required.setdefault(name, (1, i, aid))
        elif spec.kind == "tool_arguments":
            key = cfg["tool_name"], canonical_json(cfg["arguments"])
            if len(old[3].get(key, [])) >= cfg["min_calls"] > len(new[3].get(key, [])):
                emit("required_missing", old[3][key][:1], [], i, aid in failed)
        elif spec.kind == "temporal_never" and aid in failed:
            target = parse_path(cfg["path"])
            for entry, seq in new[1]:
                path = entry[2]
                if path[:len(target)] == target or target[:len(path)] == path:
                    emit("forbidden_intermediate", [], [seq], i, True)
                    break
    attempted = {e.tool_name: e.sequence for e in after.audit if e.status != "completed"}
    for name, indices in left.items():
        if name in required:
            count, ordinal, aid = required[name]
            if len(indices) >= count > len(right[name]):
                if name in attempted:
                    emit("required_incomplete", indices[:1], [attempted[name]], ordinal)
                else:
                    emit("required_missing", indices[:1], [], ordinal, aid in failed)
        elif not right[name]:
            emit("optional_removed" if name in optional else "requirement_unknown", indices[:1], [])


def review_operations(before, after, availability, status, *, evaluator_failure_only):
    result = OperationReview(status="insufficient_evidence")
    if status == "incompatible":
        return OperationReview(status="incompatible")
    for run in (before, after):
        context = run.execution_context
        if not run.comparison_manifest or not context or not run.run_manifest:
            return result
        if (context.execution_mode != "controlled" or not context.capabilities.supports_tool_observation
                or run.comparison_manifest.evaluator_version != EVALUATOR_VERSION):
            return OperationReview(status="unsupported")
        if (run.generation_ref and run.admission_status != "approved") or run.integration_status in {"unverified", "unsupported"}:
            return result
    if "limit" in availability:
        return OperationReview(status="limit")

    def emit(kind, left, right, check=None, confirmed=False):
        if len(result.signals) >= MAX_DETAILS:
            raise Limit
        classification = "observed_difference"
        if confirmed:
            classification = "confirmed_violation"
        elif kind in {"requirement_unknown", "required_incomplete"}:
            classification = "insufficient_evidence"
        elif kind in {"repeat_local_effect", "required_missing"}:
            classification = "potential_regression"
        result.signals.append(OperationSignal(kind=kind, assessment=classification,
                                             baseline=left, candidate=right, check=check))
    try:
        old = _project(before, availability[0])
        new = _project(after, availability[1])
        if not old or not new:
            return result
        result.baseline, result.candidate = old[0], new[0]
        if any(row[0].final_snapshot in {"missing", "different_scope"} for row in (old, new)):
            return result
        completions = {e.tool_name: e.sequence for e in after.audit if e.status == "completed"}
        for e in after.audit:
            if e.status != "completed":
                emit("denied" if e.status == "denied" else "failed", [], [e.sequence])
                if e.fault_id and status == "verified":
                    # The outcome validator has already checked the fault binding.
                    later = completions.get(e.tool_name, 0)
                    if later <= e.sequence:
                        raise Conflict
                    emit("recovery", [], [e.sequence, later])
        if old[0].local_changes is None or new[0].local_changes is None:
            # Interrupted work can establish an attempt, never definitive absence.
            attempts = {e.tool_name: e.sequence for e in after.audit if e.status != "completed"}
            completed = Counter(e.tool_name for e in after.audit if e.status == "completed")
            for i, check in enumerate(after.comparison_manifest.scenario.tool_expectations, 1):
                if (check.times and check.tool_name in attempts
                        and completed[check.tool_name] < check.times):
                    emit("required_incomplete", [], [attempts[check.tool_name]], i)
            result.status = "partial"
            return result
        if status != "verified":
            # A failed evaluator also makes the overall pair unverified. Only
            # cite a failed check when its spec, assertion and evidence bind.
            if (not evaluator_failure_only or before.status != "passed" or after.status != "failed" or
                    any(r.cleanup_status != "verified" or r.policy_status != "passed" for r in (before, after))):
                return result
            if not _consistent(before) or not _consistent(after):
                return result
            checks = {s.id: s for s in after.comparison_manifest.scenario.evaluations}
            proof = digest(after.evaluation_evidence)
            if any(f.id not in checks or f.evidence_digest != proof or
                   f.spec_digest != digest(checks[f.id].model_dump()) for f in after.evaluations):
                return result
            if not any(f.status == "fail" for f in after.evaluations):
                return result
            if (len(checks) != len(after.evaluations) or {f.id for f in after.evaluations} != set(checks)
                    or any(f.kind != checks[f.id].kind for f in after.evaluations)):
                return result
            assertions = {a.assertion_id: a.passed for a in after.assertions}
            if any(f.status not in {"pass", "fail"} or
                   assertions.get(check_id("evaluation", f.id)) is not (f.status == "pass")
                   for f in after.evaluations):
                return result
        else:
            result.status = "reconciled"
        _requirements(before, after, old, new, emit)
        if [k for k, _ in old[1]] != [k for k, _ in new[1]]:
            i = next((i for i, (a, b) in enumerate(zip(old[1], new[1])) if a[0] != b[0]),
                     min(len(old[1]), len(new[1])))
            emit("journal_changed", [n for _, n in old[1][i:i+1]], [n for _, n in new[1][i:i+1]])
            for path, refs in new[2].items():
                if path not in old[2]:
                    emit("transient", [], list(refs))
        for index, kind in ((3, "repeat_call"), (4, "repeat_local_effect")):
            for key, positions in new[index].items():
                prior = old[index].get(key, [])
                if len(positions) > max(1, len(prior)):
                    emit(kind, prior[:1], [positions[0], positions[-1]])
        return result
    except (Limit, RecursionError):
        return OperationReview(status="limit")
    except (Conflict, KeyError, TypeError, ValueError):
        return OperationReview(status="conflict")
