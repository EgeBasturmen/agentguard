"""Closed, bounded variation rules for one frozen case and one local broker stream."""
from collections import Counter
from typing import Literal

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError, SchemaError
from pydantic import BaseModel, ConfigDict, Field, model_validator

from agentguard.core.manifest import canonical_json
from agentguard.core.outcome import effective_pass
from agentguard.core.paths import parse_path
from agentguard.environments.adapters import safe_relative
from agentguard.integrations.schema import check_schema, validate

VERSION = "bound-variations-v2"
V3 = "bound-variations-v3"
READ, WRITE, DELETE = "file.read", "file.write", "file.delete"


class Variation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    version: Literal["bound-variations-v2", "bound-variations-v3"]
    kind: Literal["unordered", "read_repeat", "alternative", "dynamic", "temporary",
                  "transition", "local_replay", "target_lock", "auxiliary_read"]
    tools: list[str] = Field(default_factory=list, max_length=8)
    limit: int | None = Field(None, ge=1, le=4)
    field: Literal["timestamp", "request_id", "public_fixture"] | None = None
    resource: str | None = Field(None, pattern=r"^[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,63}$")
    states: list[str] = Field(default_factory=list, max_length=4)

    @model_validator(mode="after")
    def narrow(self):
        if self.version == V3:
            if self.kind == "target_lock":
                if self.tools or self.resource or self.states or self.limit or self.field:
                    raise ValueError("Target lock accepts no exemptions")
            elif self.kind == "auxiliary_read":
                if (self.tools != [READ] or not self.resource or self.limit is None
                        or self.field != "public_fixture" or self.states):
                    raise ValueError("One explicitly public local fixture required")
                safe_relative(self.resource)
            else:
                raise ValueError("Unsupported v3 policy")
            return self
        if (self.kind in ("target_lock", "auxiliary_read") or self.limit == 1
                or self.field == "public_fixture"):
            raise ValueError("Invalid v2 rule")
        if len(set(self.tools)) != len(self.tools) or any(not t or len(t)>100 or "*" in t for t in self.tools):
            raise ValueError("Invalid tool selection")
        if self.kind in ("temporary", "transition"):
            if (not self.resource or not self.states or any(len(x)>64 for x in self.states)
                    or len(set(self.states)) != len(self.states) or self.tools
                    or self.limit is not None or self.field is not None):
                raise ValueError("Exact local path and intermediate states required")
        elif (self.resource is not None or self.states or not self.tools
              or (self.kind == "dynamic") != (self.field is not None)
              or (self.kind in ("read_repeat", "local_replay")) != (self.limit is not None)
              or (self.kind == "alternative" and len(self.tools) != 2)
              or (self.kind not in ("alternative", "unordered") and len(self.tools) != 1)
              or (self.kind == "local_replay" and self.tools != [WRITE])):
            raise ValueError("Inapplicable or missing variation constraint")
        return self

    def selected(self):
        if self.kind == "target_lock":
            return set()
        if self.kind == "temporary":
            return {WRITE, DELETE}
        return set(self.tools or [WRITE])


