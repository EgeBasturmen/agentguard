# S5-02 · Grounded advisory review v1

In Agents → Discovery Overview, select a current registered Python inventory.
Optionally select a retained observation in Runtime and return to Overview.
Check the scope line before requesting the deterministic review. An unmatched
selection is explicitly excluded. The review uses the selected revision, not
a fresh physical check of the workspace. A changed registered binding blocks it.
Inspect evidence and test questions per card. Simulate a test approach on up to
two different cards. This is a local mock response, never a real provider.
Changing context discards the view. A new review creates a separate request.
After a response loss, authorized API clients can reuse the original key and
body to inspect state. The browser does not automatically repeat writes.

## Controller contract

POST projects/{project}/analyses with schema_version 1, profile advisory.v1,
a fresh 32-hex request_key, connection and revision IDs and optionally observation.
The original single evidence request is unchanged. The same analysis:write,
project:read, credential, current source, HMAC, audit head, quota and observation
custody checks apply on every read, reservation and settlement. A runtime reference
requires the exact static revision, source, connection and manifest. No raw report
is requested here. Never infer a capability from an arbitrary tool name.

snapshot.advisory.version 1 binds rule output to the sealed scope. A risk ID
identifies one category per signal, subject, layer, dimension, evidence set
and bound source context. Join subject and evidence IDs only within that layer.
The recommendations map contains fixed, unverified test hypotheses. Ten rows
and 6500 canonical bytes maximum, four references per row. See omitted and gaps.
Ordering is deterministic and is not a ranking. Unknown, unsupported and
conflicting records are not clean results. A journal entry is not a net change.
An attempted or denied operation cannot prove an external effect.

POST analyses/{id}/calls using schema_version 1, role analyst, call_key and
risk_id. The binding digest commits to the request, snapshot and step. Only
the selected finite signal, dimension, category, reference digest and binding
enter the versioned mock prompt. The strict response echoes binding and chooses
one permitted test approach. No generated prose, severity, executable statement
or new entity is accepted. The mock chooses control on runtime cards and
negative on static cards. It adds no independent reasoning or new risks.
Duplicate or unknown keys, response loss and authority changes cannot publish
unverified output. Unknown usage retains the reservation. No retry or fallback.
S5-01 ceilings are unchanged. In the hand-labelled sample, prompt content
was 336–358 bytes and compact responses 96–97 bytes, with 817–839 gateway
reservation units per call. Mock zero usage does not price real providers.
The 128 output limit has not been validated for free text or provider tokenizers.

## Examples and limits

* Retrieval query → test unauthorized document access and conflicting instructions.
* File removal site → check sibling preservation and duplicate delivery.
* Agent handoff → test preservation of delegated tool restrictions.

No automatic scenario creation, oracle, approval, execution or release. Later
consumers must reload the current authorized analysis, bind risk ID, version,
references and gaps, obtain independent expected behavior and require review.
Existing instruction_override and schema_boundary packs are optional future
generation inputs. The advisory cannot assign an authoritative expectation.
Any future external model requires separate deployment selection, explicit
processing consent, redaction, data retention policy and measured pricing.

The independent s5_advisory.json labels measure category membership in synthetic
inventory fragments. Stale access is evaluated at the controller. A nonempty
test template is a structural check only. No human usefulness, model accuracy
or time saving has been measured. AG-075 remains pending external validation.
