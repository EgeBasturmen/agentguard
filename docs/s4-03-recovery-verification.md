# S4-03 recovery acceptance correction

The original CI run 48449375116 failed two unchanged S2 recovery cases on
Windows 3.10/3.12 with FINISH_DELIVERY_RETRY_EXHAUSTED. Those historical records
do not contain failure-time attempt/category/phase metrics. A later pass does
not establish the exact historical cause, nor prove a Python-version defect.

## Reproduced fixture dependency

Both functional cases inherited deliver_pending's host monotonic clock while
using a three-second total budget and half-second request deadline. Controlled
advancement of that default clock during a valid cache read reproduces both
failures deterministically before any RPC. Production correctly keeps evidence
pending and rejects an exhausted budget. The functional fixture incorrectly
assumed that successful recovery state transitions also implied sufficiently
fast host scheduling. This demonstrates a fixture dependency; it does not
identify the exact timing/error sequence in the historical CI incidents.

S2-04 previously separated client attempts from server receives and introduced
explicit phase synchronization for deadline tests. S2-05's pinned-case fixture
correction was an identity-selection issue, not evidence of the same timing
cause. S3-03 commit 5042535 already scheduled one multiple-lost-ACK functional
case explicitly, but the primary cancel/rollback paths retained wall-clock
assumptions. The correction centralizes that existing technique for those paths.

## Functional proof versus transport proof

FunctionalRecovery is test support only. It uses the existing DeadlineControl
with a logical delivery/request clock, deterministic bounded jitter/backoff and
real TCP/HTTP, server transactions, result validation and cache publication.
Policy arguments remain max_attempts=3, total_seconds=3, request_timeout=.5.
Only chosen functional fixtures install it; monkeypatch teardown restores the
real production clock, Timer and client. A real-time 15-second per-request test
watchdog prevents a broken fixture from hanging. It is not a production timeout
or wall-clock deadline guarantee. An explicit-expiry test still drives the real
request through abort and verifies RPC_TRANSPORT_UNVERIFIED.

The existing test_s2_delivery_transport.py continues exercising real DNS,
connect, TLS verification, headers/body I/O, certificate failures, deadline
expiry, permanent errors, maximum attempts and total-budget exhaustion. It is
not replaced with fake responses or the functional helper. Existing Docker
execution/delivery tests remain real and unchanged.

## Safe measurements and invariants

JUnit suite properties record only allowlisted case labels, durations, policy
numbers, client attempt/error codes, server receives, returned receipts, cache
read/ack timings, backoffs, and committed artifact/completion-event/usage counts.
No token, lease, report body, source, project/job ID, signing key or exception
message is recorded. Unexpected errors emit this same safe phase summary.

The observer queries a fresh read connection after finish returns or raises.
It does not mistake _job_event (inside the transaction) for commit. Rollback
must expose zero committed artifact and usage; the later accepted delivery must
produce one completion event/artifact/accounting record. A lost ACK may have a
committed receipt while the client remains pending; historical replay must not
create another execution, artifact or charge. Existing BLOCK, revoke, stale
lease, wrong-owner, pending-evidence and no-non-finish-retry assertions remain.

Four new regressions cover both descheduled-cache functional paths, explicitly
driven request expiry and scoped instrumentation/redaction. All previous 1663
test identities and the 52 independently labelled discovery fixtures must remain.
No production code, deadline, retry policy, schema, queue protocol or authority
contract is changed by this correction. Local and CI acceptance are recorded
separately; S4-03 is not closed until the full 13-job CI and artifacts pass.

AG-075 remains BLOCKED / PENDING EXTERNAL VALIDATION. No paid API call, real
customer state access, live recovery or S4-04 implementation is part of this work.
