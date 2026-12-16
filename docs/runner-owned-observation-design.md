# Future runner-owned observation projection — design only

S4-06 does not widen the existing explicit private-report disclosure boundary.
No runner credential capability, background upload or new storage is implemented.

A future design could derive an allowlisted projection inside the runner after
an already authorized behavioral execution. It must not invoke the agent again.
It requires a separate authorization/consent policy, version negotiation, strict
payload limits and a server-verified project/tenant/job/source/runner/session/
execution/report binding. Controller HMAC keys must never reach the runner.

The server must verify retained acceptance receipts and immutable report identity,
reject stale/cross-project/replayed projections, preserve numeric identity and
unknown coverage, and recheck authority at atomic publication. Client-generated
metadata is not independent remote attestation. A missing ledger is not zero
events, tool success is not verified external effect, and cleanup is not proof
that external effects were rolled back.

Privacy review must compare local projection with the current transient canonical
report validation: evidence grounding, redaction, revocation and retention cannot
be weakened to remove a file picker. Pending/error states must remain inspectable
without redispatch, implicit execution or credential expansion. Threat modelling,
compatibility and independent acceptance are prerequisites, not delivered work.
