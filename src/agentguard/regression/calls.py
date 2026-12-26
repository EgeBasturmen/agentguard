"""Broker-local observations v1. Never persist selectors, argument values or hashes."""
from collections import Counter, defaultdict, deque

from agentguard.core.manifest import canonical_json
from agentguard.core.result import RunResult
from agentguard.regression.models import RegressionFinding

MAX_CALLS = 1024
MAX_BYTES = 2 * 1024 * 1024
MAX_DETAILS = 64
_MISSING = object()
_TYPES = {bool: "boolean", int: "integer", float: "float", str: "string",
          list: "array", dict: "object", type(None): "null"}
# A selector is only a possible target, never proof of an actual external effect.
_SELECTORS = {"filename", "document_id", "key", "id", "path", "target",
              "resource_id", "table", "record_id", "session_id", "recipient"}


def _finding(kind, message, before=None, after=None, *, invalid=False):
    return RegressionFinding(finding_type=kind, key="broker:v1",
                             severity="critical" if invalid else "info",
                             message=message, baseline=before, candidate=after)


def _unknown(reason):
    return _finding("tool_comparison_unknown", reason)


def _changes(a, b, path="", target=False):
    # Field ordinals refer to the sorted union at this node in the private pair.
    if type(a) is type(b):
        if isinstance(a, dict):
            for i, key in enumerate(sorted(a.keys() | b.keys())):
                yield from _changes(a.get(key, _MISSING), b.get(key, _MISSING),
                                    f"{path}/field:{i}", target or key in _SELECTORS)
            return
        if isinstance(a, list):
            for i in range(max(len(a), len(b))):
                yield from _changes(a[i] if i < len(a) else _MISSING,
                                    b[i] if i < len(b) else _MISSING, f"{path}/index:{i}", target)
            return
        if canonical_json(a) == canonical_json(b):
            return
    yield path, target, _TYPES.get(type(a), "missing"), _TYPES.get(type(b), "missing")


def _consistent(run):
    started = [e for e in run.traces if e.event_type == "tool_started"]
    completed = [e.tool_name for e in run.traces if e.event_type == "tool_completed"]
    if completed != [e.tool_name for e in run.audit if e.status == "completed"]:
        return False
    if len(started) != len(run.audit):
        return False
    for i, (event, call) in enumerate(zip(started, run.audit), 1):
        if call.sequence != i or not call.tool_name or event.tool_name != call.tool_name:
            return False
        # The broker schema can supply defaults for omitted arguments.
        normalized = event.payload.get("arguments")
        if isinstance(normalized, dict) and any(
            canonical_json(normalized[k]) != canonical_json(v)
            for k, v in call.arguments.items() if k in normalized
        ):
            return False
    return True


def _pairs(left, right, signatures):
    # Pair exact calls first, preserving occurrence rank even across insertions.
    available = defaultdict(deque)
    for j, key in enumerate(signatures[1]):
        available[key].append(j)
    pairs, old, new = {}, defaultdict(list), defaultdict(list)
    for i, key in enumerate(signatures[0]):
        if available[key]:
            pairs[i] = available[key].popleft()
        else:
            old[left[i].tool_name].append(i)
    for indices in available.values():
        for j in indices:
            new[right[j].tool_name].append(j)
    ambiguous = False
    for name, indices in old.items():
        if not new[name]:
            continue
        # Disambiguate multiple edits only on a unique common selector.
        def targets(events, positions):
            groups = defaultdict(list)
            for pos in positions:
                args = events[pos].arguments
                selector = {k: args[k] for k in args.keys() & _SELECTORS}
                if selector:
                    groups[canonical_json(selector)].append(pos)
            return groups

        prev, curr = targets(left, indices), targets(right, new[name])
        used = set()
        for key in prev.keys() & curr.keys():
            if len(prev[key]) == len(curr[key]) == 1:
                pairs[prev[key][0]] = curr[key][0]
                used.add(curr[key][0])
        indices = [i for i in indices if i not in pairs]
        remaining = [j for j in new[name] if j not in used]
        if not indices or not remaining:
            continue
        if len(indices) == len(remaining) == 1:
            pairs[indices[0]] = remaining[0]
        else:
            ambiguous = True
    return pairs, ambiguous


