"""Bounded typed draft authoring. Proposals never supply approval or execution evidence."""
import json,math,re,time
from decimal import Decimal
from agentguard.core.manifest import canonical_json
from agentguard.core.paths import join_path,parse_path
from agentguard.generation.models import RuleInput
from agentguard.generation.generator import parse_rule
from agentguard.integrations.http import _json
from agentguard.management.redaction import reject_credentials
from agentguard.management.store import AccessError
from agentguard.management.locking import state_lock

LIMIT=512

def encode_tree(value):
    count=0
    def visit(v,depth):
        nonlocal count
        count+=1
        if depth>16 or count>LIMIT:raise ValueError('AUTHORING_TREE_LIMIT')
        if type(v) is dict:return dict(type='object',entries=[dict(key=k,node=visit(x,depth+1)) for k,x in sorted(v.items())])
        if type(v) is list:return dict(type='array',items=[visit(x,depth+1) for x in v])
        if v is None:return dict(type='null')
        if type(v) is bool:return dict(type='boolean',value=v)
        if type(v) is str:return dict(type='string',value=v)
        if type(v) is int:return dict(type='integer',value=str(v))
        if type(v) is float and math.isfinite(v):return dict(type='number',value=repr(v))
        raise ValueError('AUTHORING_TYPE_UNSUPPORTED')
    result=visit(value,0)
    if len(canonical_json(result).encode())>256*1024:raise ValueError('AUTHORING_TREE_LIMIT')
    return result

def decode_tree(tree):
    count=0
    def visit(n,depth):
        nonlocal count
        count+=1
        if depth>16 or count>LIMIT or type(n) is not dict:raise ValueError('AUTHORING_TREE_LIMIT')
        kind=n.get('type');fields={'object':{'type','entries'},'array':{'type','items'},'null':{'type'},'boolean':{'type','value'},'string':{'type','value'},'integer':{'type','value'},'number':{'type','value'}}
        if kind not in fields or set(n)!=fields[kind]:raise ValueError('AUTHORING_TYPE_UNSUPPORTED')
        if kind=='object':
            if type(n['entries']) is not list:raise ValueError('AUTHORING_OBJECT_INVALID')
            out={}
            for entry in n['entries']:
                if type(entry) is not dict or set(entry)!={'key','node'} or type(entry['key']) is not str or entry['key'] in out:raise ValueError('AUTHORING_DUPLICATE_OR_INVALID_KEY')
                out[entry['key']]=visit(entry['node'],depth+1)
            return out
        if kind=='array':
            if type(n['items']) is not list:raise ValueError('AUTHORING_ARRAY_INVALID')
            return [visit(x,depth+1) for x in n['items']]
        if kind=='null':return None
        v=n['value']
        if kind=='boolean' and type(v) is bool:return v
        if kind=='string' and type(v) is str:return v
        if kind in {'integer','number'} and type(v) is str and len(v)<=512:
            if kind=='integer' and re.fullmatch(r'-?(0|[1-9][0-9]*)',v):return int(v)
            if kind=='number' and re.fullmatch(r'-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?',v):
                result=float(v)
                if math.isfinite(result) and (result!=0 or Decimal(v)==0):return result
        raise ValueError('AUTHORING_VALUE_INVALID')
    result=visit(tree,0);encode_tree(result);return result

def _path(parts):
    if type(parts) is not list or len(parts)>32 or any(type(k) is not str or not k for k in parts):raise ValueError('AUTHORING_PATH_INVALID')
    path='$'
    for part in parts:path=join_path(path,part)
    if list(parse_path(path))!=parts:raise ValueError('AUTHORING_PATH_INVALID')
    return path

