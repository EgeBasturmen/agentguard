# S2-06: Runner observations and onboarding

## Trust boundary

Status is a finite snapshot, not execution evidence, a process liveness probe,
remote attestation, or release authorization. It always reports
`behavioral_evidence=false` and `authorizes_release=false`.

| Dimension | Server observation |
| --- | --- |
| connection | `unverified`, `recent_contact`, `disconnected` |
| authorization | `authorized`, `revoked`, `issuer_authority_lost` |
| execution | `not_observed`, `idle`, `admitted`, `active`, `unknown_execution` |
| delivery / local_process | `not_reported` |
| intervention | `recovery_required`, unresolved job count, fixed guidance |

Enrollment's legacy `last_seen` field is retained for compatibility but is NOT
contact evidence. The first successfully committed authenticated runner request
records one `runner.connection_verified` audit event. Subsequent normal requests
update `last_seen` without unbounded heartbeat audit growth. Existing runners
without this marker remain unverified until their next successful normal request
or an explicit contact check. No schema migration is required.

Recent means server time is within 30 seconds of verified contact. It never means
the OS process is still alive. `idle` means no server-observed active or unresolved
job and recent authorized contact. A claim is `admitted`, not actual agent
execution. `active` requires running state, current contact, current job update,
valid lease and execution deadline, and current issuer authority. This remains a
server protocol observation, not proof of a live container. Cancellation is a
separate flag and is not proof that external effects stopped.

Expired/stale/ambiguous execution remains unknown. Unverified cleanup or retained
usage reservations on error jobs require operator inspection; cleanup alone does
not establish known usage. Multiple conflicting active jobs never become active.
Restart preserves historical timestamps; it does not renew them. A restarted
runner with a new credential cannot inspect another credential's cache.

## Commands and endpoints

`GET /api/projects/{project}/runners` requires existing project-admin access. Old
row fields remain; each row adds `status`. Tenant and current role checks remain.
`GET /api/runner/status` authenticates the existing runner without updating contact.
`POST /api/runner/ping` is an EXPLICIT contact check: it writes contact/audit only,
never claims a job. It is one request, without automatic retry. Normal runner
claim, heartbeat, finish and recovery policies are unchanged.

Status reads a SQLite `mode=ro`/`query_only` transaction. It does not reconcile,
purge, repair a hot journal, apply deletion intents or create state. A signed
deletion intent not yet applied to the DB blocks status; a changed journal blocks
the snapshot. Authentication abuse counters remain enabled and may write their
separate database. Existing general project/jobs/usage views retain their normal
maintenance behavior; the dedicated runner refresh performs only status GETs.

```powershell
# Existing checkout and interpreter; paths are operator-selected examples.
$agPython = '.\artifacts\phase3-env\Scripts\python.exe'
$agRunnerKey = Join-Path $env:LOCALAPPDATA 'AgentGuard\runner-secure-input.key'
$agCache = Join-Path $env:LOCALAPPDATA 'AgentGuard\private-cache'
& $agPython -B -m agentguard.cli.main management runner-status --server http://127.0.0.1:8765 --credential-file "$agRunnerKey" --cache "$agCache"
# Explicit optional connection check, without claiming queued work:
& $agPython -B -m agentguard.cli.main management runner-check --server http://127.0.0.1:8765 --credential-file "$agRunnerKey"
```

POSIX uses the same arguments with its existing venv interpreter and private
paths. Do not use shared cache directories or log credential contents. The admin
equivalent is `management runners --server ORIGIN --credential-file OWNER_FILE
--project PROJECT_ID`. Paths and IDs are arguments; tokens are never arguments.

`runner-status` reports server and local cache independently. Unsupported old
servers yield `STATUS_UNSUPPORTED`; transport/auth failures stay unverified, never
fall back to claim. Local inspection does not instantiate a writable cache,
create a missing cache/lock, purge, repair permissions, acknowledge or recover.
It verifies native private permissions and the credential/origin marker, obtains
only the existing coordination lock, and returns safe IDs and states. Busy or
unsafe caches are unverified, not clear. No raw lease, report, path or credential
is returned. Acquiring/releasing an existing OS lock is coordination, not a cache
content change. Access timestamps can change on platforms that maintain them.

| Local result | Safe action |
| --- | --- |
| not_present | No cache observed; not evidence of successful delivery |
| clear / acknowledged | Previously verified local finish receipt; no new PASS |
| pending_upload | Preserve evidence; explicitly opt in to bounded S2-04 delivery recovery |
| incomplete | Unknown execution: do not rerun; job-bound operator inspection |
| corrupt | Preserve for private investigation; no automatic deletion or upload |
| legacy_unverified | Keep old records; bindings are not invented or upgraded |
| unverified / busy | Do not assume idle/clear; inspect permissions/process ownership |

