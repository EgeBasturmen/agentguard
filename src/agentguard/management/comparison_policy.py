"""Controller-only bindings for derived evidence requirements. No runner input."""
import hashlib
import hmac
import json

from agentguard.core.manifest import digest
from agentguard.core.scenario import Scenario
from agentguard.management.store import AccessError
from agentguard.regression.sufficiency import PROFILE, derive


def policy_for(spec):
    controlled = spec["connection"]["runtime"]["agent"]["transport"] != "http"
    return {row["case"]["id"]: digest(derive(Scenario.model_validate(row["case"]["scenario"]),
                                            controlled, True).model_dump(mode="json"))
            for row in spec["cases"]}


def seal(service, db, project, suite_id, spec):
    workspace = db.execute("SELECT workspace FROM projects WHERE id=?", (project,)).fetchone()[0]
    scope = digest(dict(version=PROFILE, workspace=workspace, project=project, suite=suite_id,
                        snapshot=spec["snapshot"], connection=spec["connection_id"],
                        source=spec["connection"]["artifact_digest"], contract=digest(spec["connection"]),
                        policies=policy_for(spec)))
    signature = hmac.new(service.signing_key, b"comparison-policy:v1\0" + scope.encode(),
                         hashlib.sha256).hexdigest()
    return dict(version=PROFILE, digest=scope, signature=signature)


def verify(service, db, project, spec):
    suite_id = spec["suite_id"]
    stored = json.loads(service._object(db, project, suite_id, "suite")["payload"])
    pin = stored.get("comparison_policy")
    if pin is None:
        raise AccessError("COMPARISON_POLICY_UNAVAILABLE_REFREEZE", 409)
    try:
        current = service._suite_spec(db, project, suite_id)
    except ValueError:
        raise AccessError("COMPARISON_REVISION_STALE", 409) from None
    if any(digest(current[k]) != digest(spec.get(k))
           for k in ("snapshot", "connection", "connection_id", "cases")):
        raise AccessError("COMPARISON_SCOPE_CHANGED", 409)
    connection = current["connection"]
    if connection.get("source_registration") and not service._source_connection_current(db, project, connection):
        raise AccessError("COMPARISON_SOURCE_STALE", 409)
    expected = seal(service, db, project, suite_id, current)
    if not hmac.compare_digest(digest(pin), digest(expected)):
        raise AccessError("COMPARISON_POLICY_INVALID", 409)
    return expected["digest"], policy_for(current)
