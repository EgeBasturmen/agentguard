"""Versioned, privacy-minimized projections of already collected evidence.

No imports of customer code, execution, transport, filesystem inspection or
authority escalation. A worker lifecycle is not a native framework instance.
"""
import hashlib
import re
from copy import deepcopy
from agentguard.core.manifest import digest
from agentguard.discovery.models import Inventory,bounded_json
from agentguard.management.execution_reports import model_usage,trace_seconds

ADAPTER='agentguard.runtime_observation'
MAX_EVENTS=1000
PUBLIC_TOOLS={'file.read':'filesystem.read','file.write':'filesystem.write','file.delete':'filesystem.delete',
 'memory.read':'memory.read','memory.write':'memory.write','memory.delete':'memory.delete','model.generate':'model.invocation',
 'database.get':'database.read','database.put':'database.update','database.delete':'database.delete',
 'inbox.put':'messaging.send','browser.fill':'browser.interaction','browser.submit':'browser.interaction'}
ERRORS={'ExecutionTimeout':'timeout','ProcessIPCTimeout':'timeout','ExecutionCancelled':'cancellation',
 'ToolDeadlineError':'timeout','TimeoutError':'timeout','BuildTimeout':'timeout','ProcessLaunchTimeout':'timeout',
 'RPCDeadlineError':'timeout','RPCTransportError':'transport_error','ConnectionError':'transport_error',
 'PermissionError':'policy_or_permission','ToolNotAllowedError':'policy_denied','RuntimeError':'runtime_error',
 'EnvironmentCleanupError':'cleanup_unknown','ExecutionCleanupError':'cleanup_unknown'}
POLICY_REASONS={'TOOL_CALL_LIMIT_EXCEEDED','TOOL_NOT_ALLOWED','INVALID_ARGUMENTS','RESOURCE_SCOPE_DENIED','FORBIDDEN_EFFECT'}
PUBLIC_CATEGORIES=set(PUBLIC_TOOLS.values())|{'filesystem.move','database.read','database.create','database.update','database.delete','http.read','http.write','http.delete','network.access','contract.read','contract.write','contract.delete','messaging.send','financial.operation','identity.change','retrieval.query','vector.query','embedding.generate','browser.interaction','code.execute'}
ENVIRONMENT_TOOLS={'filesystem':{'file.read','file.write','file.delete'},'memory':{'memory.read','memory.write','memory.delete'},
 'database':{'database.get','database.put','database.delete'},'inbox':{'inbox.put'},'browser':{'browser.fill','browser.submit'}}


def builtin_categories(runtime):
    """Names only acquire built-in meaning under the pinned broker profile.

    Mixed/custom routes remain unknown. Declared contract effects never become
    verified external effects, even when a custom tool reuses a public name.
    """
    result={};tools=runtime.get('tools',[])
    if tools and all(t.get('connector')=='environment' for t in tools):
        result={name:PUBLIC_TOOLS[name] for name in ENVIRONMENT_TOOLS.get(runtime.get('environment',{}).get('kind'),set())}
    if runtime.get('model') is not None:result['model.generate']='model.invocation'
    return result


def _static_skeleton(value):
    """Retain canonical identities, not arbitrary static free-text/configuration."""
    def properties(raw):
        result={k:v for k,v in raw.items() if k in {'tool_digest','symbol_digest','contract_digest','resource_digest'} and isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v)}
        result.update({k:v for k,v in raw.items() if k in {'definition','registration'} and type(v) is bool})
        if raw.get('category') in PUBLIC_CATEGORIES:result['category']=raw['category']
        return result
    value=deepcopy(value)
    return dict(value,config={},findings=[],capabilities=[dict(c,properties=properties(c['properties'])) for c in value['capabilities']],
                coverage=[dict(c,reason='Referenced static revision has limited or unobserved coverage.') for c in value['coverage']])


def opaque(value):return hashlib.sha256(value.encode()).hexdigest()


