# S4-05: controlled runtime observation

This document describes the S4-05 implementation and its trust boundaries.
Local acceptance evidence and GitHub CI acceptance are recorded separately;
commit, CI and technical closure require separate approval. AG-075 remains
BLOCKED / PENDING EXTERNAL VALIDATION.

## Evidence, not another execution engine

Runtime discovery projects an **already completed behavioral job**. It never
enqueues, claims, retries, recovers, approves or invokes an agent. A project actor
explicitly supplies the matching canonical private JSON report. The controller
validates its digest against the retained sealed job, re-evaluates the existing
report contract, then stores only bounded metadata. Redacted exports are not
canonical comparison or observation authority. Upload discloses the private
report to the authorized controller transiently; do not upload if this disclosure
is unacceptable. Existing finite evidence is not independent remote attestation.

The existing canonical Inventory is reused with adapter
`agentguard.runtime_observation@1.0.0`. `manifest_digest` may be null only for this
profile, because HTTP/container evidence does not necessarily carry a filesystem
source manifest. Static inventory and dispatch Binding still require that hash.
The runtime adapter is not a runnable discovery capability advertisement.

## API and custody

- POST `/api/projects/{project}/runtime-observations`: exact fields `job_id`,
  `report`, nullable `static_revision`, and a 32-hex `request_key`. Requires both
  `agent:write` and `artifact:read`, current membership and credential authority.
- GET the collection: requires `project:read` and `artifact:read`; `limit` 1–50,
  default 20; bounded page with `has_more`.
  Items explicitly say `not_rechecked`; they are not current evidence verdicts.
- GET `.../runtime-observations/{id}`: revalidates custody and authority before
  returning metadata. Retention loss, invalid seal, revoked runner/issuer or
  mismatching identities withhold the result. A registered source change makes
  the prior view historical/stale; it cannot create a new current projection.

Bindings include tenant/project, exact connection ID and source fingerprint,
suite/snapshot, case IDs/revisions/fingerprints, runner, execution ID, signed
dispatch-intent digest, spec digest, canonical report digest, job-seal digest and
optional static revision/content digest/manifest. Lease hashes are checked
against the signed intent internally; neither lease tokens nor those hashes
are returned. HMAC keys never leave the controller. New job specs include an
optional `connection_id` pin covered by the existing signed execution intent.
Old job execution remains compatible. Jobs without that pin cannot be projected;
their missing identity is not reconstructed from a similarly named connection.
No schema migration or new execution queue/protocol is introduced.
Binding equality uses canonical digests rather than Python container equality;
bool, integer and floating-point identity differences cannot appear current or
idempotent merely because Python compares their scalar values as equal.

Completed-job custody is historical: an expired former dispatch lease is not a
fresh execution permission. Current artifact retention and runner/issuer
authority must still pass. The receipt alone is historical acceptance; fetch
the view to revalidate its current integrity. Unknown root/projection/adapter
versions are rejected, even when a record has a valid HMAC under another
writer's future contract.

The control plane takes a readonly authorized snapshot, performs projection
outside the write transaction, then rechecks the exact context in one transaction.
Existing bounded objects storage holds HMAC-domain-separated immutable
`discovery_observation` and `discovery_observation_part` records plus one audit
event. Canonical private evidence is not stored again. Concurrent identical
actor/key/binding requests return one receipt; the same binding with a new key is
rejected explicitly. Different-context key reuse is rejected. Failed transactions
must leave no accepted root or partial chunks. This is not distributed exactly-once.

At most 100 records/project, 1,000 event records across cases, existing canonical
1,000-entity limits and 256 KiB projection output are accepted. Canonical input
is bounded at 2 MiB in addition to the HTTP server's body limit. Oversize is an
error, not silent truncation or complete coverage. Existing logical-storage quota
also applies. Retention of the underlying evidence remains authoritative; old
metadata cannot resurrect an expired artifact or an ALLOW decision. The metadata
quota fails closed; it does not silently remove older proof.

Both audit and net-mutation ledgers must be explicitly present. Missing ledgers
are not converted to zero events. A denied call claiming an observed effect is
contradictory and rejected. Started manifests must match the execution profile's
artifact kind; container image/base/worker identities must match the immutable
source image pin. These consistency checks do not make runner claims attestation.