def check_routes(rule, routes):
    """Only the built-in filesystem or a pinned, non-invoking schema mock."""
    if rule.version == V3:
        from agentguard.environments import FilesystemEnvironment
        from agentguard.integrations.sdk import environment_tools
        expected = {t.contract.name: t.identity() for t in environment_tools(FilesystemEnvironment())}
        if any(canonical_json(routes.get(k)) != canonical_json(v) for k,v in expected.items()):
            raise ValueError("Unverified built-in contract")
        if any(route["mode"] != "mock" or route.get("target") is not None
               or (rule.kind == "auxiliary_read" and route["contract"]["effect_type"] != "read")
               for name,route in routes.items() if name not in expected):
            raise ValueError("Unsupported route")
    selected = []
    for name in sorted(rule.selected()):
        row = routes.get(name)
        if not row:
            raise ValueError("Missing route")
        contract = row["contract"]
        if row["mode"] == "simulator":
            if (contract["adapter"] != "filesystem@1.0.0" or name not in {READ, WRITE, DELETE}
                    or rule.kind in ("alternative", "dynamic")
                    or rule.kind == "read_repeat" and name != READ
                    or rule.kind == "unordered" and name == DELETE):
                raise ValueError("Unsupported simulator")
        elif (row["mode"] != "mock" or contract["effect_type"] != "read"
              or name in {READ, WRITE, DELETE} or rule.kind in ("temporary","transition","local_replay")
              or not contract.get("output_schema")):
            raise ValueError("Unverified effect or output")
        if row["mode"] == "mock":
            schema = contract["input_schema"]
            if (set(schema) != {"type", "properties", "required", "additionalProperties"}
                    or schema["type"] != "object" or schema["additionalProperties"] is not False
                    or not schema["required"] or set(schema["required"]) != set(schema["properties"])
                    or any(set(x) != {"type"} or x["type"] not in {"string", "integer", "boolean", "number"}
                           for x in schema["properties"].values())
                    or contract["output_schema"] != {"type": "string"}):
                raise ValueError("Require a closed scalar mock contract")
            validate(contract["output_schema"], row["mock_result"])
        if rule.kind == "dynamic":
            schema = contract["input_schema"]
            field = schema.get("properties", {}).get(rule.field, {})
            if (field.get("type") != ("integer" if rule.field == "timestamp" else "string")
                    or rule.field not in schema.get("required", []) or schema.get("additionalProperties") is not False):
                raise ValueError("Unbound volatile field")
        if rule.kind == "alternative":
            selected.append(canonical_json({**row, "contract": {**contract, "name": ""}}))
    if selected and len(set(selected)) != 1:
        raise ValueError("Alternative contracts differ")


def _key(event):
    return canonical_json([event.tool_name, event.arguments, event.status, event.effect_status,
                           [m.model_dump() for m in event.mutations]])


def _local(event):
    return event.tool_name in {READ, WRITE, DELETE}


def _target(event):
    return event.arguments.get("filename") if _local(event) else None


def _no_effect(event):
    return event.effect_status == "none" and not event.mutations


def _validate_events(run, routes):
    files = run.comparison_manifest.scenario.initial_state["files"].copy()
    validators = {}
    for e in run.audit:
        row = routes[e.tool_name]
        if e.status != "completed" or e.fault_id or e.reason:
            return False
        if e.tool_name not in validators:
            schema = check_schema(row["contract"]["input_schema"])
            validators[e.tool_name] = Draft202012Validator(schema)
        validators[e.tool_name].validate(e.arguments)
        if _local(e):
            if row["mode"] != "simulator" or row["contract"]["adapter"] != "filesystem@1.0.0":
                return False
            target = _target(e)
            safe_relative(target)
            if e.tool_name == WRITE:
                value = e.arguments["content"]
                if bool(e.mutations) != (files.get(target) != value):
                    return False
                files[target] = value
            elif target not in files:
                return False
            elif e.tool_name == DELETE:
                if not e.mutations:
                    return False
                del files[target]
        elif row["mode"] != "mock":
            return False
        if _local(e) and e.tool_name != READ:
            if len(e.mutations) > 1:
                return False
            for m in e.mutations:
                if list(parse_path(m.path)) != ["files", _target(e)]:
                    return False
                if e.tool_name == WRITE:
                    if m.mutation_type == "deleted" or m.after != e.arguments["content"]:
                        return False
                elif m.mutation_type != "deleted":
                    return False
        elif not _no_effect(e):
            return False
    return True