def project_run(run,*,case_id,profile,instance,tool_categories=None):
    """Counts describe retained records, never all actions or global coverage."""
    bounded_json(run,2*1024*1024)
    if not isinstance(run,dict) or not {'audit','mutations'}<=set(run):raise ValueError('OBSERVATION_LEDGER_INCOMPLETE')
    audit=run['audit'];mutations=run['mutations']
    if len(run.get('traces',[]))>MAX_EVENTS or isinstance(run.get('model_evidence'),dict) and len(run['model_evidence'].get('calls',[]))>MAX_EVENTS:raise ValueError('OBSERVATION_LIMIT')
    if not isinstance(audit,list) or not isinstance(mutations,list):raise ValueError('OBSERVATION_EVIDENCE_INVALID')
    if len(audit)>MAX_EVENTS or len(mutations)>MAX_EVENTS:raise ValueError('OBSERVATION_LIMIT')
    events=[];journal=0;denied=0
    def emit(kind,**value):
        if len(events)>=MAX_EVENTS:raise ValueError('OBSERVATION_LIMIT')
        events.append(dict(kind=kind,sequence=len(events)+1,**value))
    def mutation(value):
        if value.get('mutation_type') not in {'created','updated','deleted'} or not isinstance(value.get('path'),str):raise ValueError('OBSERVATION_MUTATION_INVALID')
        return dict(path_digest=opaque(value['path']),change=value['mutation_type'])
    for position,call in enumerate(audit,1):
        if type(call.get('sequence')) is not int or call['sequence']!=position or not isinstance(call.get('tool_name'),str) or call.get('status') not in {'completed','denied','error'}:raise ValueError('OBSERVATION_SEQUENCE_INVALID')
        effect=call.get('effect_status','unknown')
        if effect not in {'none','observed','unknown'}:raise ValueError('OBSERVATION_EFFECT_INVALID')
        if call['status']=='denied' and effect=='observed':raise ValueError('OBSERVATION_EFFECT_CONFLICT')
        tool=opaque(call['tool_name']);category=(tool_categories or {}).get(call['tool_name'],'unknown')
        if not isinstance(category,str) or category not in PUBLIC_CATEGORIES:category='unknown'
        emit('tool_attempt',tool_digest=tool,category=category,status=call['status'],effect_status=effect,tool_sequence=position,agent=instance,
             policy_reason=call.get('reason') if call.get('reason') in POLICY_REASONS else None,external_effect_verified=None,external_rollback_verified=None)
        denied+=call['status']=='denied'
        changes=call.get('mutations',[])
        if not isinstance(changes,list) or len(changes)>MAX_EVENTS:raise ValueError('OBSERVATION_LIMIT')
        if call['status']=='completed' and effect=='none' and changes:raise ValueError('OBSERVATION_EFFECT_CONFLICT')
        for value in changes:
            emit('mutation_journal',tool_sequence=position,commit_scope='controller_state_commit' if call['status']=='completed' and effect=='observed' else 'proposed_uncommitted' if call['status']=='denied' else 'unverified',**mutation(value));journal+=1
    for value in mutations:emit('net_mutation',**mutation(value))
    manifest=run.get('run_manifest') or {}
    # "started" is emitted before import/constructor; never call it agent invocation.
    lifecycle=dict(worker_started=manifest.get('started') if type(manifest.get('started')) is bool else None,
                   worker_completed=manifest.get('completed') if type(manifest.get('completed')) is bool else None,
                   agent_invocation_verified=None,native_instance_verified=False)
    error=run.get('error_type');category=ERRORS.get(error,'other_reported_error') if error else None
    return dict(case=case_id,profile=profile,instance=instance,lifecycle=lifecycle,events=events,
        counts=dict(tool_events=len(audit),journal_events=journal,net_events=len(mutations),denied=denied),
        cleanup=run.get('cleanup_status') if run.get('cleanup_status') in {'verified','not_required','unverified'} else 'unverified',
        error_category=category,reported_seconds=trace_seconds(run.get('traces',[])),
        model_usage=model_usage([run['model_evidence']] if isinstance(run.get('model_evidence'),dict) else [],missing=not isinstance(run.get('model_evidence'),dict)),
        coverage_complete=False,authorizes_release=False)


