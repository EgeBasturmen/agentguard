"""Customer-side execution. The management server never imports/builds customer agent code."""
from pathlib import Path
import tempfile
import threading
import time
from agentguard.generation.repository import ScenarioRepository,Snapshot
from agentguard.generation.models import Candidate
from agentguard.generation.execution import SuiteRunner
from agentguard.integrations.plan import run_integration_plan,IntegrationPlan
from agentguard.execution.agent_spec import AgentLaunchSpec
from agentguard.management.objects import safe_runtime
from agentguard.management.store import AccessError

def execute_spec(spec,source_root,*,cancel_event=None,allow_external=False,allow_live_models=False,execution_binding=None):
    if cancel_event is not None and cancel_event.is_set():raise AccessError('RUNNER_EXECUTION_CANCELLED',409)
    root=Path(source_root).resolve(strict=True)
    snapshot=Snapshot.model_validate(spec['snapshot']);connection=spec['connection']
    from agentguard.execution.source_inspection import workspace_identity,read_python_snapshot
    selected_workspace_id=workspace_identity(source_root)
    registration=connection.get('source_registration')
    if registration and selected_workspace_id!=registration['workspace_id']:raise AccessError('SOURCE_ROOT_ESCAPE',400)
    for member in spec['cases']:
        case=Candidate.model_validate(member['case']);runtime=safe_runtime(case.runtime.model_dump(mode='json'),allow_live_models=allow_live_models)
        if runtime.model_dump(mode='json')!=connection['runtime']:raise AccessError('CONNECTION_BINDING_CHANGED',400)
        if (runtime.agent.transport=='http' or runtime.environment.kind=='http' or any(t.endpoint is not None for t in runtime.tools) or runtime.model and runtime.model.mode=='live') and not allow_external:raise AccessError('RUNNER_EXTERNAL_GRANT_REQUIRED',400)
        source=root/runtime.agent.source_dir
        if source.is_symlink() or not source.resolve().is_relative_to(root):raise AccessError('SOURCE_ROOT_ESCAPE',400)
        if runtime.agent.transport=='python':
            _,observed=read_python_snapshot(root,runtime.agent.reference,runtime.agent.source_dir,runtime.agent.include_files,cancel_event=cancel_event)
            if observed!=connection['artifact_digest']:raise AccessError('SOURCE_VERSION_MISMATCH',400)
        elif runtime.agent.transport=='container' and runtime.agent.image.split('sha256:')[-1]!=connection['artifact_digest']:raise AccessError('IMAGE_VERSION_MISMATCH',400)
    with tempfile.TemporaryDirectory(prefix='agentguard-private-runner-') as directory:
        repository=ScenarioRepository(Path(directory)/'admission.sqlite')
        for member in spec['cases']:
            case=Candidate.model_validate(member['case']);review=member['review'];repository.add(case)
            repository.review(case.id,case.revision,reviewer=review['reviewer'],decisions=review['decisions'],
                fixture_confirmed=review['fixture_confirmed'],classification_confirmed=review['classification_confirmed'],notes=review['notes'])
            repository.approve(case.id,case.revision,reviewer=review['approver'],expected_digest=case.fingerprint)
        actual=repository.freeze(snapshot.id,[(p['id'],p['revision']) for p in snapshot.cases],requirements=snapshot.requirements)
        if actual!=snapshot:raise AccessError('APPROVAL_BINDING_CHANGED',400)
        if spec['kind']=='preflight':
            checks=[]
            for member in spec['cases']:
                if cancel_event is not None and cancel_event.is_set():raise AccessError('RUNNER_EXECUTION_CANCELLED',409)
                case=Candidate.model_validate(member['case']);result=run_integration_plan(IntegrationPlan.model_validate(case.plan()),base_dir=root,preflight_only=True,**({'expected_source_digest':connection['artifact_digest'],'expected_workspace_id':selected_workspace_id} if case.runtime.agent.transport=='python' else {}))
                checks.append(dict(case_id=case.id,supported=result.supported,issues=result.issues,coverage_gaps=result.coverage_gaps))
            return dict(preflight=dict(schema_version=1,checks=checks,agent_invoked=False,verification_level='configuration/source-pin/preflight; not behavior'))
        if spec['kind']!='suite':raise AccessError('UNKNOWN_JOB_KIND',400)
        if cancel_event is not None and cancel_event.is_set():raise AccessError('RUNNER_EXECUTION_CANCELLED',409)
        run_ids=None
        if execution_binding is not None:
            from agentguard.core.manifest import digest
            b=execution_binding['value']
            if b['spec_hash']!=digest(spec) or [(p['id'],p['revision'],p['fingerprint']) for p in b['cases']]!=[(p['id'],p['revision'],p['fingerprint']) for p in snapshot.cases]:raise AccessError('RECOVERY_BINDING_CHANGED',409)
            run_ids={p['id']:p['run_id'] for p in b['cases']}
        execution=SuiteRunner().run(repository,snapshot,base_dir=root,cancel_event=cancel_event,**({'run_ids':run_ids} if run_ids is not None else {}),**({'expected_source_digest':connection['artifact_digest'],'expected_workspace_id':selected_workspace_id} if connection['runtime']['agent']['transport']=='python' else {}))
        return dict(execution=execution.model_dump(mode='json'))


