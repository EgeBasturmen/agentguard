# S4-01: canonical discovery core

This package adds data contracts and separate discovery operations. It does **not**
add a production source/framework analyzer, AI proposal generator, tool probing,
dependency installation, customer-code import or behavioral execution. The existing
source digest and runtime fingerprints are unchanged. AG-075 remains BLOCKED /
PENDING EXTERNAL VALIDATION.

## Model and evidence

`agentguard.discovery.models.Inventory` is strict version 1, rejects extra fields,
duplicate identities, invalid definition/instance links, graph endpoints, dangling
subjects/evidence, non-finite numbers, unsupported JSON and oversized content.
Agent definitions and runtime instances are separate. A capability's dimension is
potential, declared permission, enforced permission or observed behavior. Tool,
model, resource, side-effect, memory and retrieval capabilities use the same bounded
typed entity with JSON properties; properties are not independently verified facts.

Evidence origin (`declared`, `static`, `contract`, `runtime_observed`, `ai_proposed`),
verification (`unverified`, `structurally_validated`, `human_confirmed`, `conflicting`)
and authority (`customer_reported`, `instrumented`, `controller_observed`) are
independent axes. The schema can represent future profiles, but the v1 runner
endpoint rejects human/AI/runtime/controller authority escalation and observed or
enforced capabilities. No human-confirmation workflow is implemented.

Every supported entity/finding needs evidence. Unknown/unsupported/unobserved
findings may have no evidence and must not be presented as established facts.
Coverage boundaries explicitly describe partial/unknown/unsupported/unobserved
areas; there is no complete-coverage or safety score.

Example **synthetic core-only** inventory (not a real discovery result):

```json
{
  "schema_version": 1,
  "source_fingerprint": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "manifest_digest": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "adapters": [{"id": "agentguard.inventory", "version": "1.0.0"}],
  "coverage": [{"id": "core-only", "area": "framework", "status": "unsupported", "reason": "No analyzer in core"}]
}
```

Semantic identity uses existing canonical JSON/digest. Entity/adapter/reference sets
are sorted; ordered JSON property arrays retain order. Integer, float, boolean,
string and null values are not coerced. Timestamps, operation IDs, project, runner,
session and lease are outside inventory identity. Source, manifest, adapter set,
config and evidence/scope identity are semantic content. A change to any of these
changes the digest. Evidence is associated with project/revision through the signed
revision envelope, avoiding a recursive self-referential content digest.

## Binding and lifecycle

Operation binding includes project, connection ID/fingerprint, source digest,
manifest digest, source inspection ID, runner, workspace, process session, request
identity, scope digest and adapter/version set. A current **registered Python
source inspection** is required in v1. Legacy manual Python, HTTP and container
connections remain usable through their existing paths, but cannot fabricate a
source manifest to enable this operation profile.

Lifecycle is `queued -> inspecting -> completed`, or failed/cancelled/expired.
Validity is separate: current/stale/invalidated/unknown. Expiry is projected from
the saved deadline without writes on GET; an expired inspecting operation is never
requeued. A failed or uncertain operation is not automatically redispatched.

`current` means current authenticated metadata bindings, **not** proof that the
runner's physical files still match. This server cannot remotely inspect files.
Future S4-02 must recompute the selected source snapshot before returning results;
the current execution/preflight source pin checks remain unchanged. Source binding
changes make old results historical/stale; they do not rewrite approved suites.

Request creation, claim/lease/audit and finish/revision/audit are separate atomic
SQLite transactions using the existing Store. Parsing/model checks occur outside
the finish write transaction. No AST/file analysis occurs while holding the DB lock.
Same actor/project/request key and identical payload returns the existing operation.
Different payload conflicts. A new intentional request needs a new key.

Finish revalidates current runner/requestor/issuer authority, source binding,
session, adapter set, lease and cancellation/deadline. Matching completed finish
returns the same historical receipt after checking immutable parts. It cannot
create a second revision or audit entry. This is not distributed exactly-once.
Cancelled, expired, different-digest or different-binding finish is rejected.

## Storage, security and limits

No schema migration. Operations, capabilities, result parts and revisions use
existing `objects` with distinct kinds. Each object remains <=128 KiB. A canonical
result <=256 KiB is split into <=17 bounded JSON-string parts with operation,
index and binding digest. All parts, revision, operation receipt and audit commit
together. Signed reconstruction checks the inventory digest before returning it.
There is no revision/part update API. Partial or corrupt data fails closed.

HMAC domains are separate for discovery operation, revision, part and capability;
they are distinct from source-inspection, cleanup recovery and finish receipts.
The server key is never sent to runner/browser. Signatures protect server records;
they do not prove customer runner honesty or independent remote attestation.
Every signature also binds the actual object row ID: copying an otherwise valid
signed payload to a different object identity fails verification. Fixed-size ID/seal
placeholders reserve the final size through the existing quota check before the
generated row ID is signed, within the same uncommitted transaction.

Limits: 100 operations/project, 4 new requests/minute/project, one queued/inspecting
operation per runner, 120-second queue deadline and 15-second claimed deadline.
Inventory: <=1,000 combined agent/edge/capability/finding entities, <=1,000 evidence
references, <=100 coverage entries, <=16 adapters; result <=256 KiB. JSON depth
<=100 and traversal nodes <=100,000. Config <=8 KiB. List endpoints <=100 rows,
offset <=100. All writes count toward existing object/storage quota. No silent
truncation or hidden fallback. Capacity exhaustion requires operator review.

No automatic discovery retention deletion is added. Terminal/historical records
remain quota-accounted; after 100 operations creation fails closed. They are removed
only through existing authorized project/workspace data deletion. A separate safe
record-retention policy can be designed later; this package does not erase pending
or corrupt records automatically. Existing backup/restore includes these objects.

