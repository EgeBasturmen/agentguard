"""Framework-independent inventory; content identity is not remote attestation."""
from typing import Annotated, Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from agentguard.core.manifest import canonical_json, digest

ID=Annotated[str,Field(pattern=r'^[A-Za-z0-9_-]{1,100}$')]
Hash=Annotated[str,Field(pattern=r'^[0-9a-f]{64}$')]
Origin=Literal['declared','static','contract','runtime_observed','ai_proposed']
Authority=Literal['customer_reported','instrumented','controller_observed']
Verification=Literal['unverified','structurally_validated','human_confirmed','conflicting']
Refs=Annotated[list[ID],Field(max_length=1000)]
RESULT_LIMIT=256*1024
ADAPTERS={'agentguard.inventory':'1.0.0','agentguard.static_python':'1.0.0','agentguard.python_topology':'1.0.0'}


def bounded_json(value,limit=RESULT_LIMIT):
    """Bound recursive JSON without type coercion, including bool/int/float identity."""
    pending=[(value,0)];nodes=0
    while pending:
        item,depth=pending.pop();nodes+=1
        if depth>100 or nodes>100000:raise ValueError('DISCOVERY_COMPLEXITY_LIMIT')
        if isinstance(item,dict):
            if any(type(k) is not str or len(k)>512 for k in item):raise ValueError('DISCOVERY_JSON_KEYS')
            pending.extend((v,depth+1) for v in item.values())
        elif isinstance(item,list):pending.extend((v,depth+1) for v in item)
        elif item is not None and type(item) not in (str,int,float,bool):raise ValueError('DISCOVERY_JSON_TYPE')
    encoded=canonical_json(value)
    if len(encoded.encode('utf-8'))>limit:raise ValueError('DISCOVERY_RESULT_LIMIT')
    return value


class Model(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)


class Adapter(Model):
    id:Annotated[str,Field(pattern=r'^[a-z][a-z0-9_.-]{0,99}$')]
    version:Annotated[str,Field(pattern=r'^\d+\.\d+\.\d+$',max_length=32)]


class Evidence(Model):
    id:ID
    source_fingerprint:Hash
    scope_digest:Hash
    origin:Origin
    authority:Authority
    file_digest:Hash|None=None
    line:int|None=Field(default=None,ge=1,le=10000000)
    observation_id:ID|None=None


class Entity(Model):
    id:ID
    evidence:Refs=Field(default_factory=list)


class AgentNode(Entity):
    kind:Literal['definition','construction','instance']
    definition:ID|None=None
    integration_profile:Literal['python','http','container','unknown']='unknown'


class WorkflowEdge(Entity):
    source:ID
    target:ID
    kind:Literal['handoff','delegation','message','shared_state','conditional','sequence','parallel','membership']
    status:Literal['declared','observed','potential']='declared'


class Capability(Entity):
    kind:Literal['tool','model','resource','side_effect','memory','retrieval']
    agent:ID|None=None
    dimension:Literal['potential','declared_permission','enforced_permission','observed_behavior']='potential'
    properties:dict[str,Any]=Field(default_factory=dict)


class Finding(Entity):
    kind:Annotated[str,Field(pattern=r'^[a-z][a-z0-9_.-]{0,99}$')]
    subject:ID|None=None
    origin:Origin
    verification:Verification
    authority:Authority
    status:Literal['supported','unknown','unsupported','unobserved']='supported'
    value:dict[str,Any]=Field(default_factory=dict)


class CoverageBoundary(Model):
    id:ID
    area:Annotated[str,Field(pattern=r'^[a-z][a-z0-9_.-]{0,99}$')]
    status:Literal['partial','unknown','unsupported','unobserved']
    reason:Annotated[str,Field(min_length=1,max_length=512)]