class PrivateRunner:
    def __init__(self,client,*,source_root,cache_root,allow_external=False,allow_live_models=False,recovery_policy=None,inspect_sources=False,discover_sources=False,discover_topology=False):
        from agentguard.management.delivery import RecoveryPolicy
        if recovery_policy is not None and not isinstance(recovery_policy,RecoveryPolicy):raise ValueError('Explicit recovery policy required')
        self.recovery_policy=recovery_policy
        if type(inspect_sources) is not bool:raise ValueError('Explicit source inspection grant required')
        if type(discover_sources) is not bool or discover_sources and not inspect_sources:raise ValueError('Discovery requires explicit source inspection grant')
        self.discover_sources=discover_sources
        if type(discover_topology) is not bool or discover_topology and not discover_sources:raise ValueError('Topology requires explicit static discovery grant')
        self.discover_topology=discover_topology
        from agentguard.management.store import identity
        self.inspect_sources=inspect_sources;self.inspection_root=Path(source_root).absolute();self.inspection_session=identity();self.inspection_supported=False;self.inspection_workspace=None
        self.client=client;self.source_root=Path(source_root).resolve(strict=True);self.cache=Path(cache_root).absolute();self.allow_external=allow_external;self.allow_live_models=allow_live_models
        from agentguard.management.cache import EvidenceCache
        self.evidence=EvidenceCache(self.cache,server=client.url,credential=client.token)

    def _cache(self,claim,result):
        self.evidence.complete(claim,result)

    def purge_cache(self):
        return self.evidence.purge()

    def run_once(self):
        with self.evidence.session():
            if self.recovery_policy is not None:
                for status in self.evidence.scan():
                    if status['state']=='pending_upload':
                        from agentguard.management.delivery import deliver_pending
                        return deliver_pending(self.evidence,self.client,status['project'],status['job'],policy=self.recovery_policy)
            return self._run_once()

    def _run_once(self):
        self.purge_cache();self.evidence.ensure_ready()
        if self.inspect_sources:
            result=self._inspect_once()
            if result is not None:return result
        claim=self.client.request('/api/runner/claim',dict(source_workspace_id=self.inspection_workspace,source_protocol=1) if self.inspection_supported else {})
        if claim is None:return None
        cancel=threading.Event();stop=threading.Event();deadline=time.monotonic()+claim['max_seconds']
        def denied():
            # Local operational summary, never a forged server completion/cleanup receipt.
            return dict(id=claim['id'],project=claim['project'],state='error',gate_decision='BLOCK',cleanup_status='unverified',authorizes_release=False,assurance='runner pre-execution fence denied; consult server job')
        def permitted(reply):
            return isinstance(reply,dict) and reply.get('cancel') is False and type(reply.get('lease_seconds')) is int and 0<reply['lease_seconds']<=30
        # Existing heartbeat is the start fence; a background thread is not an ACK.
        try:
            if not permitted(self.client.request('/api/runner/heartbeat',dict(job_id=claim['id'],lease=claim['lease']))):return denied()
        except Exception:return denied()
        def heartbeat():
            while not stop.wait(2):
                if time.monotonic()>=deadline:cancel.set();return
                try:
                    result=self.client.request('/api/runner/heartbeat',dict(job_id=claim['id'],lease=claim['lease']))
                    if not permitted(result):cancel.set();return
                except Exception:cancel.set();return
        thread=threading.Thread(target=heartbeat,daemon=True);thread.start()
        try:
            if cancel.is_set() or time.monotonic()>=deadline:return denied()
            self.evidence.begin(claim)
            if cancel.is_set() or time.monotonic()>=deadline:return denied()
            try:result=execute_spec(claim['spec'],self.source_root,cancel_event=cancel,allow_external=self.allow_external,allow_live_models=self.allow_live_models,**({'execution_binding':claim['recovery_binding']} if 'recovery_binding' in claim else {}))
            except AccessError as error:
                result=dict(failure=error.code if error.code in {'SOURCE_VERSION_MISMATCH','RUNNER_EXTERNAL_GRANT_REQUIRED'} else 'RUNNER_EXECUTION_ERROR')
            except Exception:result=dict(failure='RUNNER_EXECUTION_ERROR')
            self._cache(claim,result)
            if claim.get('recovery_binding') is not None and 'execution' in result:
                try:
                    self.client.request('/api/runner/recovery-evidence',dict(job_id=claim['id'],lease=claim['lease'],evidence=self.evidence.recovery_evidence(claim['project'],claim['id'])))
                except AccessError:
                    # One evidence registration attempt; normal finish remains
                    # available. Missing registration cannot authorize recovery.
                    pass
            if self.recovery_policy is not None:
                from agentguard.management.delivery import deliver_pending
                return deliver_pending(self.evidence,self.client,claim['project'],claim['id'],policy=self.recovery_policy)
            reply=self.client.request('/api/runner/finish',dict(job_id=claim['id'],lease=claim['lease'],report=result))
            self.evidence.acknowledge(claim,result,reply)
            return reply
        finally:stop.set();thread.join(timeout=12)

    def _inspect_once(self):
        from agentguard.execution.source_inspection import workspace_identity,bounded_inspect_source,SourceInspectionError
        workspace=workspace_identity(self.inspection_root)
        try:
            self.client.request('/api/runner/source-capabilities',dict(workspace_id=workspace,session=self.inspection_session))
        except AccessError as error:
            if error.status==404:self.inspection_supported=False;return None
            raise
        self.inspection_workspace=workspace;self.inspection_supported=True
        claim=self.client.request('/api/runner/source-inspection/claim',dict(workspace_id=workspace,session=self.inspection_session))
        if claim is None:return self._discover_once(workspace) if self.discover_sources else None
        error_code=None;result=None
        try:
            if claim['workspace_id']!=workspace or claim['session']!=self.inspection_session:raise SourceInspectionError('SOURCE_UNSAFE')
            result=bounded_inspect_source(self.inspection_root,claim['runtime'],budget_seconds=claim['budget_seconds'])
            if workspace_identity(self.inspection_root)!=workspace:raise SourceInspectionError('SOURCE_CHANGED')
            result.update(inspection_id=claim['id'],source_draft=claim['source_draft'],scope_fingerprint=claim['scope_fingerprint'],workspace_id=workspace,session=self.inspection_session)
        except SourceInspectionError as error:
            error_code=str(error) if str(error) in {'SOURCE_UNSAFE','SOURCE_CHANGED','INSPECTION_BUDGET','INSPECTION_CANCELLED'} else 'INSPECTION_FAILED'
        except Exception:error_code='INSPECTION_FAILED'
        reply=self.client.request('/api/runner/source-inspection/finish',dict(inspection_id=claim['id'],lease=claim['lease'],result=result if error_code is None else None,error_code=error_code))
        return dict(kind='source_inspection',id=claim['id'],state=reply['state'],agent_invoked=False,behavioral_evidence=False,authorizes_release=False)

    def _discover_once(self,workspace):
        from agentguard.discovery.producer import inspect_claim
        from agentguard.discovery.static_python import StaticLimitError
        try:
            adapters=[dict(id='agentguard.static_python',version='1.0.0')]
            if self.discover_topology:adapters.append(dict(id='agentguard.python_topology',version='1.0.0'))
            self.client.request('/api/runner/discovery-capabilities',dict(workspace_id=workspace,session=self.inspection_session,adapters=adapters))
        except AccessError as error:
            if error.status==404:return None
            raise
        claim=self.client.request('/api/runner/discovery/claim',dict(workspace_id=workspace,session=self.inspection_session))
        if claim is None:return None
        result=None;code=None
        try:
            if claim['binding']['workspace_id']!=workspace or claim['binding']['session']!=self.inspection_session:raise ValueError('SOURCE_CHANGED')
            result=inspect_claim(self.inspection_root,claim)
        except StaticLimitError:code='DISCOVERY_BUDGET'
        except Exception as error:code='SOURCE_CHANGED' if str(error)=='SOURCE_CHANGED' else 'DISCOVERY_FAILED'
        reply=self.client.request('/api/runner/discovery/finish',dict(operation=claim['id'],lease=claim['lease'],result=result if code is None else None,error_code=code))
        return dict(kind='static_discovery',id=claim['id'],accepted=reply.get('accepted',False),agent_invoked=False,behavioral_evidence=False,authorizes_release=False)