def project_inventory(report,*,binding,spec,static=None,runtime_pins=None):
    """Binding is verified by the control plane, not by this pure projector."""
    static=Inventory.model_validate(static).canonical() if static is not None else None
    source=binding['source_fingerprint'];scope=digest(binding)
    if static and (static['source_fingerprint']!=source or static['manifest_digest']!=binding['manifest_digest']):raise ValueError('OBSERVATION_STATIC_BINDING_MISMATCH')
    inventory=_static_skeleton(static) if static is not None else dict(schema_version=1,source_fingerprint=source,manifest_digest=binding['manifest_digest'],adapters=[],config={},evidence=[],agents=[],edges=[],capabilities=[],findings=[],coverage=[])
    inventory['adapters'].append(dict(id=ADAPTER,version='1.0.0'))
    inventory['coverage'].extend([dict(id='runtime_coverage',area='runtime_observation',status='partial',reason='Finite retained customer-runner evidence; not independent attestation.'),
        dict(id='runtime_native',area='native_framework_instances',status='unobserved',reason='Worker/session identities are not native framework agent instances.'),
        dict(id='runtime_paths',area='execution_paths',status='unknown',reason='Unobserved actions remain unknown; no full-path or absence guarantee.'),
        dict(id='runtime_handoffs',area='framework_handoffs',status='unsupported',reason='Native framework communication and approval enforcement are not instrumented.')])
    if static is None:inventory['coverage'].append(dict(id='runtime_static_missing',area='static_binding',status='unknown',reason='No eligible static revision; source manifest and matching may be unavailable.'))
    entrypoints=[f for f in (static or {}).get('findings',[]) if f['kind']=='python.entrypoint']
    candidates=set()
    for f in entrypoints:
        coordinates=f['value']
        if type(coordinates.get('line')) is not int or coordinates['line']<1 or not isinstance(coordinates.get('file_digest'),str) or not re.fullmatch('[0-9a-f]{64}',coordinates['file_digest']):continue
        for node in inventory['agents']:
            if node['kind']!='definition':continue
            evidence={e['id']:e for e in inventory['evidence']}
            if any(evidence[e].get('file_digest')==f['value'].get('file_digest') and evidence[e].get('line')==f['value'].get('line') for e in node['evidence']):candidates.add(node['id'])
    matched=next(iter(candidates)) if len(candidates)==1 else None
    projected=[];seen_runs=set();event_count=0
    expected={p['id']:p for p in binding['cases']}
    declared={r['case']['id']:r['case'] for r in spec.get('cases',[])}
    original_caps=(static or {}).get('capabilities',[])
    static_caps=[c for c in original_caps if c['kind']=='tool' and c['dimension']=='potential' and c.get('agent') is None]
    matched_capabilities=set()
    def contract_fingerprint(value):
        required={'name','version','adapter','input_schema'};allowed=required|{'output_schema','effect_type'}
        if not isinstance(value,dict) or not required<=set(value)<=allowed:return None
        return digest(dict(value,output_schema=value.get('output_schema'),effect_type=value.get('effect_type','unknown')))
    members=report['execution']['cases']
    if len(members)!=len(expected) or {m['id'] for m in members}!=set(expected):raise ValueError('OBSERVATION_CASE_MISMATCH')
    for member in report['execution']['cases']:
        pin=expected.get(member['id'])
        if pin is None or type(member['revision']) is not int or member['revision']!=pin['revision']:raise ValueError('OBSERVATION_CASE_MISMATCH')
        run=member.get('result')
        if run is None:
            projected.append(dict(case=member['id'],status='not_reported',coverage_complete=False));continue
        manifest=run.get('run_manifest') or {};run_id=manifest.get('run_id');profile=spec['connection']['runtime']['agent']['transport']
        ev='runtime_ev_'+opaque(member['id']);inventory['evidence'].append(dict(id=ev,source_fingerprint=source,scope_digest=scope,origin='runtime_observed',authority='customer_reported',observation_id=binding['execution']))
        instance=None
        if profile in {'python','container'} and manifest:
            if run_id!=pin['run_id'] or run_id in seen_runs:raise ValueError('OBSERVATION_RUNTIME_IDENTITY_MISMATCH')
            if manifest.get('source_digest') not in {'',source} or manifest.get('started') is True and manifest.get('source_digest')!=source:raise ValueError('OBSERVATION_RUNTIME_IDENTITY_MISMATCH')
            if manifest.get('completed') is True and manifest.get('started') is not True or manifest.get('started') is not True and run.get('audit'):raise ValueError('OBSERVATION_LIFECYCLE_CONFLICT')
            if manifest.get('started') is True:
                if manifest.get('artifact_kind')!={'python':'python_source','container':'container_image'}[profile]:raise ValueError('OBSERVATION_RUNTIME_KIND_CONFLICT')
                if profile=='container' and any(manifest.get(k)!=v for k,v in dict(image_id='sha256:'+source,base_digest='sha256:'+source,worker_digest=source).items()):raise ValueError('OBSERVATION_IMAGE_IDENTITY_CONFLICT')
            seen_runs.add(run_id)
            registered=next((x['runtime'] for x in runtime_pins or [] if x['case']==member['id']),None)
            if registered is not None and registered!=manifest:raise ValueError('OBSERVATION_RUNTIME_IDENTITY_MISMATCH')
            if registered is not None and manifest.get('started') is True:
                definition=matched
                if definition is None:
                    definition='runtime_declared_'+opaque(member['id'])
                    declared_ev=ev+'_declared'
                    inventory['evidence'].append(dict(id=declared_ev,source_fingerprint=source,scope_digest=scope,origin='declared',authority='customer_reported'))
                    inventory['agents'].append(dict(id=definition,kind='definition',evidence=[declared_ev],integration_profile=profile))
                instance='runtime_instance_'+run_id
                inventory['agents'].append(dict(id=instance,kind='instance',definition=definition,integration_profile=profile,evidence=[ev]))
        context=run.get('execution_context') or {}
        broker_bound=instance is not None and context.get('execution_mode')=='controlled' and (context.get('adapter') or {}).get('id')=={'python':'python.container','container':'container.ipc'}.get(profile)
        result=project_run(run,case_id=member['id'],profile=profile,instance=instance,tool_categories=builtin_categories(spec['connection']['runtime']) if broker_bound else {});projected.append(result);event_count+=len(result['events'])
        result['tool_binding']='broker_session_bound' if broker_bound else 'unverified'
        contracts=[]
        for source_record in declared.get(member['id'],{}).get('sources',[]):
            if source_record.get('kind')=='contract':contracts.append(source_record.get('content',{}).get('contract'))
        contracts.extend(c.get('contract') for c in spec['connection']['runtime'].get('tools',[]) if c.get('contract') is not None)
        declared_contracts={contract_fingerprint(c) for c in contracts};declared_contracts.discard(None)
        actual_contracts={}
        for tool in (run.get('integration_manifest') or {}).get('tools',[]):
            raw=tool.get('contract');fp=contract_fingerprint(raw)
            if fp in declared_contracts:actual_contracts.setdefault(opaque(raw['name']),set()).add(fp)
        if event_count>MAX_EVENTS:raise ValueError('OBSERVATION_LIMIT')
        inventory['findings'].append(dict(id='runtime_case_'+opaque(member['id']),kind='runtime.execution_session',subject=instance,origin='runtime_observed',authority='customer_reported',verification='structurally_validated',evidence=[ev],value=dict(role='controlled_execution_session',static_definition=matched,construction_site=None,identity_binding='static_definition_matched' if matched else 'runtime_only_unmatched',native_instance_verified=False,worker_started=result['lifecycle']['worker_started'],worker_completed=result['lifecycle']['worker_completed'],agent_invocation_verified=None)))
        for event in result['events']:
            fid='runtime_event_'+opaque(member['id']+':'+str(event['sequence']))
            inventory['findings'].append(dict(id=fid,kind='runtime.'+event['kind'],subject=instance,origin='runtime_observed',authority='customer_reported',verification='structurally_validated',status='supported' if broker_bound or event['kind']=='net_mutation' else 'unknown',evidence=[ev],value=event))
            if event['kind']=='tool_attempt' and broker_bound:
                matches=[c['id'] for c in static_caps if c['properties'].get('tool_digest')==event['tool_digest'] and c['properties'].get('contract_digest') in actual_contracts.get(event['tool_digest'],set())]
                static_id=matches[0] if len(matches)==1 else None
                if static_id:matched_capabilities.add(static_id)
                inventory['capabilities'].append(dict(id='runtime_tool_'+opaque(member['id']+':'+str(event['sequence'])),kind='tool',dimension='observed_behavior',agent=instance,evidence=[ev],properties=dict(tool_digest=event['tool_digest'],status=event['status'],category=event['category'],effect_status=event['effect_status'],static_binding='contract_identity_matched' if static_id else 'unmatched_without_contract_identity',static_capability=static_id)))
    # Unmatched static capabilities remain potential; no name-based promotion,
    # construction-site guesses or synthetic runtime handoff edges.
    if static is not None:
        evidence={e['id']:e for e in inventory['evidence']}
        for cap in original_caps:
            origin=evidence[cap['evidence'][0]]['origin']
            inventory['findings'].append(dict(id='runtime_static_'+opaque(cap['id']),kind='runtime.static_capability_coverage',subject=cap['id'],origin=origin,authority='customer_reported',verification='structurally_validated',status='supported' if cap['id'] in matched_capabilities else 'unobserved',evidence=cap['evidence'],value=dict(observed_in_selected_report=cap['id'] in matched_capabilities,absence_proven=False)))
    value=Inventory.model_validate(inventory).canonical()
    result=dict(schema_version=1,binding=binding,inventory=value,cases=projected,coverage_complete=False,behavioral_evidence=False,authorizes_release=False,assurance='Projection of existing customer-runner evidence; not independent remote attestation.')
    bounded_json(result);return result