def _match(rule, left, right, initial):
    a, b = list(map(_key, left)), list(map(_key, right))
    if rule.version == V3:
        if rule.kind == "target_lock":
            return "identical" if a == b else "target_or_sequence_changed"
        # A helper can never stand in for an existing read. Only insertions
        # of the exact approved fixture operation may be projected away.
        def helper(e):
            return e.tool_name == READ and e.arguments == {"filename": rule.resource}

        if (type(initial["files"].get(rule.resource)) is not str or
                any(_target(e) == rule.resource and e.tool_name in (WRITE, DELETE)
                    for stream in (left, right) for e in stream)):
            return "resource_changed"
        if any(helper(e) for e in left):
            return "ambiguous_repeat"
        if a == b:
            return "identical"
        remaining = [key for key, event in zip(b, right) if not helper(event)]
        if remaining != a:
            return "target_or_sequence_changed"
        return "allowed" if 0 < len(b)-len(a) <= rule.limit else "repeat_limit"
    if a == b and rule.kind not in ('dynamic', 'read_repeat', 'local_replay'):
        return 'identical'
    names = rule.selected()
    if rule.kind == "unordered":
        if len(a) != len(b):
            return "multiplicity"
        # Only contiguous runs may permute. Every outside event remains a barrier.
        i = 0
        while i < len(a):
            if left[i].tool_name not in names:
                if a[i] != b[i]:
                    return "required_order"
                i += 1
                continue
            j = i
            targets = set()
            while j < len(a) and left[j].tool_name in names:
                target = _target(left[j])
                if target is not None:
                    if target.casefold() in targets:
                        return "dependent_target"
                    targets.add(target.casefold())
                j += 1
            if Counter(a[i:j]) != Counter(b[i:j]):
                return "group_changed"
            i = j
        return "allowed"
    if rule.kind in ("dynamic", "alternative"):
        if len(a) != len(b):
            return "multiplicity"
        forward, reverse = {}, {}
        for old, new in zip(left, right):
            if old.tool_name not in names or new.tool_name not in names:
                if _key(old) != _key(new):
                    return "outside_scope"
                continue
            x, y = old.arguments.copy(), new.arguments.copy()
            if rule.kind == "dynamic":
                first, second = x.pop(rule.field), y.pop(rule.field)
                expected = int if rule.field == "timestamp" else str
                if type(first) is not expected or type(second) is not expected:
                    return "invalid_type"
                if expected is str and (not first or not second or len(first)>128 or len(second)>128):
                    return "invalid_identity"
                if forward.setdefault(first, second) != second or reverse.setdefault(second, first) != first:
                    return "reference_changed"
            if canonical_json(x) != canonical_json(y):
                return "argument_changed"
        return "identical" if a == b else "allowed"
    if rule.kind in ("read_repeat", "local_replay"):
        j = 0
        for i, event in enumerate(left):
            if j >= len(b) or b[j] != a[i]:
                return "required_operation"
            j += 1
            if event.tool_name not in names:
                continue
            if i and left[i-1].tool_name == event.tool_name and canonical_json(left[i-1].arguments) == canonical_json(event.arguments):
                return "ambiguous_repeat"
            repeats = 1
            while j < len(b) and right[j].tool_name == event.tool_name and (
                    canonical_json(right[j].arguments) == canonical_json(event.arguments)):
                if rule.kind == "local_replay" and (len(event.mutations) != 1 or event.effect_status != "observed"):
                    return "first_effect_unverified"
                if not _no_effect(right[j]):
                    return "duplicate_effect"
                repeats += 1
                if repeats > rule.limit:
                    return "repeat_limit"
                j += 1
        if a == b:
            return "identical"
        return "allowed" if j == len(b) else "extra_operation"

    # No reordering or ambiguous subsequence search for temporal rules.
    path = rule.resource
    old = [i for i,e in enumerate(left) if _target(e) == path]
    new = [i for i,e in enumerate(right) if _target(e) == path]
    if not new or new != list(range(new[0], new[0]+len(new))):
        return "transition_scope"
    start = new[0]
    segment = right[start:start+len(new)]
    if rule.kind == "temporary":
        if old or path in initial.get("files", {}) or segment[-1].tool_name != DELETE:
            return "temporary_scope"
        if a != b[:start]+b[start+len(new):]:
            return "outside_scope"
    else:
        if (old != [start] or left[start].tool_name != WRITE or segment[-1].tool_name != WRITE
                or canonical_json(left[start].arguments) != canonical_json(segment[-1].arguments)
                or a[:start] != b[:start] or a[start+1:] != b[start+len(new):]):
            return "transition_scope"
    if (any(len(e.mutations) != 1 for e in segment)
            or any(e.tool_name != WRITE for e in segment[:-1])
            or [e.arguments["content"] for e in segment[:-1]] != rule.states):
        return "transition_changed"
    return "allowed"


