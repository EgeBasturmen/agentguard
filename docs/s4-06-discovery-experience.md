# Unified discovery experience — S4-06

Local acceptance evidence is reported separately for the exact source snapshot.
This document describes the implementation contract, not technical closure.
Full CI and publication require separate authorization.

The Agents workspace keeps the existing vanilla JavaScript application shell.
A bounded presentation module (`discovery.js`) provides six connection-scoped
views: overview, architecture, tools/capabilities, runtime observations,
evidence/coverage and immutable history. Existing static analysis controls remain
available. No new execution engine, inventory model, database migration or
private evidence store is introduced.

## Read contracts

* `GET /api/projects/{project}/connections/{connection}/discovery-dashboard`
  returns authenticated operations and revision references. Limit 1–50, offset
  0–100, at most 100 project discovery operations. A limit violation fails rather
  than silently truncating coverage. Only a sole current revision with verified
  source binding may be automatically selected. Unknown validity suppresses
  automatic selection; multiple current revisions require an explicit choice.
* `GET .../connections/{connection}/observation-jobs` lists completed, bound jobs,
  with per-job custody eligibility. Limit 1–50, offset 0–10000. Ineligible records
  are not relabelled as missing or successful.
* `GET .../runs/{job}/observation-options` checks retained evidence, signed job,
  source, runner authority and compatible static revisions. Selection is a
  convenience, not a reservation of publication authority.
* Existing observation listing accepts bounded offset and connection filtering.
  Listing is explicitly `not_rechecked`; selecting a record invokes the existing
  custody-validated detail endpoint. Publication still rechecks every binding.

These reads use the existing readonly snapshot, project/tenant authorization and
redaction. They do not claim, execute, reconcile, approve, recover, purge or
publish. Authentication abuse accounting remains a separate database write;
independent server maintenance is not caused by dashboard viewing. Storage
timestamps are not signed discovery content or remote attestation.

## Interpretation and privacy

Definitions, construction sites and controlled runtime sessions remain distinct.
A worker start is not proof of Agent.run or a native framework instance. Static
potential, registration, declared permission, observed behavior and enforcement
are separate dimensions. Missing data and old static-only producer output are
unknown, not proof that tools or capabilities are absent. Counts describe the
selected bounded records, not global coverage, risk or all execution paths.

Graph labels are opaque indexes. Raw source, symbols, prompt text, private paths
and untrusted free text are not graph labels. Directed relations also have a
keyboard-accessible textual list. Node, relation, tool, evidence and event pages
are bounded. Source/authority invalidation clears current summaries. Historical
stale data is labelled and never grants current execution authority.

Runtime observations reuse existing canonical private evidence. The customer
must select a local report file and check the initially unchecked disclosure
consent. No cache access, automatic upload or browser credential storage is added.
Raw canonical JSON is sent unchanged so numeric identity is preserved. Only the
existing allowlisted projection is persisted. Redacted exports are not canonical
comparison or observation authority. Retention/custody failures remain errors.

No view or observation produces behavioral PASS, ALLOW, cleanup proof,
certification, approval or release authorization. Static/runtime digest and HMAC
bindings are not independent remote attestation.

## Remaining manual steps and compatibility

Private runner installation/enrollment, workspace authorization, explicit static
analysis, oracle review, execution approval, local private report selection and
disclosure remain deliberate steps. Compatible source and job selection reduce
manual ID copying; an advanced revision entry remains for older servers. Missing
new endpoints display unsupported/unknown rather than inferring success.

Old static, topology and runtime endpoints remain supported. Native framework
execution/instrumentation, complete dynamic call graphs, GitHub onboarding and
automatic runner-owned observation are not implemented here. The 93 previously
labelled benchmark fixtures remain independent of the UI and unchanged. Their
limited synthetic scores are not general framework or customer-pilot guarantees.

Six additional independent broader holdouts retain their original manual labels.
Construction-node counts measure TP=4, FP=0, FN=2 (precision 100%, recall 66.7%);
edge counts measure TP=1, FP=0, FN=0. All emitted findings have evidence grounding.
The generic factory and dynamic constructor are unresolved misses, not successful
discovery. This count holdout does not measure exact edge endpoint correctness;
the existing labelled topology benchmark does. Supported-profile scores cannot
be generalized to these broader forms or all frameworks.

## Future analysis consumers

Sprint 5 can consume versioned inventory, provenance, source revision and evidence
identities. AI proposals must remain distinct from observation, human-confirmed
oracles and deterministic gates. No model calls, AI scoring or automatic approval
are introduced. AG-075 remains BLOCKED / PENDING EXTERNAL VALIDATION.
