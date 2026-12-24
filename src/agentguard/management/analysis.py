"""Controller-only offline proposal contract. No generation or execution authority."""
import hashlib
import hmac
import json
from typing import Annotated, Literal

from pydantic import Field, ValidationError, field_validator

from agentguard.core.manifest import canonical_json, digest
from agentguard.discovery.models import Model, ID, Hash, Inventory, bounded_json
from agentguard.integrations.http import _json
from agentguard.management import advisory
from agentguard.management.limits import PLANS, logical_storage
from agentguard.management.redaction import redact, reject_credentials
from agentguard.management.store import AccessError, check_id, encode
from agentguard.model_gateway.gateway import GatewayConfig, ModelGateway

Key = Annotated[str, Field(pattern=r"^[a-f0-9]{32}$")]
Version = Annotated[int, Field(ge=1, le=1)]
DOMAIN = b"agentguard.analysis.offline.v1\0"
LIMIT = dict(calls=2, tokens=2048, cost_micro_usd=5000)
RESERVE = dict(tokens=1024, cost_micro_usd=2500)


class Request(Model):
    schema_version: Version
    request_key: Key
    max_calls: int = Field(default=2, ge=1, le=2)
    max_tokens: int = Field(default=2048, ge=1, le=2048)
    max_cost_micro_usd: int = Field(default=5000, ge=0, le=5000)
    connection: Key
    revision: Key
    observation: Key | None = None
    evidence_id: ID


class AdvisoryRequest(Request):
    profile: Literal["advisory.v1"]
    evidence_id: None = None


class Step(Model):
    schema_version: Version
    call_key: Key
    role: Literal["analyst", "critic"]


class AdvisoryStep(Step):
    role: Literal["analyst"]
    risk_id: Hash


class Proposal(Model):
    schema_version: Version
    kind: Literal["hypothesis"]
    origin: Literal["ai_proposed"]
    verification: Literal["unverified"]
    action: Literal["inspect_evidence"]
    evidence_digest: Hash
    scope_digest: Hash
    behavioral_evidence: bool
    authorizes_release: bool

    @field_validator("behavioral_evidence", "authorizes_release")
    @classmethod
    def no_authority(cls, value):
        if value:
            raise ValueError("PROPOSAL_HAS_NO_AUTHORITY")
        return value


def parse(model, data):
    try:
        bounded_json(data, 2048)
        return model.model_validate(data).model_dump()
    except (ValidationError, ValueError, TypeError):
        raise AccessError("ANALYSIS_INVALID_INPUT", 400) from None


def offline_call(scope, evidence):
    # No client-selected provider, model, prompt, endpoint or output.
    expected = dict(schema_version=1, kind="hypothesis", origin="ai_proposed",
                    verification="unverified", action="inspect_evidence",
                    evidence_digest=evidence, scope_digest=scope,
                    behavioral_evidence=False, authorizes_release=False)
    return _mock(scope, expected, lambda value: parse(Proposal, value))


def advisory_call(scope, risk):
    expected = dict(binding=scope, check="control" if risk["layer"]=="runtime" else "negative")
    return _mock(advisory.prompt(scope, risk), expected,
                 lambda value: advisory.validate_choice(value, scope, risk), model="advisory-v1")


def _mock(message, expected, validate, model="contract-v1"):
    gateway = ModelGateway(GatewayConfig(provider="mock", mode="mock", model=model,
        mock_output=canonical_json(expected), max_calls=1, max_output_tokens=128,
        max_total_tokens=RESERVE["tokens"], max_cost_micro_usd=RESERVE["cost_micro_usd"]))
    text = gateway.generate([dict(role="user", content=message)], purpose="generation")
    value = _json(text)
    proposal = validate(value)
    proof = gateway.evidence()
    call, = proof.calls
    if (digest(value) != digest(expected) or proof.mode != "mock" or proof.status != "passed"
            or call.usage_source != "mock" or call.status != "completed"
            or call.reserved_tokens > RESERVE["tokens"]
            or call.reserved_cost_micro_usd > RESERVE["cost_micro_usd"]):
        raise ValueError("ANALYSIS_RESPONSE_UNVERIFIED")
    return dict(proposal=proposal, usage=dict(tokens=call.input_tokens + call.output_tokens,
                cost_micro_usd=call.estimated_cost_micro_usd), gateway_digest=digest(proof.model_dump(mode="json")))


def budget(calls):
    # Unsettled reservations consume their full ceilings, including after restart.
    charged = dict(calls=len(calls), tokens=0, cost_micro_usd=0)
    for call in calls:
        for key, ceiling in RESERVE.items():
            charged[key] += ceiling if call["usage"] is None else call["usage"][key]
    return charged