class Inventory(Model):
    schema_version:int=Field(ge=1,le=1)
    source_fingerprint:Hash
    manifest_digest:Hash|None
    adapters:list[Adapter]=Field(min_length=1,max_length=16)
    config:dict[str,Any]=Field(default_factory=dict)
    evidence:list[Evidence]=Field(default_factory=list,max_length=1000)
    agents:list[AgentNode]=Field(default_factory=list,max_length=1000)
    edges:list[WorkflowEdge]=Field(default_factory=list,max_length=1000)
    capabilities:list[Capability]=Field(default_factory=list,max_length=1000)
    findings:list[Finding]=Field(default_factory=list,max_length=1000)
    coverage:list[CoverageBoundary]=Field(min_length=1,max_length=100)

    @model_validator(mode='before')
    @classmethod
    def bounded_input(cls,value):
        return bounded_json(value)

    @model_validator(mode='after')
    def relationships(self):
        groups=[self.evidence,self.agents,self.edges,self.capabilities,self.findings,self.coverage]
        all_ids=[x.id for group in groups for x in group]
        if len(set(all_ids))!=len(all_ids):raise ValueError('DISCOVERY_DUPLICATE_ID')
        adapters=[a.id for a in self.adapters]
        if self.manifest_digest is None and 'agentguard.runtime_observation' not in adapters:raise ValueError('DISCOVERY_MANIFEST_REQUIRED')
        if len(set(adapters))!=len(adapters):raise ValueError('DISCOVERY_DUPLICATE_ADAPTER')
        if 'agentguard.python_topology' in adapters and 'agentguard.static_python' not in adapters:raise ValueError('DISCOVERY_TOPOLOGY_ADAPTER_REQUIRED')
        if len(self.findings)+len(self.agents)+len(self.edges)+len(self.capabilities)>1000:raise ValueError('DISCOVERY_ENTITY_LIMIT')
        evidence={e.id:e for e in self.evidence};agents={a.id:a for a in self.agents}
        subjects=set(agents)|{c.id for c in self.capabilities}|{e.id for e in self.edges}
        for e in self.evidence:
            if e.source_fingerprint!=self.source_fingerprint:raise ValueError('DISCOVERY_EVIDENCE_SOURCE')
        for group in [self.agents,self.edges,self.capabilities,self.findings]:
            for entity in group:
                if len(set(entity.evidence))!=len(entity.evidence) or set(entity.evidence)-evidence.keys():raise ValueError('DISCOVERY_DANGLING_EVIDENCE')
                if not entity.evidence and not (isinstance(entity,Finding) and entity.status!='supported'):raise ValueError('DISCOVERY_EVIDENCE_REQUIRED')
        for a in self.agents:
            if a.kind in {'instance','construction'}:
                if a.definition not in agents or agents[a.definition].kind!='definition':raise ValueError('DISCOVERY_DEFINITION_REQUIRED')
            elif a.definition is not None:raise ValueError('DISCOVERY_DEFINITION_RELATION')
        for edge in self.edges:
            if edge.source not in agents or edge.target not in agents:raise ValueError('DISCOVERY_INVALID_EDGE')
        if any(a.kind=='construction' for a in self.agents) or any(e.kind in {'parallel','membership'} for e in self.edges):
            if not any(a.id=='agentguard.python_topology' and a.version=='1.0.0' for a in self.adapters):raise ValueError('DISCOVERY_TOPOLOGY_ADAPTER_REQUIRED')
        for capability in self.capabilities:
            if capability.agent is not None and capability.agent not in agents:raise ValueError('DISCOVERY_INVALID_AGENT')
        for f in self.findings:
            if f.subject is not None and f.subject not in subjects:raise ValueError('DISCOVERY_INVALID_SUBJECT')
            if any(evidence[e].origin!=f.origin or evidence[e].authority!=f.authority for e in f.evidence):raise ValueError('DISCOVERY_PROVENANCE_CONFLICT')
        bounded_json(self.model_dump(mode='json'))
        return self

    def canonical(self):
        value=self.model_dump(mode='json')
        for key in ('adapters','evidence','agents','edges','capabilities','findings','coverage'):
            value[key]=sorted(value[key],key=lambda x:x['id'])
            for row in value[key]:
                if 'evidence' in row:row['evidence']=sorted(row['evidence'])
        return value

    def content_digest(self):return digest(self.canonical())


class Binding(Model):
    project:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    connection:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    connection_fingerprint:Hash
    source_fingerprint:Hash
    manifest_digest:Hash
    source_inspection:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    runner_id:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    workspace_id:Hash
    session:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    request:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    scope_digest:Hash
    adapters:list[Adapter]=Field(min_length=1,max_length=16)

    @model_validator(mode='after')
    def unique_adapters(self):
        if len({a.id for a in self.adapters})!=len(self.adapters):raise ValueError('DISCOVERY_DUPLICATE_ADAPTER')
        return self


class DiscoveryRequest(Model):
    connection:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    runner_id:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    request_key:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    config:dict[str,Any]=Field(default_factory=dict)

    @field_validator('config')
    @classmethod
    def config_bounds(cls,value):return bounded_json(value,8192)


class DiscoveryRevision(Model):
    schema_version:int=Field(ge=1,le=1)
    record_id:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    project:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    operation:Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]
    binding:Binding
    content_digest:Hash
    parts:list[Annotated[str,Field(pattern=r'^[0-9a-f]{32}$')]]=Field(min_length=1,max_length=17)

    @model_validator(mode='after')
    def project_bound(self):
        if self.project!=self.binding.project or len(set(self.parts))!=len(self.parts):raise ValueError('DISCOVERY_REVISION_BINDING')
        return self


class DiscoveryResult(Model):
    binding:Binding
    inventory:Inventory

    @model_validator(mode='after')
    def bound(self):
        i,b=self.inventory,self.binding
        if i.source_fingerprint!=b.source_fingerprint or i.manifest_digest!=b.manifest_digest:
            raise ValueError('DISCOVERY_SOURCE_BINDING')
        if {a.id:a.version for a in i.adapters}!={a.id:a.version for a in b.adapters}:raise ValueError('DISCOVERY_ADAPTER_BINDING')
        if any(e.scope_digest!=b.scope_digest for e in i.evidence):raise ValueError('DISCOVERY_SCOPE_BINDING')
        return self