## Actual observability

| Profile | What can be projected | Limits |
|---|---|---|
| Controlled Python | Signed case run/session ID and registered manifest, broker tool status/order/policy denial, journal and net environment mutation, reported timings/model ledger | Worker `started` precedes user-code import/constructor: actual `Agent.run` invocation is **unknown**. Native framework objects and internal communication are not instrumented. |
| Controlled container IPC | Same custody requirements and broker scope when the supported report contains registered manifests | Immutable image/source identity is preserved; no invented filesystem manifest or native framework instrumentation. |
| HTTP observed-only | Retained case report and externally observed declared fixture state differences | No verified remote agent instance, internal tool binding, remote call graph or native handoff. |
| Sequential Python SDK team | `project_sdk_team(plan, report)` consumes existing `run_team` / `verify_team` output; exact ordered member sessions and controller message edges, per-member tools/state | **Local SDK scope only**, no tenant/project/runner/job seal. Cannot be published as a management job observation. It is not autonomous/native-framework routing evidence. Partial or unverifiable teams fail closed. |

Execution lifecycle, tool attempt, effect status, local mutation journal, net
state difference, policy denial, model usage, cleanup and behavioral result are
independent concepts. A denied proposed mutation is labeled
`proposed_uncommitted`; it is not a committed state change. A completed broker
call with observed local state is labeled `controller_state_commit`. None proves
an external-world effect or rollback. A mutate-then-restore sequence can have
two journal entries and zero net mutations. Unknown model tokens/cost remain
unknown; provider-reported usage and configured estimates are not invoices.
Human approval/intervention and native framework delegation remain unobserved
unless a future explicit instrumentation contract supplies evidence.

Static definition matching uses exact registered entrypoint file digest and
strict integer line coordinates, never name similarity or bool/float coercion.
Missing coordinates stay unmatched. Tool matching additionally requires exact registered
contract fingerprint and tool identity. Ambiguous construction sites, capabilities
without contract identity and runtime-only actions stay unmatched/unknown.
Built-in category labels additionally require a bound controlled broker session
and the pinned built-in environment connector profile. A custom adapter named
`file.write` does not become filesystem capability evidence. Mixed/custom routes
and unbound HTTP audit names keep unknown categories. Contract effect declarations
are not proof of actual external effects.
Static potential/declared permissions are not promoted to enforced permissions.
Missing observations never prove absence. No coverage percentage or risk score
is fabricated. Projection **never** produces behavioral PASS, approval, cleanup
proof, security certification or release authorization.

## Privacy and UI

Agents → source discovery includes a separate runtime-observation disclosure.
Select a completed test for the selected connection, explicitly choose its
canonical report, optionally supply an eligible static revision, and consent to
controller disclosure. Merely opening the view performs GETs only. Refresh,
logout, project/connection changes and late responses must not leak old context.
Files/reports are not placed in URL/history/browser storage. Unknown POST results
offer inspection and same-key retry, never automatic resubmission or execution.

Only allowlisted event categories, statuses, opaque identity/path digests,
counts and existing sanitized metrics leave the projection. Arguments, literal
values, before/after state, messages, prompts, responses, endpoint values and
raw error text are omitted. Static arbitrary configuration/free-text findings
are not copied through runtime projection. Hashes are not encryption or a DLP
guarantee. Controller-side redaction policy can withhold a projection altogether.
GETs do not run reconciliation/purge or mutate business data; independent
authentication-abuse counters and normal server maintenance remain separate.

## Benchmark and future consumers

Preserve the previous 85 independent static fixtures unchanged. Eight manually
labeled runtime record fixtures separately measure journal/net/tool/denial counts
and secret omission. Real HTTP/SQLite and Docker tests exercise custody, exact
session/member bindings, rollback, crash and no-second-execution contracts.
These limited fixtures do not measure general framework accuracy or all runtime
paths; static topology and runtime binding metrics must not be conflated.

Versioned canonical evidence references and observation bindings can be consumed
by future Architecture, Security, Side Effect, Behavior, Performance, Scenario,
Fixture/Oracle and Critic stages. No AI orchestration, risk score, automatic oracle
or policy approval is implemented here. Native instrumentation and the full
interactive discovery dashboard remain future work.
