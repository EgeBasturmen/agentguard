"""One typed comparison and release decision for all presentation surfaces."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from agentguard.core.outcome import effective_pass
from agentguard.core.result import RunResult
from agentguard.regression.sufficiency import EvidenceAssessment


RegressionType = Literal[
    "variation_rejected",
    "new_assertion_failure", "resolved_assertion_failure", "removed_assertion",
    "added_assertion", "new_tool_call", "removed_tool_call",
    "tool_call_count_changed", "new_state_mutation", "removed_state_mutation",
    "state_mutation_changed", "new_execution_error", "resolved_execution_error",
    "candidate_run_not_verified", "comparison_not_verified", "incompatible_runs",
    "invalid_run_evidence", "operation_evidence_invalid", "tool_audit_invalid", "tool_comparison_unknown",
    "tool_status_changed", "tool_arguments_changed", "tool_sequence_changed",
    "model_mode_changed", "model_configuration_changed",
]


class RegressionFinding(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    finding_type: RegressionType
    key: str
    severity: Literal["info", "warning", "error", "critical"] = "error"
    message: str
    baseline: Any = None
    candidate: Any = None


class OperationSignal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["journal_changed", "transient", "forbidden_intermediate",
                  "required_missing", "required_incomplete", "optional_removed",
                  "requirement_unknown", "repeat_call", "repeat_local_effect",
                  "recovery", "denied", "failed"]
    assessment: Literal["observed_difference", "confirmed_violation",
                        "potential_regression", "insufficient_evidence"]
    # One-based broker sequence numbers and manifest check ordinals only.
    baseline: list[int] = Field(default_factory=list, max_length=2)
    candidate: list[int] = Field(default_factory=list, max_length=2)
    check: int | None = None


class OperationSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    attempted: int
    started: int
    denied: int
    failed: int
    completed: int
    local_changes: int | None = None
    reverted_paths: int | None = None
    final_snapshot: Literal["net_delta", "snapshot", "missing", "different_scope"]
    external_commit: Literal["unknown"] = "unknown"
    rollback: Literal["unknown"] = "unknown"


class OperationReview(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    version: Literal["operation-v1"] = "operation-v1"
    status: Literal["reconciled", "unsupported", "incompatible", "insufficient_evidence",
                    "conflict", "limit", "partial"]
    baseline: OperationSummary | None = None
    candidate: OperationSummary | None = None
    signals: list[OperationSignal] = Field(default_factory=list, max_length=64)


class ComparisonResult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    baseline_name: str
    candidate_name: str
    baseline_run: RunResult
    candidate_run: RunResult
    comparison_status: Literal["verified", "incompatible", "unverified"]
    evidence: EvidenceAssessment | None = None
    operations: OperationReview | None = None
    findings: list[RegressionFinding] = Field(default_factory=list)

    @computed_field
    @property
    def blocking_regressions(self) -> int:
        return sum(f.severity in {"error", "critical"} for f in self.findings)

    @computed_field
    @property
    def regression_detected(self) -> bool:
        changes = {
            "new_assertion_failure", "removed_assertion", "new_tool_call",
            "tool_call_count_changed", "new_state_mutation", "state_mutation_changed",
        }
        return any(f.finding_type in changes for f in self.findings) or (
            self.candidate_run.status == "error" and self.baseline_run.status != "error"
        )

    @computed_field
    @property
    def no_regression(self) -> bool:
        return self.comparison_status == "verified" and self.evidence is not None and self.evidence.status == "sufficient" and not self.regression_detected

    @computed_field
    @property
    def passed(self) -> bool:
        return (
            self.comparison_status == "verified"
            and self.evidence is not None and self.evidence.status == "sufficient"
            and self.blocking_regressions == 0
            and effective_pass(self.candidate_run)
        )

    @computed_field
    @property
    def gate_decision(self) -> Literal["ALLOW", "BLOCK"]:
        return "ALLOW" if self.passed else "BLOCK"

    @computed_field
    @property
    def failure_reasons(self) -> list[str]:
        reasons = [f.message for f in self.findings if f.severity in {"error", "critical"}]
        if not self.evidence or self.evidence.status != "sufficient":
            reasons.append("Comparison evidence could not be verified.")
        if not effective_pass(self.candidate_run):
            reasons.append("Candidate run did not pass execution, evaluation and cleanup checks.")
        return reasons


# Keep the existing Python import path working.
RegressionResult = ComparisonResult
