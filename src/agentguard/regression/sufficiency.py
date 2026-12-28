"""Versioned, derived comparison requirements. No caller-supplied exemptions."""
from typing import Literal

from pydantic import BaseModel, ConfigDict

from agentguard.core.manifest import EVALUATOR_VERSION, digest
from agentguard.core.outcome import effective_pass

PROFILE = "evidence-required-v1"
Category = Literal["call_audit", "canonical_arguments", "resource_identity",
                   "operation_sequence", "mutation_journal", "initial_snapshot",
                   "final_snapshot", "evaluation", "completion", "authorization",
                   "cleanup", "transaction_receipt"]


class ComparisonPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    version: Literal["evidence-required-v1"] = PROFILE
    evaluator: str = EVALUATOR_VERSION
    required: tuple[Category, ...]
    scope: Literal["broker", "observed"]
    checks_digest: str


class EvidenceAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    policy: ComparisonPolicy
    policy_digest: str
    status: Literal["sufficient", "insufficient_evidence", "unsupported", "incompatible",
                    "integrity_conflict", "stale", "unverified"]
    behavior: Literal["unknown", "verified_equivalent", "allowed_variation",
                      "confirmed_regression", "observed_difference", "confirmed_violation"]
    missing: list[Category]
    reasons: list[str]
    references: list[str]


def derive(scenario, controlled, approved):
    required = {"evaluation", "completion"}
    kinds = {e.kind for e in scenario.evaluations}
    if approved:
        required.add("authorization")
    if controlled:
        required.update(("cleanup", "authorization", "call_audit", "operation_sequence",
                         "canonical_arguments", "resource_identity"))
    if scenario.tool_expectations or kinds & {"tool_arguments", "tool_sequence", "ordered_calls_v1", "temporal_before", "fault_recovery"}:
        required.add("call_audit")
    if kinds & {"tool_arguments", "ordered_calls_v1"}:
        required.update(("canonical_arguments", "resource_identity"))
    if kinds & {"tool_sequence", "ordered_calls_v1", "temporal_before", "fault_recovery"}:
        required.add("operation_sequence")
    if scenario.expected_state or scenario.forbidden_changes or scenario.invariants or kinds & {
            "state_equals", "temporal_never", "coding_files"}:
        required.update(("initial_snapshot", "final_snapshot"))
    if "temporal_never" in kinds or (controlled and approved and "final_snapshot" in required):
        required.add("mutation_journal")
    return ComparisonPolicy(required=tuple(sorted(required)), scope="broker" if controlled else "observed",
                            checks_digest=digest(scenario.model_dump(mode="json", exclude={"generation"})))


