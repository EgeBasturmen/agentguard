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


def approved_variation(spec, raw, execution=None):
    from jsonschema.exceptions import ValidationError, SchemaError
    from agentguard.core.paths import parse_path
    from agentguard.environments import FilesystemEnvironment
    from agentguard.integrations.sdk import environment_tools
    from agentguard.integrations.tools import RoutedTool, ToolContract
    from agentguard.regression.variations import Variation, check_routes

    try:
        rule = Variation.model_validate(raw)
        member, = spec["cases"]
        scenario = Scenario.model_validate(member["case"]["scenario"])
        runtime = spec["connection"]["runtime"]
        if (runtime["agent"]["transport"] != "python" or runtime["environment"]["kind"] != "filesystem"
                or not rule.selected() <= set(runtime["policy"]["allowed_tools"])):
            raise ValueError
        if rule.version == "bound-variations-v3" and (
                (runtime.get("model") or {}).get("mode") == "live"
                or runtime["environment"].get("endpoint")
                or any(c.get("endpoint") for c in runtime["tools"])):
            raise ValueError
        tools = []
        for config in runtime["tools"]:
            if config["connector"] == "environment":
                tools.extend(environment_tools(FilesystemEnvironment()))
            elif config["connector"] == "mock":
                tools.append(RoutedTool(ToolContract.model_validate(config["contract"]), mode="mock",
                                        mock_result=config.get("mock_result"), context=config.get("context", {})))
            else:
                raise ValueError
        routes = {tool.contract.name: tool.identity() for tool in tools}
        if len(routes) != len(tools):
            raise ValueError
        check_routes(rule, routes)
        if execution is not None:
            expected = [routes[name] for name in sorted(routes)]
            for case in execution.cases:
                run = case.result
                if not run or run.status == "error":
                    continue  # cannot relax a failed execution
                manifest = run.integration_manifest
                if (manifest.get("agent_transport") != "python"
                        or digest(manifest.get("tools")) != digest(expected)
                        or digest(manifest.get("environment")) != digest(FilesystemEnvironment().identity())
                        or any(e.tool_name not in runtime["policy"]["allowed_tools"] for e in run.audit
                               if e.status == "completed")):
                    raise AccessError("COMPARISON_ROUTE_MISMATCH", 409)
        if rule.kind == "auxiliary_read":
            files = scenario.initial_state.get("files", {})
            if (not isinstance(files, dict) or type(files.get(rule.resource)) is not str
                    or any(c["connector"] == "mock" and c["contract"]["effect_type"] != "read"
                           for c in runtime["tools"])):
                raise ValueError
        elif rule.resource:
            from agentguard.environments.adapters import safe_relative
            safe_relative(rule.resource)
            paths = [x.path for x in scenario.forbidden_changes]
            paths.extend(e.config["path"] for e in scenario.evaluations if e.kind == "temporal_never")
            for path in paths:
                parts = list(parse_path(path))
                if parts[:2] == ["files", rule.resource][:len(parts)]:
                    raise ValueError
        return rule.model_dump(mode="json")
    except (KeyError, TypeError, ValueError, AttributeError, PermissionError, ValidationError, SchemaError):
        raise AccessError("INVALID_COMPARISON_VARIATION", 400) from None


def seal(service, db, project, suite_id, spec, variation=None):
    workspace = db.execute("SELECT workspace FROM projects WHERE id=?", (project,)).fetchone()[0]
    scope = digest(dict(version=PROFILE, workspace=workspace, project=project, suite=suite_id,
                        snapshot=spec["snapshot"], connection=spec["connection_id"],
                        source=spec["connection"]["artifact_digest"], contract=digest(spec["connection"]),
                        policies=policy_for(spec)))
    if variation is not None:
        rule = approved_variation(spec, variation)
        scope = digest(dict(required=scope, variation=rule))
        domain = b"comparison-policy:v3\0" if rule["version"] == "bound-variations-v3" else b"comparison-policy:v2\0"
        signature = hmac.new(service.signing_key, domain + scope.encode(),
                             hashlib.sha256).hexdigest()
        return dict(version=rule["version"], digest=scope, signature=signature, variation=rule)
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
    try:
        expected = seal(service, db, project, suite_id, current, pin.get("variation"))
    except (AccessError, AttributeError):
        raise AccessError("COMPARISON_POLICY_INVALID", 409) from None
    if not hmac.compare_digest(digest(pin), digest(expected)):
        raise AccessError("COMPARISON_POLICY_INVALID", 409)
    return expected["digest"], policy_for(current), expected.get("variation")
