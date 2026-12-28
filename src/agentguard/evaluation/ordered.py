"""One controlled run, exact projected call sequence. Never print selectors or arguments."""
from collections import Counter
from agentguard.core.manifest import canonical_json
from agentguard.execution.records import AuditEvent

MAX_EVENTS = 1024
MAX_BYTES = 2 * 1024 * 1024
_MISSING = object()


def _selected(value, path):
    for key in path:
        if type(key) is str and type(value) is dict:
            value = value.get(key, _MISSING)
        elif type(key) is int and type(value) is list and key < len(value):
            value = value[key]
        else:
            return _MISSING
    return value


def ordered_result(steps, context):
    events = context.get("audit")
    count = context.get("audit_count")
    if context.get("authoritative") is not True:
        return "inconclusive", {"code": "unsupported_profile"}
    if (context.get("audit_complete") is not True or type(events) is not list
            or type(count) is not int or len(events) != count):
        return "inconclusive", {"code": "incomplete_audit"}
    if count > MAX_EVENTS:
        return "inconclusive", {"code": "audit_limit"}
    scope = {s["tool_name"] for s in steps}
    projected = []
    size = 0
    for i, e in enumerate(events, 1):
        if (not isinstance(e, AuditEvent) or type(e.sequence) is not int or e.sequence != i
                or not e.tool_name or type(e.arguments) is not dict):
            return "inconclusive", {"code": "audit_conflict"}
        size += len(canonical_json(e.arguments).encode())
        if size > MAX_BYTES:
            return "inconclusive", {"code": "audit_limit"}
        if e.status != "completed" or e.effect_status == "unknown" or e.fault_id or e.reason:
            return "inconclusive", {"code": "completion_unverified", "sequence": i}
        if e.tool_name in scope:
            projected.append(e)

    refs = {"audit_count": count, "sequences": [e.sequence for e in projected[:32]]}
    if len(projected) != len(steps):
        code = "missing_call" if len(projected) < len(steps) else "extra_call"
        return "fail", dict(refs, code=code)
    # Identical predicates consume consecutive occurrences of that predicate.
    # Different predicates matching the same event have no implicit tie-break.
    expected = [canonical_json(s) for s in steps]
    actual = []
    for e in projected:
        matches = set()
        selected = {}
        for key, s in zip(expected, steps):
            if e.tool_name != s["tool_name"]:
                continue
            path = tuple(s["path"])
            if path not in selected:
                value = _selected(e.arguments, path)
                selected[path] = _MISSING if value is _MISSING else canonical_json(value)
            if selected[path] == canonical_json(s["value"]):
                matches.add(key)
        if len(matches) > 1:
            return "inconclusive", dict(refs, code="ambiguous_binding", sequence=e.sequence)
        actual.append(next(iter(matches), None))
    if actual == expected:
        return "pass", dict(refs, code="matched")
    code = "wrong_order" if Counter(actual) == Counter(expected) else "call_mismatch"
    step = next(i for i, pair in enumerate(zip(actual, expected), 1) if pair[0] != pair[1])
    return "fail", dict(refs, code=code, step=step)


def verify_ordered(run, spec, finding):
    """Recompute on private evidence. Count and references are covered by the finding seal."""
    ctx = run.execution_context
    manifest = run.run_manifest
    if not (ctx and ctx.execution_mode == "controlled" and ctx.capabilities.supports_tool_observation
            and manifest and manifest.started and manifest.completed and run.error_stage is None
            and {"audit", "traces"} <= run.model_fields_set):
        return False
    status, details = ordered_result(spec.config["steps"], dict(
        authoritative=True, audit_complete=True, audit=run.audit,
        audit_count=finding.details.get("audit_count")))
    if status not in {"pass", "fail"} or status != finding.status or canonical_json(details) != canonical_json(finding.details):
        return False
    lifecycle = [t.payload.get("success") for t in run.traces if t.event_type == "run_completed"]
    if len(lifecycle) != 1 or lifecycle[0] is not True:
        return False
    events = [t for t in run.traces if t.event_type in {"tool_started", "tool_completed"}]
    if len(events) != 2 * len(run.audit):
        return False
    for i, call in enumerate(run.audit):
        start, end = events[2*i:2*i+2]
        args = start.payload.get("arguments")
        if (start.event_type != "tool_started" or end.event_type != "tool_completed"
                or start.tool_name != call.tool_name or end.tool_name != call.tool_name
                or not isinstance(args, dict) or any(k not in args or canonical_json(args[k]) != canonical_json(v)
                                                     for k, v in call.arguments.items())):
            return False
    return True