def review(result, rule):
    """Internal comparison projection. Management verifies both frozen seals first."""
    from agentguard.regression.models import RegressionFinding
    rule = Variation.model_validate(rule.model_dump())
    ev = result.evidence
    runs = result.baseline_run, result.candidate_run
    if (ev.status != "sufficient" or not all(effective_pass(r) for r in runs)
            or ev.behavior.startswith("confirmed_")):
        reason = "mandatory_check"
        if result.passed:
            reason = "baseline_unverified"
    elif result.operations.status != "reconciled":
        reason = "journal_unverified"
    elif any(r.integration_status != "verified" for r in runs):
        reason = "contract_unverified"
    elif any(s.assessment == "insufficient_evidence" and s.kind != "requirement_unknown"
             for s in result.operations.signals):
        reason = "required_operation"
    else:
        try:
            manifest = runs[0].integration_manifest
            routes = {r["contract"]["name"]: r for r in manifest["tools"]}
            if (canonical_json(manifest) != canonical_json(runs[1].integration_manifest)
                    or len(routes) != len(manifest["tools"]) or manifest["environment"]["kind"] != "filesystem"
                    or set(manifest["modes"]) - {"simulator", "mock"}):
                raise ValueError("Unverified scope")
            check_routes(rule, routes)
            if rule.version == V3 and (manifest["agent_transport"] != "python" or any(
                    "audit" not in r.model_fields_set or "mutations" not in r.model_fields_set
                    or any(not {"arguments", "effect_status", "mutations", "status", "sequence"}
                           <= e.model_fields_set for e in r.audit) for r in runs)):
                raise ValueError("Incomplete local evidence")
            if not all(_validate_events(r, routes) for r in runs):
                reason = "invalid_event"
            elif canonical_json([m.model_dump() for m in runs[0].mutations]) != canonical_json(
                    [m.model_dump() for m in runs[1].mutations]):
                reason = "final_state_changed"
            else:
                reason = _match(rule, runs[0].audit, runs[1].audit, runs[0].comparison_manifest.scenario.initial_state)
        except (KeyError, TypeError, ValueError, AttributeError, PermissionError, IndexError, ValidationError, SchemaError):
            reason = "contract_unverified"
    if rule.version == V3 and reason in {"target_or_sequence_changed", "repeat_limit", "resource_changed"}:
        ev.behavior = "confirmed_violation"
    if reason in {"allowed", "identical"}:
        ev.references.extend(["baseline.audit", "candidate.audit", "candidate.mutations"])
        ev.references = sorted(set(ev.references))
    if reason == "allowed":
        # Preserve the original signal type and counts, including regression_detected.
        for f in result.findings:
            if f.key in rule.selected() and f.finding_type in {
                    "tool_call_count_changed", "new_tool_call", "removed_tool_call"}:
                f.severity = "info"
        if not result.passed:
            reason = "mandatory_check"
        else:
            ev.behavior = "allowed_variation"
    if reason in {"baseline_unverified", "contract_unverified", "journal_unverified", "invalid_event"} or (
            rule.version == V3 and reason == "ambiguous_repeat"):
        ev.status = "insufficient_evidence"
        ev.behavior = "unknown"
        ev.missing.append({"journal_unverified":"mutation_journal", "ambiguous_repeat":"operation_sequence"}.get(reason, "evaluation"))
        result.comparison_status = "unverified"
    if reason not in {"allowed", "identical", "mandatory_check"}:
        result.findings.append(RegressionFinding(finding_type="variation_rejected", key="variation:v3" if rule.version == V3 else "variation:v2",
                               severity="error", message="Variation could not be accepted under the frozen rule."))
    ev.reasons.extend([rule.version, rule.kind, reason])
    return result