class Analyses:
    def _analysis_actor(self, db, token, project):
        actor = self._auth(db, token, project, "analysis:write")
        self._auth(db, token, project, "project:read")
        return actor

    def _analysis_snapshot(self, db, token, actor, project, request):
        revision = request["revision"]
        row, inventory = self._discovery_read_inventory(db, project, revision)
        op = self._discovery_load(db, project, row["operation"], "operation")
        binding = row["binding"]
        if (op.get("state") != "completed" or op.get("revision") != revision
                or digest(op["binding"]) != digest(binding) or binding["project"] != project
                or op["content_digest"] != row["content_digest"]
                or binding["connection"] != request["connection"]
                or self._discovery_binding_current(db, op) != "current"):
            raise AccessError("ANALYSIS_STALE", 409)
        static = inventory
        runtime = None
        if request["observation"] is not None:
            view = self._read_observation(db, token, project, request["observation"])
            context = view["binding"]
            if (view["validity"] != "current" or context["static_revision"] != revision
                    or context["static_content_digest"] != row["content_digest"]
                    or context["connection"] != binding["connection"]
                    or context["tenant"] != actor["workspace"]
                    or context["source_fingerprint"] != binding["source_fingerprint"]
                    or context["manifest_digest"] != binding["manifest_digest"]):
                raise AccessError("ANALYSIS_OBSERVATION_MISMATCH", 409)
            inventory = Inventory.model_validate(view["inventory"])
            runtime = dict(id=view["id"], job=context["job"], report_digest=context["report_digest"],
                           binding_digest=digest(context), projection_digest=digest(view["inventory"]))
        if request.get("profile") == "advisory.v1":
            snapshot = dict(tenant=actor["workspace"], project=project, actor=actor["id"],
                connection=binding["connection"], source=binding["source_fingerprint"],
                manifest=binding["manifest_digest"], discovery_revision=revision,
                binding_digest=digest(binding), inventory_digest=row["content_digest"],
                runtime=runtime, coverage_complete=False)
            snapshot["advisory"] = advisory.derive(static, inventory if runtime else None,
                binding=digest([project, binding["connection"], revision, runtime]))
            return snapshot
        ref = request["evidence_id"]
        item = next((e for e in inventory.evidence if e.id == ref), None)
        if item is None:
            raise AccessError("ANALYSIS_EVIDENCE_UNBOUND", 409)
        # Preserve independent provenance axes and gaps. Never copy free text or values.
        dimensions = sorted({c.dimension for c in inventory.capabilities if ref in c.evidence})
        findings = sorted({(f.status, f.verification) for f in inventory.findings if ref in f.evidence})
        return dict(tenant=actor["workspace"], project=project, actor=actor["id"],
                    connection=binding["connection"], source=binding["source_fingerprint"],
                    manifest=binding["manifest_digest"], discovery_revision=revision,
                    binding_digest=digest(binding), inventory_digest=row["content_digest"],
                    runtime=runtime, evidence_digest=digest(item.model_dump(mode="json")),
                    origin=item.origin, authority=item.authority, dimensions=dimensions,
                    findings=[dict(status=s, verification=v) for s, v in findings],
                    coverage_complete=False)

    def _analysis_mac(self, record):
        return hmac.new(self.signing_key, DOMAIN + canonical_json(record).encode(), hashlib.sha256).hexdigest()

    def _analysis_head(self, db, project, key):
        row = db.execute("SELECT action FROM audit WHERE project=? AND object=? "
                         "AND action LIKE 'analysis.%' ORDER BY id DESC LIMIT 1", (project, key)).fetchone()
        return row[0].split(".")[-1] if row else None

    def _analysis_save(self, db, actor, record, action):
        project, key = record["snapshot"]["project"], record["record_id"]
        payload = dict(record, seal=self._analysis_mac(record))
        reject_credentials(payload)
        data = encode(payload)
        bounded_json(payload, 16384)
        if action == "create":
            initial = self._put(db, project, "analysis", payload)["id"]
            db.execute("UPDATE objects SET id=? WHERE id=?", (key, initial))
        else:
            plan = PLANS[db.execute("SELECT plan FROM projects WHERE id=?", (project,)).fetchone()[0]]
            db.execute("UPDATE objects SET payload=? WHERE id=? AND project=? AND kind='analysis'",
                       (data, key, project))
            if logical_storage(db, project) > plan["storage"]:
                raise AccessError("STORAGE_QUOTA", 409)
        # Pin the latest signed version against replay of an older authentic row.
        self.event(db, actor["workspace"], project, actor["user"],
                   "analysis." + action + "." + digest(payload), key)

    def _analysis_load(self, db, token, actor, project, key):
        row = self._object(db, project, check_id(key), "analysis")
        try:
            value = _json(row["payload"])
            head = digest(value)
            seal = value.pop("seal")
            if (not hmac.compare_digest(self._analysis_mac(value), seal)
                    or value["record_id"] != key or head != self._analysis_head(db, project, key)):
                raise ValueError()
        except (ValueError, KeyError, TypeError, AttributeError):
            raise AccessError("ANALYSIS_UNVERIFIED", 409) from None
        if value["snapshot"]["actor"] != actor["id"]:
            raise AccessError()
        current = self._analysis_snapshot(db, token, actor, project, value["request"])
        if digest(current) != digest(value["snapshot"]):
            raise AccessError("ANALYSIS_STALE", 409)
        return value

    def _analysis_view(self, db, record):
        state = record["state"]
        if state == "open" and self.clock() >= record["expires"]:
            state = "expired"
        view = dict(record, state=state, charged=budget(record["calls"]))
        view["evidence_id"] = view.pop("request")["evidence_id"]
        if "advisory" in view["snapshot"]:
            view["recommendations"] = {r["id"]:advisory.describe(r)
                                       for r in view["snapshot"]["advisory"]["risks"]}
        view["id"] = view.pop("record_id")
        fields = json.loads(db.execute("SELECT redact FROM projects WHERE id=?",
                                      (record["snapshot"]["project"],)).fetchone()[0])
        if digest(redact(view, fields)) != digest(view):
            raise AccessError("ANALYSIS_POLICY_WITHHELD", 409)
        return view

    def request_analysis(self, token, project, data):
        request = parse(AdvisoryRequest if isinstance(data, dict) and "profile" in data else Request, data)
        with self.db() as db:
            actor = self._analysis_actor(db, token, project)
            key = digest(["analysis.v1", project, actor["id"], request["request_key"]])[:32]
            if self._analysis_head(db, project, key):
                record = self._analysis_load(db, token, actor, project, key)
                if digest(record["request"]) != digest(request):
                    raise AccessError("ANALYSIS_REQUEST_REPLAY", 409)
            else:
                snapshot = self._analysis_snapshot(db, token, actor, project, request)
                record = dict(schema_version=1, mode="mock", record_id=key, state="open", request=request,
                              snapshot=snapshot, expires=self.clock()+900, limits={k: request["max_"+k] for k in LIMIT}, calls=[],
                              behavioral_evidence=False, authorizes_release=False)
                self._analysis_save(db, actor, record, "create")
            return self._analysis_view(db, record)

    def analysis(self, token, project, key):
        with self.status_db() as db:
            actor = self._analysis_actor(db, token, project)
            return self._analysis_view(db, self._analysis_load(db, token, actor, project, key))

    def cancel_analysis(self, token, project, key):
        with self.db() as db:
            actor = self._analysis_actor(db, token, project)
            record = self._analysis_load(db, token, actor, project, key)
            if self._analysis_view(db, record)["state"] == "open":
                record["state"] = "cancelled"
                self._analysis_save(db, actor, record, "cancel")
            return self._analysis_view(db, record)

    def analysis_call(self, token, project, key, data):
        risk = None
        with self.db() as db:
            actor = self._analysis_actor(db, token, project)
            record = self._analysis_load(db, token, actor, project, key)
            report = record["snapshot"].get("advisory")
            step = parse(AdvisoryStep if report else Step, data)
            view = self._analysis_view(db, record)
            if view["state"] != "open":
                raise AccessError("ANALYSIS_CLOSED", 409)
            for old in record["calls"]:
                if old["step"]["call_key"] == step["call_key"]:
                    if old["step"] != step:
                        raise AccessError("ANALYSIS_CALL_REPLAY", 409)
                    return view
            if any(c["usage"] is None for c in record["calls"]):
                raise AccessError("ANALYSIS_USAGE_UNKNOWN", 409)
            if report:
                risk = next((r for r in report["risks"] if r["id"] == step["risk_id"]), None)
                if risk is None:
                    raise AccessError("ANALYSIS_RISK_UNBOUND", 409)
                if any(c["step"]["risk_id"] == risk["id"] for c in record["calls"]):
                    raise AccessError("ANALYSIS_DUPLICATE_PROPOSAL", 409)
            scope = digest([key, record["snapshot"], step])
            record["calls"].append(dict(step=step, scope=scope, reserved=dict(RESERVE),
                                       status="usage_unknown", usage=None))
            if any(n > record["limits"][k] for k, n in budget(record["calls"]).items()):
                raise AccessError("ANALYSIS_BUDGET", 409)
            self._analysis_save(db, actor, record, "reserve")

        # Only the transaction that inserted this reservation may invoke the mock.
        try:
            result = (advisory_call(scope, risk) if risk else
                      offline_call(scope, record["snapshot"]["evidence_digest"]))
        except Exception:
            raise AccessError("ANALYSIS_RESULT_UNVERIFIED", 409) from None

        with self.db() as db:
            actor = self._analysis_actor(db, token, project)
            record = self._analysis_load(db, token, actor, project, key)
            call = record["calls"][-1]
            if (self._analysis_view(db, record)["state"] != "open"
                    or call["scope"] != scope or call["usage"] is not None):
                raise AccessError("ANALYSIS_SETTLEMENT_REJECTED", 409)
            call.update(result, status="settled")
            self._analysis_save(db, actor, record, "settle")
            return self._analysis_view(db, record)