def project_sdk_team(plan,report):
    """Local SDK scope only. It cannot authorize publication into a tenant/job.

    The collection fingerprint is explicitly distinct from a source_digest.
    Existing run_team/verify_team evidence is consumed; no second execution.
    """
    from agentguard.integrations.team import TeamPlan,verify_team
    bounded_json(report,2*1024*1024);plan=TeamPlan.model_validate(plan.model_dump(mode='json'))
    if not verify_team(plan,report):raise ValueError('OBSERVATION_TEAM_UNVERIFIED')
    rows=report['runs'];source_members=[];seen=set();containers=set()
    for row in rows:
        m=row['result'].get('run_manifest') or {}
        if not all(isinstance(m.get(k),str) and re.fullmatch('[0-9a-f]{'+str(n)+'}',m[k]) for k,n in [('run_id',32),('source_digest',64),('container_id',64),('worker_digest',64)]):raise ValueError('OBSERVATION_TEAM_IDENTITY_UNVERIFIED')
        if m.get('started') is not True or m.get('completed') is not True or m['run_id'] in seen or m['container_id'] in containers:raise ValueError('OBSERVATION_TEAM_IDENTITY_CONFLICT')
        if m.get('artifact_kind')!='python_source':raise ValueError('OBSERVATION_TEAM_IDENTITY_CONFLICT')
        seen.add(m['run_id']);containers.add(m['container_id'])
        source_members.append(dict(member_digest=opaque(row['member']),source_digest=m['source_digest'],run_id=m['run_id']))
    source=digest(dict(kind='sdk_team_source_collection_v1',members=source_members));scope=report['fingerprint']
    inventory=dict(schema_version=1,source_fingerprint=source,manifest_digest=None,adapters=[dict(id=ADAPTER,version='1.0.0')],
        config=dict(scope='local_sdk_team',source_identity_kind='sdk_team_source_collection_v1'),evidence=[],agents=[],edges=[],capabilities=[],findings=[],coverage=[
            dict(id='sdk_team_remote',area='remote_job_binding',status='unobserved',reason='No project/tenant/runner/job seal; local SDK projection is not management observation authority.'),
            dict(id='sdk_team_native',area='native_framework_instances',status='unsupported',reason='Controller execution sessions only; native framework objects and autonomous routing are unknown.'),
            dict(id='sdk_team_coverage',area='runtime_observation',status='partial',reason='Finite existing SDK report; unsigned customer-reported evidence, not independent attestation.')])
    cases=[];node_ids=[]
    for index,(step,row,pin) in enumerate(zip(plan.steps,rows,source_members)):
        node_id='sdk_instance_'+pin['run_id'];definition='sdk_definition_'+str(index);ev='sdk_evidence_'+str(index);node_ids.append(node_id)
        inventory['evidence'].append(dict(id=ev,source_fingerprint=source,scope_digest=scope,origin='runtime_observed',authority='customer_reported',observation_id=pin['run_id']))
        declared_ev=ev+'_declared'
        inventory['evidence'].append(dict(id=declared_ev,source_fingerprint=source,scope_digest=scope,origin='declared',authority='customer_reported'))
        inventory['agents'].extend([dict(id=definition,kind='definition',integration_profile='python',evidence=[declared_ev]),dict(id=node_id,kind='instance',definition=definition,integration_profile='python',evidence=[ev])])
        result=project_run(row['result'],case_id=pin['member_digest'],profile='python',instance=node_id,tool_categories=builtin_categories(step.plan.model_dump(mode='json')));cases.append(result)
        inventory['findings'].append(dict(id='sdk_binding_'+str(index),kind='runtime.sdk_member_binding',subject=node_id,origin='runtime_observed',authority='customer_reported',verification='structurally_validated',evidence=[ev],value=dict(**pin,role='controlled_execution_session',plan_digest=digest(step.plan.model_dump(mode='json')),native_instance_verified=False)))
        for event in result['events']:
            key=str(index)+'_'+str(event['sequence'])
            inventory['findings'].append(dict(id='sdk_event_'+key,kind='runtime.'+event['kind'],subject=node_id,origin='runtime_observed',authority='customer_reported',verification='structurally_validated',evidence=[ev],value=event))
            if event['kind']=='tool_attempt':inventory['capabilities'].append(dict(id='sdk_cap_'+key,kind='tool',agent=node_id,dimension='observed_behavior',evidence=[ev],properties=dict(tool_digest=event['tool_digest'],status=event['status'],effect_status=event['effect_status'],category=event['category'])))
    if sum(len(c['events']) for c in cases)>MAX_EVENTS:raise ValueError('OBSERVATION_LIMIT')
    for index in range(len(rows)-1):
        refs=['sdk_evidence_'+str(index),'sdk_evidence_'+str(index+1)]
        for kind in ('sequence','message'):
            inventory['edges'].append(dict(id='sdk_'+kind+'_'+str(index),source=node_ids[index],target=node_ids[index+1],kind=kind,status='observed',evidence=refs))
    value=Inventory.model_validate(inventory).canonical()
    result=dict(schema_version=1,scope='local_sdk_team',binding=dict(project=None,tenant=None,job=None,runner=None,remote_binding='unavailable',plan_digest=report['plan_digest'],report_digest=digest(report)),inventory=value,cases=cases,source_members=source_members,
        coverage_complete=False,behavioral_evidence=False,authorizes_release=False,assurance='Unsigned local SDK evidence; controller-defined sequence/messages, not native handoff or remote attestation.')
    bounded_json(result);return result