Source inspection limits remain 128 files, 1 MiB/file, 8 MiB total, five seconds.
Claims declare five-second read and five-second future parser budgets. No parser is
implemented or claimed. S4-02 must enforce parser CPU/memory/wall limits, not merely
AST node counts. Its budget must fit within the claim deadline.

Credentials are rejected with existing credential scanning and responses use safe
metadata/redaction. Free text, symbols and names can still contain unknown sensitive
data. The current authenticated opaque lease is also explicitly rejected if echoed
anywhere in canonical inventory metadata, even under an innocuous field name.
Unknown or encoded secrets still need careful producer-side minimization;
this is not complete DLP. No raw source, absolute path, environment secrets,
lease or server key is included in project GET responses. A lease is returned only
to the authenticated runner claim and stored server-side as a hash.

## API

- `POST /api/projects/{project}/discoveries`: connection, runner_id, request_key,
  optional config; requires current `agent:write`.
- `GET /api/projects/{project}/discoveries?offset=0&limit=50`: bounded status page.
- `GET /api/projects/{project}/discoveries/{operation}`: lifecycle/validity.
- `POST /api/projects/{project}/discoveries/{operation}/cancel`: empty body,
  requires `agent:write`.
- `GET /api/projects/{project}/discovery-revisions/{revision}`: validated immutable
  inventory and public binding metadata; project/tenant read authorization.
- `POST /api/runner/discovery-capabilities`: workspace_id, session, adapter set;
  requires matching source capability negotiation. Returns producer_available=false.
- `POST /api/runner/discovery/claim`: workspace_id/session.
- `POST /api/runner/discovery/finish`: operation, lease, result or safe error code.

`agentguard.inventory@1.0.0` is a schema transport profile, not a framework analyzer.
No real producer is installed in PrivateRunner and no automatic negotiation/polling
is added. Synthetic producers live only in tests and the explicitly synthetic wheel
probe. Old runners never claim these operations. Old servers return unsupported;
the UI offers the existing source-inspection/manual path without retrying writes.

GET uses existing read-only status snapshots and never claims, reconciles, purges,
executes, approves or recovers. Authentication abuse counters are separate writes;
normal independent server maintenance remains unchanged. All discovery presentations
state behavioral_evidence=false and authorizes_release=false. A metadata completion
is not cleanup proof or a behavioral/release decision.

## Minimal UI and benchmark

Agents contains a collapsed operation-status section. Refresh is an explicit GET;
there is no start-discovery button or fake graph/tool/risk count. Unsupported server,
unavailable/unknown, pending/completed/failed/cancelled/expired and stale validity are
distinct. Logout/project changes clear results and fence late responses. Full
discovery UX remains S4-06.

The benchmark scorer is pure and stratified by framework/method/entity. Empty
denominators are unknown. Six independent core ground-truth examples begin a
versioned fixture corpus; they are **not framework detection measurements**.
Plan at least 60 cases across S4-02–S4-05: 12 generic Python, 12 supported framework
patterns, 10 contracts/tools, 10 topology, 8 dynamic paths and 8 adversarial/unknown
cases. Freeze ground truth before algorithm evaluation; keep held-out variants and
never derive expectations from analyzer output. Score exact identities separately
from structural matches, and retain unsupported/unknown errors in the denominator.

Targets (not measured achievements): precision >=95%, recall >=90%, valid evidence
references 100%. Report per framework/version/method/entity, plus potential versus
observed effect, unknown classification, semantic determinism, p50/p95 latency,
peak memory, bytes/nodes, manual-field count and human corrections. Static and
dynamic recall use separate scopes. Any future AI stage must be compared with the
deterministic baseline for both quality and cost; no model is called here.

## Windows metadata compatibility follow-up

Windows CPython can give pathname `stat().st_ctime_ns` and descriptor
`fstat().st_ctime_ns` different meanings. Native synthetic measurements with
3.11.9, 3.12.10, 3.13.17 and the failing CI patch version 3.14.10 found only
`st_ctime_ns` differed: pathname ctime matched native CreationTime, while handle
ctime matched native ChangeTime on affected versions. Completed writes or metadata
changes before inspection can therefore trigger a false SOURCE_CHANGED despite
stable file content. This is documented in
[CPython issue 157671](https://github.com/python/cpython/issues/157671) and the
[Windows timestamp documentation](https://docs.python.org/3.14/library/os.html).
Microsoft distinguishes creation, data-write and metadata-change times in
[FILE_BASIC_INFO](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_basic_info).

The original Windows 2022 CI failure recorded no differing-field values. Its
specific historical cause remains unproven; the API-semantic mismatch is now
independently reproduced with the same Python patch version. No extra diagnostic
CI run is necessary for this reproduction, and none has been triggered.

Windows snapshot verification now reopens each pathname with the existing
reparse-point-aware, write/delete-denying open function and compares fstat against
fstat. The original handle remains open throughout. All six identity fields
(device, inode, size, mtime_ns, ctime_ns, link count) are retained, as are regular
file/reparse checks, repeated byte reads, workspace/directory checks and the
five-second budget. Each temporary verification handle closes even on failure.
POSIX verification, source_digest, runtime fingerprints, discovery schema and
publication/authorization contracts are unchanged. No retry or field suppression
is introduced. This remains finite consistency evidence, not remote attestation.

The native regressions set a synthetic file's creation time before inspection,
then verify unchanged snapshots and recovery-domain HMAC rejection. Event-bound
real filesystem mutations exercise content writes, pathname replacement, hardlink
creation and workspace replacement. A kernel-denied mutation must leave the
original snapshot intact; a completed mutation must prevent acceptance. Existing
symlink/junction/reparse, alias, permission and source-pin regressions remain.
