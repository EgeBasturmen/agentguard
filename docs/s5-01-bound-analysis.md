# Bound offline proposals, version 1

This controller API exercises a contract with a deterministic local mock. No risk
assessment, customer validation or provider integration is enabled. No dashboard
button advertises AI. No generation, review, approval, freeze, execution or gate
operation consumes the response. A provider success is accounting metadata only.

## Dashboard integration plan

From a connection's Discovery evidence view use an explicit current revision and
one selected evidence reference. Require a choice on ambiguity. With runtime
evidence require its retained, compatible observation and artifact access. Show
origin, authority, coverage gaps, unknown and conflicting findings alongside the
selection. On project switch or logout discard pending presentation, including
late responses. Show the offline mode, ceilings and unverified label before an
explicit request. A later suggestion card can link back to the evidence and a
separate human decision. Never map a hypothesis to a manual Source, rule or
ScenarioRepository.revise. Existing oracle validation and independent human
review with CAS remain mandatory. External sharing would require separate consent.

## API and authority

All routes use the authenticated project path /api/projects/{project}/analyses.
Require project:read and analysis:write on the current credential and role.
The analyst role may additionally be issued artifact:read for observations.
Pre-existing credentials never acquire new scopes implicitly. Provision with an
authorized issuer that holds the new scope. There is no permission migration.

* POST schema_version 1, request_key (32 lower hex), connection, revision,
  evidence_id, optionally observation. Evidence is selected from the observation
  inventory when supplied, otherwise the static inventory. Optional integer
  max_calls, max_tokens and max_cost_micro_usd only lower controller ceilings.
* GET /{id} reads the issuing credential's current bound record. The returned
  evidence_id and snapshot identify the selected reference. Findings summarize
  status and verification, dimensions preserve declared versus observed scope.
  Empty associations confer no verified fact. Agent runtime identity stays unknown
  without instrumentation. No raw prompts, source, report or model text are stored.
* POST /{id}/calls with schema_version 1, call_key (32 lower hex) and role
  analyst or critic. Both are labels for the same deterministic contract probe.
  Only an exact inspect_evidence hypothesis referencing the supplied digests can
  settle. No role orchestrator, retry, fallback or remote endpoint exists.
* POST /{id}/cancel with an empty object fences publication. Read back on lost
  response. Reusing a key with the same input returns current state and never
  invokes again. A new request_key deliberately opens an independent budget.

## Durability and limits

A request lasts 900 seconds. At most two calls share 2048 tokens and 5000
micro-USD. Reserve one call, 1024 tokens and 2500 micro-USD before releasing
the write lock. These conservative ceilings cover the fixed digest prompt and
128 output tokens. The mock reports zero actual usage. An in-flight call, crash,
invalid response or failed settlement leaves usage null and the full reservation
charged. Stop further work on that request. Inspect the ledger and audit, cancel
if possible and never infer zero usage. No automatic recovery or reissue.
Expired and cancelled requests cannot publish. A settled call is terminal.
GET can still report expired state subject to current authority and evidence.

SQLite stores one bounded HMAC-bound object per request and an audit head in the
same transaction. Project storage and object quotas apply. No additional purge
or migration. A stale signed row alone fails against the latest audit digest.
Whole-store rollback, signing-key compromise and independent remote attestation
are outside this guarantee. Source freshness concerns registered metadata, not
a rescan of physical files. Provider waits occur outside transactions. The
current controller owns reservations and revalidates custody on settlement.
A future private deployment must authenticate that boundary and retain the same
ledger, scope digest and replay controls. Authentication counters are separate.

## Independent benchmark plan

Before any model evaluation freeze versioned inputs, evidence IDs and blinded
labels by source family. Keep related revisions in one split. Two reviewers
label independently and record disagreement with a separate adjudicator.
Risk labels require evidence and explicit unknown or counterexamples. Scenario
labels specify intended behavior, preconditions, prohibited effects and duplicate
groups. Oracle labels require independent rules or human-authored ground truth,
never a trace, model answer or critic agreement. Include negative, conflicting,
stale and unsupported samples. Report per-family TP, FP, FN, abstentions,
grounding, false authority escalation, unresolved cases and correction counts.
Keep unknowns visible and undefined metrics undefined. Compare with the existing
deterministic generator on a held-out split. No Sprint 5 quality score has been
measured. The earlier construction holdout remains 4 TP, 0 FP, 2 FN (66.7% recall).


## Connection submit ownership correction

An accepted POST can reveal the new-connection action while the original
handler still awaits its follow-up reads. A second submit can therefore exist
in the same view epoch before the first handler reaches finally. An epoch alone
does not identify the handler that owns connection state. A monotonic generation
now binds each submit and is invalidated on reset. Success after each awaited
connection read, error and finally may alter state only for the current owner.
An uncertain same-project refresh remains fenced. Project change and logout
invalidate the old handler without cancelling or retrying the remote mutation.
This local ownership check offers no distributed exactly-once guarantee.

Deterministic browser regressions pause an old handler after a real POST and
list GET, start a second POST, then release either a successful or failed old
continuation. They cover same-project refresh, project switch, logout and late
accepted/lost-ACK delivery. They check two intended POSTs, no duplicate submit,
two records in the original project and zero in the other project. Historical
CI run 50704110241 had an enabled save button after refresh. Its precise callback
ordering was not recorded; the new experiments establish the mechanism without
claiming that historical order is proven. No timeout or retry policy changes.