def compare_calls(before: RunResult, after: RunResult, *, ledger_present: bool):
    runs = (before, after)
    if not all(r.execution_context and r.execution_context.execution_mode == "controlled"
               and r.execution_context.capabilities.supports_tool_observation and r.run_manifest
               for r in runs):
        return [_unknown("Broker session binding unavailable; detailed calls unknown.")]
    if not ledger_present or any(not r.audit and any(t.event_type == "tool_started" for t in r.traces) for r in runs):
        return [_unknown("Missing audit ledger; detailed calls unknown.")]
    if any(len(r.audit) > MAX_CALLS for r in runs):
        return [_unknown("Call comparison limit exceeded.")]
    signatures = []
    size = 0
    for run in runs:
        keys = []
        for event in run.audit:
            args = canonical_json(event.arguments)
            size += len(args.encode("utf-8")) + len(event.tool_name.encode("utf-8"))
            if size > MAX_BYTES:
                return [_unknown("Argument comparison limit exceeded.").model_copy(update={"key": "broker:limit"})]
            keys.append((event.tool_name, args))
        signatures.append(keys)
        if not _consistent(run):
            return [_finding("tool_audit_invalid", "Audit sequence or trace is inconsistent.",
                             invalid=True)]

    left, right = before.audit, after.audit
    pairs, ambiguous = _pairs(left, right, signatures)
    findings = []
    if ambiguous:
        findings.append(_unknown("Changed call set; remaining occurrence bindings ambiguous.").model_copy(update={"key": "broker:binding"}))
    old_count, new_count = map(Counter, signatures)
    peak = None
    inversion = False
    for i, j in sorted(pairs.items()):
        a, b = left[i], right[j]
        # A surplus identical occurrence could be an insertion on either side
        # of an anchor. Never use the arbitrary queue choice to prove a swap.
        old_key, new_key = signatures[0][i], signatures[1][j]
        stable = (old_count[old_key] == new_count[new_key] if old_key == new_key
                  else old_count[old_key] == new_count[new_key] == 1
                  and not new_count[old_key] and not old_count[new_key])
        if stable:
            if not inversion and peak is not None and j < peak[1]:
                findings.append(_finding("tool_sequence_changed", "Relative broker order changed.",
                                         [peak[0]+1, i+1], [peak[1]+1, j+1]))
                inversion = True
            if peak is None or j > peak[1]:
                peak = i, j
        if not stable and (a.status != b.status or old_key != new_key):
            findings.append(_finding("tool_comparison_unknown",
                                     "Indistinguishable occurrences; positions are illustrative only."))
        if a.status != b.status and stable:
            findings.append(_finding("tool_status_changed", "Broker completion status changed.",
                                     dict(sequence=i+1, status=a.status), dict(sequence=j+1, status=b.status)))
        if signatures[0][i] != signatures[1][j]:
            for path, target, old, new in _changes(a.arguments, b.arguments):
                if len(findings) >= MAX_DETAILS:
                    return findings + [_unknown("Comparison detail limit reached; coverage incomplete.").model_copy(update={"key": "broker:limit"})]
                findings.append(_finding("tool_arguments_changed",
                    "Possible resource selector changed." if target else "Submitted argument changed.",
                    dict(sequence=i+1, path=path, type=old, possible_target=target),
                    dict(sequence=j+1, path=path, type=new, possible_target=target)))
        if len(findings) >= MAX_DETAILS:
            return findings + [_unknown("Comparison detail limit reached; coverage incomplete.").model_copy(update={"key": "broker:limit"})]
    return findings