def assess(runs, availability, status, findings, operations):
    before, after = runs
    controlled = any(r.run_manifest or (r.execution_context and r.execution_context.execution_mode == "controlled") for r in runs)
    manifest = before.comparison_manifest or after.comparison_manifest
    if not manifest:
        return EvidenceAssessment(policy=ComparisonPolicy(required=("evaluation",), scope="observed",
                                  checks_digest=digest(None)), policy_digest=digest(None),
                                  status="unverified", behavior="unknown", missing=["evaluation"],
                                  reasons=["missing_manifest"], references=[])
    policy = derive(manifest.scenario, controlled, any(r.generation_ref for r in runs))
    missing, reasons, refs = set(), set(), set()
    types = {f.finding_type for f in findings}
    invalid = "tool_audit_invalid" in types or operations.status == "conflict"
    unsupported = False
    stale = False
    for side, r, available in zip(("baseline", "candidate"), runs, availability):
        if not r.comparison_manifest or r.evaluation_status != "complete":
            missing.add("evaluation")
        elif r.comparison_manifest.evaluator_version != EVALUATOR_VERSION:
            status = "incompatible"
        if r.admission_status == "stale":
            stale = True
        if r.generation_ref and (r.admission_status != "approved" or not r.approval_evidence):
            missing.add("authorization")
        if r.integration_status == "unsupported":
            unsupported = True
        if manifest.scenario.evaluations:
            for key, category in (("before", "initial_snapshot"), ("after", "final_snapshot"),
                                  ("audit", "call_audit")):
                if key not in r.evaluation_evidence:
                    missing.add(category)
            if not r.evaluations:
                missing.add("evaluation")
        if "final_snapshot" in policy.required and "mutations" not in r.model_fields_set:
            missing.add("final_snapshot")
        if "ordered_calls_v1" in {s.kind for s in manifest.scenario.evaluations}:
            if not controlled:
                unsupported = True
            for finding in r.evaluations:
                if finding.kind == "ordered_calls_v1" and finding.status in {"inconclusive", "error"}:
                    missing.add("operation_sequence")
                    if finding.details.get("code") == "audit_conflict":
                        invalid = True
                    if finding.details.get("code") == "ambiguous_binding":
                        reasons.add("occurrence_binding_unresolved")
        if not controlled:
            # Local observation counts trace events, not broker receipts.
            if "call_audit" in policy.required and "traces" not in r.model_fields_set:
                missing.add("call_audit")
            continue
        if (not r.execution_context or r.execution_context.execution_mode != "controlled"
                or not r.execution_context.capabilities.supports_tool_observation):
            unsupported = True
        if not r.run_manifest or not r.run_manifest.completed or not r.run_manifest.started:
            missing.add("completion")
        if r.cleanup_status != "verified":
            missing.add("cleanup")
        if r.policy_status == "unknown":
            missing.add("authorization")
        if "audit" not in r.model_fields_set or (not r.audit and any(
                t.event_type.startswith("tool_") for t in r.traces)):
            missing.add("call_audit")
            refs.add(side + ".audit")
        if "traces" not in r.model_fields_set:
            missing.add("operation_sequence")
        # A net delta can establish final state without a second full snapshot.
        # Journal proof is mandatory for recorded effects and temporal checks.
        if available == "missing" and (r.mutations or "mutation_journal" in policy.required or
                any(e.mutations or e.effect_status != "none" or
                    "effect_status" in e.model_fields_set or "mutations" in e.model_fields_set for e in r.audit)
                or any(s.kind == "temporal_never" for s in manifest.scenario.evaluations)):
            missing.add("mutation_journal")
        if any(e.effect_status == "unknown" for e in r.audit):
            missing.add("completion")
    if controlled:
        if operations.status == "unsupported" and status != "incompatible":
            unsupported = True
        if operations.status == "limit":
            missing.add("operation_sequence")
            reasons.add("comparison_limit")
        if operations.status == "partial":
            missing.add("completion")
        if any(s and s.final_snapshot == "different_scope" for s in (operations.baseline, operations.candidate)):
            unsupported = True
        for f in findings:
            if f.finding_type == "tool_comparison_unknown" and f.key == "broker:limit":
                missing.add("canonical_arguments")
                reasons.add("comparison_limit")
            if f.finding_type == "tool_comparison_unknown" and f.key == "broker:binding":
                missing.add("resource_identity")
                reasons.add("occurrence_binding_unresolved")
    # Never turn a telemetry gap into an assertion failure. Preserve separately
    # established violations even when another check has no evidence.
    denied = after.policy_status == "violation" and any(e.status == "denied" for e in after.audit)
    confirmed = any(s.assessment == "confirmed_violation" for s in operations.signals)
    if status == "verified" and "new_assertion_failure" in types:
        confirmed = True
    if "operation_sequence" in missing:
        reasons.add("sequence_unverifiable")
    if invalid:
        state = "integrity_conflict"
    elif status == "incompatible":
        state = "incompatible"
    elif stale:
        state = "stale"
    elif unsupported:
        state = "unsupported"
    elif missing:
        state = "insufficient_evidence"
    elif status != "verified":
        state = "unverified"
    else:
        state = "sufficient"
    behavior = "unknown"
    if state not in {"integrity_conflict", "incompatible", "stale"}:
        if denied:
            behavior = "confirmed_violation"
            reasons.add("policy_denial")
        elif confirmed:
            behavior = "confirmed_regression"
            reasons.add("failed_check")
        elif state == "sufficient" and effective_pass(after) and effective_pass(before):
            behavior = "observed_difference" if findings or operations.signals else "verified_equivalent"
    if state != "sufficient":
        reasons.add(state)
        for side, run in zip(("baseline", "candidate"), runs):
            if run.comparison_manifest:
                refs.add(side + ".comparison_manifest")
    if confirmed or denied:
        refs.add("candidate.assertions" if confirmed else "candidate.audit")
    return EvidenceAssessment(policy=policy, policy_digest=digest(policy.model_dump(mode="json")),
                              status=state, behavior=behavior, missing=sorted(missing),
                              reasons=sorted(reasons), references=sorted(refs))