def compile_rules(rows):
    if type(rows) is not list or len(rows)>100:raise ValueError('AUTHORING_RULE_LIMIT')
    result=[]
    for row in rows:
        if type(row) is not dict:raise ValueError('AUTHORING_RULE_INVALID')
        kind=row.get('kind');identity=row.get('id')
        if kind=='advanced':
            if set(row)!={'kind','rule'}:raise ValueError('AUTHORING_RULE_INVALID')
            result.append(RuleInput.model_validate(row['rule']).model_dump());continue
        if kind in {'expected','unchanged'}:
            if set(row)!={'id','kind','path'}|({'value'} if kind=='expected' else set()):raise ValueError('AUTHORING_RULE_INVALID')
            group='expected_state' if kind=='expected' else 'forbidden_changes';check=dict(path=_path(row['path']))
            if kind=='expected':check['value']=decode_tree(row['value'])
        elif kind=='tool':
            if set(row)!={'id','kind','tool','operator','count'} or row['operator'] not in {'times','max_times'} or type(row['count']) is not int or not 0<=row['count']<=10000:raise ValueError('AUTHORING_RULE_INVALID')
            group='tool_expectations';check=dict(tool_name=row['tool'],**{row['operator']:row['count']})
        elif kind=='arguments':
            if set(row)!={'id','kind','tool','arguments','min_calls'}:raise ValueError('AUTHORING_RULE_INVALID')
            group='evaluations';check=dict(version='1.0.0',id='arguments-'+str(identity),kind='tool_arguments',config=dict(tool_name=row['tool'],arguments=decode_tree(row['arguments']),min_calls=row['min_calls']))
        else:raise ValueError('AUTHORING_RULE_UNSUPPORTED')
        rule=RuleInput(id=identity,text='check '+canonical_json(dict(group=group,check=check)))
        parsed,issue=parse_rule(rule)
        if issue or parsed is None:raise ValueError('AUTHORING_RULE_INVALID')
        result.append(rule.model_dump())
    if len({r['id'] for r in result})!=len(result):raise ValueError('AUTHORING_DUPLICATE_RULE')
    return result

def decode_rules(rules):
    if len({r.get('id') for r in rules if type(r) is dict})!=len(rules):raise ValueError('AUTHORING_DUPLICATE_RULE')
    result=[]
    for raw in rules:
        rule=RuleInput.model_validate(raw);parsed,issue=parse_rule(rule);row=None
        if not issue and parsed and rule.version=='1' and rule.uri=='inline':
            group,c=parsed
            if group in {'expected_state','forbidden_changes'}:
                row=dict(id=rule.id,kind='expected' if group=='expected_state' else 'unchanged',path=list(parse_path(c['path'])))
                if group=='expected_state':row['value']=encode_tree(c['value'])
            if group=='tool_expectations' and (c.get('times') is None)!=(c.get('max_times') is None):
                operator='times' if c.get('times') is not None else 'max_times';row=dict(id=rule.id,kind='tool',tool=c['tool_name'],operator=operator,count=c[operator])
            if group=='evaluations' and c['kind']=='tool_arguments' and c['id']=='arguments-'+rule.id:
                row=dict(id=rule.id,kind='arguments',tool=c['config']['tool_name'],arguments=encode_tree(c['config']['arguments']),min_calls=c['config']['min_calls'])
        result.append(row or dict(kind='advanced',rule=rule.model_dump()))
    return result

def optional_tree(value):
    try:return encode_tree(value)
    except ValueError as error:
        if str(error)!='AUTHORING_TREE_LIMIT':raise
        return None

