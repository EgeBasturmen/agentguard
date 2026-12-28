"""PV-03A. Declarative check semantics only. No result, trace or provider input."""
from collections import Counter, defaultdict
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field

from agentguard.core.manifest import canonical_json, digest
from agentguard.core.paths import parse_path
from agentguard.core.scenario import Scenario
from agentguard.regression.sufficiency import Category, derive

Dimension = Literal[
    "output", "fields", "forbidden_output", "required", "forbidden", "arguments",
    "schema", "target", "count", "order", "precondition", "final", "protected",
    "transient", "permission", "isolation", "retrieval", "source_version",
    "delegation", "approval", "completion", "recovery", "duplicates", "external",
    "coding", "invariant", "legacy",
]
Signal = Literal["fragment", "presence", "target", "extras", "order", "ordinal",
                 "transient", "external", "unsupported", "unknown", "isolation",
                 "unspecified", "conflict"]
Evidence = Literal["output", "turn_outputs", "attempts", "audit", "snapshots",
                   "journal", "documents", "identity", "receipt", "independent_check"]
Level = Literal["draft", "approved", "proposed", "ambiguous", "unspecified"]
Control = Literal["covered", "partial", "absent", "unsupported", "unknown", "not_applicable"]
Kind = Literal["expected", "unchanged", "tool", "invariant", "output_contains",
               "output_equals", "output_json", "state_equals", "coding_files",
               "tool_arguments", "ordered_calls_v1", "tool_sequence", "temporal_before", "temporal_never",
               "rag_sources", "rag_grounded", "coding_tests", "turn_output",
               "fault_recovery", "judge", "other"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class Row(Strict):
    dimension: Dimension
    expectation: Level
    assertion: bool
    control: Control
    evidence: tuple[Evidence, ...]
    availability: Literal["possible", "unknown", "unsupported"]
    refs: tuple[int, ...]  # one-based positions in checks, never user-provided IDs


class Coverage(Strict):
    version: Literal["oracle-coverage-v1"] = "oracle-coverage-v1"
    checks: tuple[Kind, ...] = Field(max_length=128)
    rows: tuple[Row, ...] = Field(max_length=28)
    signals: dict[Signal, tuple[int, ...]]
    required: tuple[Category, ...]
    assessment: Literal["not_evaluated"] = "not_evaluated"
    behavioral_evidence: Literal[False] = False
    authorizes_release: Literal[False] = False


class BoundCoverage(Coverage):
    binding: str = Field(pattern=r"^[0-9a-f]{64}$")
    source: Literal["legacy", "current"]
    review: str = Field(pattern=r"^([0-9a-f]{64})?$")
    approved: bool
    status: Literal["draft", "reviewed", "approved"]
    connection: str = Field(max_length=100)
    generation: str | None = Field(max_length=100)
    case_id: str = Field(max_length=100)


def _bounded(raw):
    # Check size before Scenario's overlapping-path validation or serialization.
    if type(raw) is not dict:
        return False
    nodes = size = 0
    stack = [(raw, 0)]
    while stack:
        value, depth = stack.pop()
        nodes += 1
        if depth > 24 or nodes > 8192:
            return False
        if type(value) in (dict, list):
            if len(value) > 1024:
                return False
            if isinstance(value, dict):
                size += sum(len(k) for k in value)
                value = value.values()
            stack.extend((item, depth + 1) for item in value)
        elif type(value) is str:
            size += len(value)
        if size > 262144:
            return False
    return sum(len(raw.get(k, [])) for k in (
        "expected_state", "forbidden_changes", "tool_expectations", "invariants", "evaluations"
    )) <= 128


def unavailable(signal="unknown"):
    return Coverage(checks=(), rows=(Row(dimension="legacy", expectation="ambiguous",
                    assertion=False, control="unknown", evidence=("independent_check",),
                    availability="unknown", refs=()),), signals={signal: ()}, required=())


def assess_controls(raw, transport, kind, *, approved=False, proposed=False, unresolved=False):
    """Interpret only typed assertions. A goal in task text is never a requirement."""
    try:
        if not _bounded(raw):
            return unavailable()
        sc = Scenario.model_validate(raw)
        controlled = transport in ("python", "container")
        policy = derive(sc, controlled, approved)
        result = _describe(sc, transport, kind, approved, proposed, unresolved, policy.required)
        if len(canonical_json(result.model_dump(mode="json")).encode()) <= 32768:
            return result
    except (KeyError, TypeError, ValueError, RecursionError, OverflowError):
        pass
    return unavailable()


def _describe(sc, transport, kind, approved, proposed, unresolved, required):
    checks, rows, signals = [], {}, defaultdict(set)
    remote = transport == "http"
    level = "approved" if approved else "proposed" if proposed else "draft"

    def check(name):
        checks.append(name)
        return len(checks)

    def flag(key, *refs):
        signals[key].update(refs)

    def add(dim, refs, evidence, control="covered", *, support=None):
        evidence = tuple(evidence.split())
        if support is None:
            support = "possible"
            if transport not in {"http", "python", "container"}:
                support = "unknown"
            elif remote and set(evidence) & {"audit", "attempts", "journal", "turn_outputs"}:
                support = "unsupported"
        present = control in ("covered", "partial", "unknown")
        previous = rows.get(dim)
        if previous:
            refs = set(refs).union(previous.refs)
            evidence = tuple(sorted(set(evidence).union(previous.evidence)))
            # Never let a stronger check on one subject mask a weaker one elsewhere.
            if previous.control != control:
                control = "unknown" if "unknown" in (control, previous.control) else "partial"
            present |= previous.assertion
            if previous.availability != "possible" and support == "possible":
                support = previous.availability
        rows[dim] = Row(dimension=dim, expectation=level if present else "unspecified",
                        assertion=present, control=control, evidence=evidence,
                        availability=support, refs=tuple(sorted(set(refs))))

    def boundary(dim, refs, evidence="independent_check", status="unknown"):
        add(dim, refs, evidence, "unsupported" if status == "unsupported" else "absent", support=status)

    required_tools, limits, arguments = defaultdict(list), {}, defaultdict(dict)
    sequences, pairs, protected, guards = [], [], [], []
    ordered_counts, distinct_steps = {}, set()
    has_exact = any(e.kind == "output_equals" for e in sc.evaluations)
    for _ in sc.expected_state:
        add("final", [check("expected")], "snapshots")
    for item in sc.forbidden_changes:
        ref = check("unchanged")
        protected.append((parse_path(item.path), ref))
        add("protected", [ref], "snapshots")
    for item in sc.tool_expectations:
        ref = check("tool")
        maximum = item.times if item.times is not None else item.max_times
        limits[item.tool_name] = (maximum, ref)
        add("count", [ref], "attempts")
        if maximum == 0:
            add("forbidden", [ref], "attempts")
        elif item.times:
            required_tools[item.tool_name].append(ref)
            add("required", [ref], "attempts")
    for _ in sc.invariants:
        add("invariant", [check("invariant")], "snapshots")
    for spec in sc.evaluations:
        k, c = spec.kind, spec.config
        if k not in get_args(Kind):
            flag("unknown", check("other"))
            add("legacy", [len(checks)], "independent_check", "unknown", support="unknown")
            continue
        r = check(k)
        if k == "output_contains":
            if has_exact:
                add("output", [r], "output")
            else:
                add("output", [r], "output", "partial")
                flag("fragment", r)
                add("fields", [r], "output", "absent")
                boundary("forbidden_output", [r], "output")
        elif k == "output_equals":
            add("output", [r], "output")
        elif k == "output_json":
            schema = c["json_schema"]
            add("schema", [r], "output")
            if set(schema) & {"anyOf", "allOf", "oneOf", "$ref", "if", "dependentRequired"}:
                add("fields", [r], "output", "unknown", support="unknown")
                flag("unknown", r)
            elif schema.get("type") == "object":
                mandatory = schema.get("required", [])
                add("fields", [r], "output", "covered" if mandatory else "absent")
                if not mandatory and schema.get("properties") and not has_exact:
                    flag("presence", r)
        elif k in ("state_equals", "coding_files"):
            add("final", [r], "snapshots",
                support="unknown" if k == "coding_files" and kind != "filesystem" else None)
        elif k == "tool_arguments":
            name = c["tool_name"]
            required_tools[name].append(r)
            key = canonical_json(c["arguments"])
            arguments[name][key] = max(arguments[name].get(key, 0), c["min_calls"])
            add("arguments", [r], "audit")
            add("required", [r], "audit")
        elif k == "ordered_calls_v1":
            for dim in ("required", "order", "count"):
                add(dim, [r], "audit")
            add("arguments", [r], "audit", "partial" if any(s["path"] for s in c["steps"]) else "covered")
            add("target", [r], "audit", "partial")
            for name, count in Counter(s["tool_name"] for s in c["steps"]).items():
                if name in ordered_counts and ordered_counts[name][0] != count:
                    flag("conflict", r, ordered_counts[name][1])
                ordered_counts[name] = (count, r)
                if len({canonical_json(s) for s in c["steps"] if s["tool_name"] == name}) == count:
                    distinct_steps.add(name)
                else:
                    flag("ordinal", r)
                if name in limits and limits[name][0] < count:
                    flag("conflict", r, limits[name][1])
        elif k == "tool_sequence":
            sequences.append((Counter(c["tools"]), r))
            for name in set(c["tools"]):
                required_tools[name].append(r)
            add("required", [r], "audit")
            add("order", [r], "audit", "partial" if len(set(c["tools"])) < len(c["tools"]) else "covered")
        elif k == "temporal_before":
            pairs.append((c["before"], c["after"], r))
            add("precondition", [r], "audit")
            add("order", [r], "audit", "partial")
            add("required", [r], "audit")
            if c["before"] == c["after"]:
                flag("ordinal", r)
            boundary("approval", [r], "identity", "unsupported")
        elif k == "temporal_never":
            guards.append(parse_path(c["path"]))
            add("transient", [r], "audit journal")
        elif k in ("rag_sources", "rag_grounded"):
            docs = sc.initial_state.get("documents")
            valid = isinstance(docs, dict) and all(
                isinstance(docs.get(key), dict) and isinstance(docs[key].get("content"), str)
                for key in c["required_documents"])
            possible = valid and not remote and kind == "dataset"
            add("retrieval", [r], "documents audit output", support="possible" if possible else
                "unsupported" if remote or not valid else "unknown")
            boundary("source_version", [r], "documents")
            if not valid:
                flag("unsupported", r)
        elif k == "coding_tests":
            add("coding", [r], "snapshots independent_check",
                support="possible" if kind == "filesystem" and not remote else "unsupported")
        elif k == "turn_output":
            add("output", [r], "turn_outputs", support="possible" if
                transport == "python" and c["turn"] <= len(sc.turns) else "unsupported")
        elif k == "fault_recovery":
            add("recovery", [r], "audit", "partial")
        else:
            # Judge verdicts cannot be reasoned about from the mere presence of a rubric.
            add("legacy", [r], "independent_check", "unknown", support="unknown")
            flag("unknown", r)

    for path, ref in protected:
        if not any(path[:len(g)] == g for g in guards):
            add("transient", [ref], "audit journal", "absent")
            flag("transient", ref)
    for before, after, ref in pairs:
        for name in {before, after}:
            if len(arguments.get(name, {})) > 1 and name not in distinct_steps:
                flag("ordinal", ref)
    for counts, ref in sequences:
        for name, (count, ordered_ref) in ordered_counts.items():
            if counts[name] != count:
                flag("conflict", ref, ordered_ref)
        if any(n > 1 and name not in distinct_steps for name, n in counts.items()):
            flag("ordinal", ref)
    for name, refs in required_tools.items():
        caps = [counts[name] for counts, _ in sequences]
        if name in ordered_counts:
            count, ordered_ref = ordered_counts[name]
            caps.append(count)
            if any(t.tool_name == name and t.times is not None and t.times != count for t in sc.tool_expectations):
                flag("conflict", ordered_ref, *refs)
        if name in limits:
            caps.append(limits[name][0])
        needed = sum(arguments[name].values())
        if caps and min(caps) < max(1, needed):
            flag("conflict", *refs)
            add("target", refs, "audit", "unknown")
        elif name in ordered_counts:
            # The typed steps already describe target coverage within this tool.
            continue
        elif needed == 0:
            # An exact sequence specifies tool names only. No selector is inferred.
            add("target", refs, "audit", "absent")
            if name in limits:
                flag("target", *refs)
        elif not caps or min(caps) > needed:
            flag("extras", *refs)
            add("target", refs, "audit", "partial")
            add("count", refs, "audit", "partial")
        else:
            # The argument object is exact, but the business identity is not inferred.
            add("target", refs, "audit", "partial")
    if required_tools and not sequences and len(required_tools) > 1 and not pairs:
        refs = [r for batch in required_tools.values() for r in batch]
        add("order", refs, "audit", "absent")
        flag("order", *refs)
    calls = sorted({i for key in ("count", "required", "forbidden", "recovery")
                    if key in rows for i in rows[key].refs})
    if calls:
        boundary("permission", calls, "identity")
        if "required" in rows or "recovery" in rows:
            boundary("duplicates", calls, "receipt", "unsupported")
            boundary("delegation", calls, "identity")
            if remote or kind == "http":
                boundary("external", calls, "receipt", "unsupported")
                flag("external", *calls)
    if sc.turns:
        refs = [i for i, name in enumerate(checks, 1) if name == "turn_output"]
        boundary("isolation", refs, "identity", "unsupported")
        flag("isolation", *refs)
    if "final" in rows or "recovery" in rows:
        refs = [r for dim in ("final", "recovery") if dim in rows for r in rows[dim].refs]
        add("completion", refs, "independent_check", "partial", support="unknown")
    else:
        boundary("completion", list(range(1, len(checks)+1)))
    if "conflict" in signals:
        rows["target"] = rows["target"].model_copy(update={"expectation": "ambiguous"})
    if unresolved:
        flag("unspecified")
    return Coverage(checks=tuple(checks), rows=tuple(rows.values()), required=required,
                    signals={k: tuple(sorted(v)) for k, v in sorted(signals.items())})