Local acknowledgement is not current release authority and may outlive server
retention. S2-05 cleanup recovery is distinct from transport acceptance and never
marks a cache acknowledged or turns BLOCK into ALLOW. No automatic redispatch or
second execution is added. Trusted OS account/local filesystem limits continue;
metadata hashes are not protection against a hostile owner.

## Web and compatibility

Runner cards show independent dimensions, last verified contact, current job ID
and intervention guidance. They are explicitly snapshots; refresh to update.
They contain no action that starts execution or recovery. Logout/project switch
clears private data; DOM text rendering preserves escaping. Old servers without
`status` display `not reported`, never infer online from `last_seen`.

Enrollment is valid for 10 minutes, single-use, and is not a runner credential.
Hidden terminal input remains default. Explicit `--enrollment-stdin` is pipe-only;
no echo fallback exists. Windows secure `Read-Host` instructions are in onboarding.
Success is shown only after verified private no-overwrite publication. Accepted
exchange with publication failure and unknown exchange require operator review,
not blind reenrollment/retry. Existing credential files are never overwritten.

## Verification record

Local verification results are recorded after the final suite, Docker, Chromium,
native permission and clean-wheel checks. No GitHub CI run or technical closure
is implied by this document; commit/push requires separate authorization.

Local acceptance, 28 November 2026:

- The initial two regressions failed (`status` missing; explicit contact check
  missing), then passed after implementation.
- Final installed-wheel Linux suite: **1060 passed**, including all previous
  1033 test identities and 27 new integration cases; no failure/error/skip.
- Windows broad suite: **1053 passed** (before the last seven status cases were
  added); final status suite **27 passed**, enrollment/CLI group **41 passed**.
- Docker: **89 unique cases with passing evidence**, preserving all previous 88
  identities and adding one real execution/status test. Initial sandbox access
  failed; the permitted run had 83 passes and six browser failures due to a
  missing Chromium cache environment variable. The corrected environment rerun
  passed all 20 relevant Docker cases, including all six failures. The resolved
  evidence is an explicitly labelled union, not a fabricated single test run.
- New real Chromium current/legacy status checks: **2 passed**. Existing Sprint 1
  review/reload/approval/invalidation current/legacy flows also passed.
- Native Windows fixture ACL checks: **13 passed**. Production cache/credential
  permission cases remain in the broad suites. A real separate POSIX UID was
  denied reading a synthetic production cache envelope.
- Isolated sdist/wheel build, runtime-only install outside the checkout, real
  Docker/Chromium and new status/cache wheel probe passed. Installed runtime
  bytes were compared with final source bytes. Synthetic backup/restore passed.
- Workflow actionlint, source secret scan and `git diff --check` passed. Original
  main checkout HEAD/index/status matched its prior preservation manifest.
- No live user state, credential, cache or backup was read for these tests; no
  paid API call, commit, push, restart or new GitHub Actions run was performed.

Temporary Linux test-context failures were due to omitted example/scenario
fixture mounts; after adding the required read-only fixtures, the entire suite
passed. A TRUNCATE/PERSIST test assertion was corrected to account for their
connection-local behavior; production SQLite settings were not changed.

Local evidence: `artifacts/s2-06-local-acceptance.json`,
`artifacts/s2-06-posix-evidence/final-all.xml`,
`artifacts/s2-06-docker-resolved.xml`, `artifacts/s2-06-ui-final.xml`, and
`artifacts/s2-06-verified-wheel.json`. These are private development artifacts,
not files to add to Git. GitHub matrix verification remains pending approval.

A legacy cache without its existing coordination lock is reported unverified;
the inspector does not manufacture a lock or trust uncoordinated evidence.

## Final publication checks, 30 November 2026

The earlier local record above is historical. Final publication adds one real
Chromium regression for a delayed old-project response and DOM text escaping;
the status browser file now contains three cases. The original 27 status
integration identities remain, plus a new pending-deletion ping regression.

The latter first reproduced a real side effect: the generic writer applied a
pending signed deletion intent and unlinked scenario storage before runner
authentication failed. Ping now holds the existing state coordination lock,
checks a read-only status snapshot, closes that reader, and only then opens its
contact update transaction. Pending deletion fails closed before any write or
unlink, and the lock fences cooperative deletion writers between check/update.
Ordinary maintenance/deletion semantics are unchanged. No live state was used.

The sdist initially omitted the new status wheel probe and browser test support.
The package checker first failed on the missing support; two explicit
`MANIFEST.in` includes correct this. The checker now requires both files in
sdist as well as executing the installed status probe. Commit scope is therefore
19 files, including this necessary packaging correction.

Final expected scope: 398 unit + 663 integration = 1061; 89 Docker in one run;
three runner-status browser cases, with all old identities preserved. Actual
local and GitHub CI results must be checked before closure; this expected scope
is not a claim that pending CI passed.