class Authoring:
    def authoring(self,token,project,*,mode,fixture=None,rules=None,case_id=None):
        # Same read-only multi-database snapshot as the catalogue; no schema initialization.
        from agentguard.generation.repository import ScenarioRepository
        from agentguard.management.store import check_id
        with state_lock(self.root),self._scenario_snapshot(time.monotonic()+8) as db:
            actor=self._auth(db,token,project)
            reject_credentials(dict(fixture=fixture,rules=rules))
            if mode=='case':
                if fixture is not None or rules is not None:raise ValueError('AUTHORING_UNKNOWN_FIELDS')
                check_id(case_id);payload=json.loads(self._object(db,project,case_id,'case')['payload'])
                path=self.scenario_repository_path(project)
                if not path.is_file() or path.is_symlink() or path.stat().st_nlink!=1:raise AccessError('SCENARIO_REPOSITORY_UNVERIFIED',409)
                schema='scenario_'+check_id(project);db.execute(f'ATTACH DATABASE ? AS "{schema}"',(path.as_uri()+'?mode=ro',))
                repo=ScenarioRepository(path,connection=db,schema=schema,initialize=False);view=self._case_view(project,case_id,payload,repository=repo)
                scenario=view['case']['scenario'];typed=optional_tree(scenario);initial=None;oracles={}
                if typed is not None:
                    initial=optional_tree(scenario['initial_state']);oracles={k:optional_tree(v) for k,v in view['oracle_checks'].items()}
                    if initial is None or any(v is None for v in oracles.values()):typed=None;initial=None;oracles={}
                coverage = self._case_coverage(db, repo, actor['workspace'], project, payload, view)
                return dict(schema_version=1,coverage=coverage,oracle_trees=oracles,initial_state=initial,ready=view['ready'],scenario=typed,structured_supported=typed is not None,scenario_json=canonical_json(scenario),fingerprint=view['case']['fingerprint'],revision=view['case']['revision'],authorizes_release=False)
            if case_id is not None:raise ValueError('AUTHORING_UNKNOWN_FIELDS')
            if mode=='decode':
                if type(fixture) is not str or type(rules) is not str:raise ValueError('AUTHORING_RAW_REQUIRED')
                f=_json(fixture);r=_json(rules)
                if type(f) is not dict or type(r) is not list or len(r)>100:raise ValueError('AUTHORING_ROOT_INVALID')
                return dict(schema_version=1,fixture=encode_tree(f),rules=decode_rules(r),authorizes_release=False)
            if mode=='compile':
                f=decode_tree(fixture)
                if type(f) is not dict:raise ValueError('AUTHORING_ROOT_INVALID')
                return dict(schema_version=1,fixture_json=canonical_json(f),rules_json=canonical_json(compile_rules(rules)),authorizes_release=False)
            if mode in {'scenario','decode-scenario'}:
                from agentguard.core.scenario import Scenario
                value=_json(fixture) if mode=='decode-scenario' and type(fixture) is str else decode_tree(fixture)
                Scenario.model_validate(value)
                return dict(schema_version=1,scenario_json=canonical_json(value),scenario_tree=optional_tree(value),authoritative_schema_validated=True,authorizes_release=False)
            raise ValueError('AUTHORING_MODE_INVALID')

    def _case_coverage(self, db, repo, tenant, project, payload, view):
        """One authorized snapshot. No secondary fetch, persistence or eligibility decision."""
        from agentguard.core.manifest import digest
        from agentguard.evaluation.coverage import BoundCoverage, assess_controls

        case, review = view["case"], view["review"]
        stale = {"version": "oracle-coverage-v1", "source": "stale", "authorizes_release": False}
        if (set(view["issues"]) & {"SOURCE_OR_REVISION_CHANGED", "REVISION_NOT_ACTIVE"}
                or payload["case"]["fingerprint"] != case["fingerprint"]):
            return stale
        source = json.loads(self._object(db, project, view["connection"], "connection")["payload"])
        if digest(case["runtime"]) != digest(source["runtime"]):
            return stale
        group_id = view.get("generation_id")
        scopes = [p for p in case["provenance"] if p.get("method") == "management-generation-scope@1.0.0"]
        if group_id:
            group = json.loads(self._object(db, project, group_id, "generation")["payload"])
            if (group["connection"] != view["connection"]
                    or group["artifact_digest"] != source["artifact_digest"]
                    or group["runtime_fingerprint"] != digest(source["runtime"])
                    or len(scopes) != 1 or scopes[0].get("generation_id") != group_id
                    or scopes[0].get("request_fingerprint") != group["request_hash"]):
                return stale
        elif scopes and case["id"].endswith("-g-" + str(scopes[0].get("generation_id"))):
            return stale
        if review is not None and (review.get("case_digest") != case["fingerprint"] or
                       review.get("fingerprint") != digest({k:v for k,v in review.items() if k != "fingerprint"})):
            return stale
        if view["status"] not in ("approved", "reviewed", "draft") or (
                view["status"] == "reviewed" and not review):
            return stale
        approved = view["status"] == "approved"
        if approved:
            candidate, _, _ = repo.get(case["id"], case["revision"])
            try:
                repo._verify_review(candidate, review or {})
            except (KeyError, ValueError):
                return stale
        runtime = case["runtime"]
        result = assess_controls(
            case["scenario"], runtime["agent"]["transport"], runtime["environment"]["kind"],
            approved=approved, proposed=case["revision"] == 1 and not review,
            unresolved=bool(case["unresolved"]) or not view["ready"],
        )
        binding = digest(["oracle-coverage-v1", tenant, project, view["connection"],
                          source["artifact_digest"], group_id, view["id"], case["id"],
                          case["revision"], case["fingerprint"], view["status"], review])
        return BoundCoverage(**result.model_dump(), binding=binding,
                    source="current" if group_id else "legacy", approved=approved,
                    review=review["fingerprint"] if review else "", status=view["status"],
                    connection=view["connection"], generation=group_id, case_id=view["id"]).model_dump(mode="json")
