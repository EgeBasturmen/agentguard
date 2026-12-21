"""Immutable metadata over retained job evidence; never enqueue or execute.

Private canonical evidence is transient input, not another report store.
"""
import hmac
import json
from agentguard.core.manifest import digest,canonical_json
from agentguard.discovery.models import Inventory,bounded_json
from agentguard.discovery.runtime import project_inventory
from agentguard.management.store import AccessError,check_id,identity,encode
from agentguard.management.operator_recovery import verify,record,INTENT,EVIDENCE
from agentguard.management.redaction import redact


class RuntimeObservations:
    def runtime_observation_jobs(self, token, project, connection, *, offset=0, limit=20):
        if type(offset) is not int or not 0<=offset<=10000 or type(limit) is not int or not 1<=limit<=50:
            raise AccessError('OBSERVATION_INVALID_QUERY',400)
        with self.status_db() as db:
            self._auth(db,token,project,'artifact:read');self._auth(db,token,project,'project:read')
            self._object(db,project,check_id(connection),'connection')
            rows=db.execute("SELECT id,created FROM jobs WHERE project=? AND state='completed' AND json_extract(spec,'$.connection_id')=? ORDER BY created DESC,id DESC LIMIT ? OFFSET ?",(project,connection,limit+1,offset)).fetchall()
            items=[]
            for row in rows[:limit]:
                try:
                    binding,_,_,_,_=self._observation_context(db,project,row['id'],None)
                    items.append(dict(id=row['id'],created=row['created'],eligible=True,source_fingerprint=binding['source_fingerprint']))
                except AccessError:
                    items.append(dict(id=row['id'],created=row['created'],eligible=False,reason='EVIDENCE_OR_AUTHORITY_UNAVAILABLE'))
            result=dict(schema_version=1,project=project,connection=connection,items=items,has_more=len(rows)>limit,offset=offset,limit=limit,agent_invoked=False,authorizes_release=False)
            fields=json.loads(db.execute('SELECT redact FROM projects WHERE id=?',(project,)).fetchone()[0])
            if digest(redact(result,fields))!=digest(result):raise AccessError('OBSERVATION_POLICY_WITHHELD',409)
            return result

    def runtime_observation_options(self, token, project, job_id):
        """Only custody-verified compatible revisions; no report transfer.

        This is a readonly convenience, not an admission or execution endpoint.
        Publication rechecks all bindings; a selection cannot reserve authority.
        """
        with self.status_db() as db:
            self._auth(db, token, project, 'artifact:read')
            self._auth(db, token, project, 'project:read')
            binding, _, _, _, _ = self._observation_context(db, project, job_id, None)
            _, rows = self._connection_discovery_rows(db, project, binding['connection'])
            candidates=[];uncertain=False
            for row, operation in rows:
                state=self._discovery_binding_current(db, operation)
                if operation.get('revision') and state=='unknown':uncertain=True
                if not operation.get('revision') or state != 'current':
                    continue
                if operation['binding']['source_fingerprint'] != binding['source_fingerprint']:
                    continue
                selected, _, _, _, _ = self._observation_context(db, project, job_id, operation['revision'])
                candidates.append(dict(id=operation['revision'], operation=row['id'], created=row['created'],
                    source_fingerprint=selected['source_fingerprint'], manifest_digest=selected['manifest_digest']))
            result=dict(schema_version=1, project=project, connection=binding['connection'], job=job_id,
                candidates=candidates, automatic_revision=candidates[0]['id'] if len(candidates)==1 and not uncertain else None,
                agent_invoked=False, authorizes_release=False, report_required=True)
            fields=json.loads(db.execute('SELECT redact FROM projects WHERE id=?',(project,)).fetchone()[0])
            if digest(redact(result,fields))!=digest(result):raise AccessError('OBSERVATION_POLICY_WITHHELD',409)
            return result

    def _observation_context(self,db,project,job_id,static_revision,*,historical=False):
        job=db.execute('SELECT * FROM jobs WHERE id=? AND project=?',(check_id(job_id),project)).fetchone()
        if job is None:raise AccessError('NOT_FOUND',404)
        summary=self._execution_summary(db,job);spec=json.loads(job['spec'])
        if job['state']!='completed' or spec.get('kind')!='suite' or summary['evidence']['availability']!='retained' or summary['binding']!='signed_dispatch_intent':raise AccessError('OBSERVATION_RETAINED_EXECUTION_REQUIRED',409)
        if not job['seal'] or not hmac.compare_digest(job['seal'],self._seal(job)):raise AccessError('OBSERVATION_JOB_SEAL_INVALID',409)
        connection=spec.get('connection_id')
        if connection is None:raise AccessError('OBSERVATION_LEGACY_CONNECTION_UNBOUND',409)
        suite=json.loads(self._object(db,project,spec['suite_id'],'suite')['payload'])
        if suite['connection']!=connection or digest(suite['snapshot'])!=digest(spec['snapshot']):raise AccessError('OBSERVATION_SUITE_BINDING_CHANGED',409)
        current=json.loads(self._object(db,project,connection,'connection')['payload'])
        validity='current' if digest(current)==digest(spec['connection']) else 'stale'
        if validity!='current' and not historical:raise AccessError('OBSERVATION_SOURCE_STALE',409)
        runner=db.execute('SELECT * FROM runners WHERE id=? AND project=?',(job['runner'],project)).fetchone()
        if runner is None or runner['revoked'] or not self._issuer_admin(db,runner['issuer'],project):raise AccessError('OBSERVATION_RUNNER_AUTHORITY_LOST',409)
        ticket=record(db,job_id,INTENT,project);intent=verify(self,ticket,INTENT)
        if any(intent.get(k)!=v for k,v in dict(job=job_id,project=project,runner=job['runner'],spec_hash=digest(spec),lease_hash=job['lease']).items()):raise AccessError('OBSERVATION_EXECUTION_BINDING_CHANGED',409)
        if digest([[v['id'],v['revision'],v['fingerprint']] for v in intent['cases']])!=digest([[v['id'],v['revision'],v['fingerprint']] for v in spec['snapshot']['cases']]):raise AccessError('OBSERVATION_CASE_BINDING_CHANGED',409)
        runtime=[]
        rows=db.execute('SELECT reference FROM recovery_receipts WHERE job=? AND project=? AND kind=?',(job_id,project,EVIDENCE)).fetchall()
        if rows:
            if len(rows)!=1:raise AccessError('OBSERVATION_RUNTIME_BINDING_CONFLICT',409)
            r=verify(self,json.loads(rows[0][0]),EVIDENCE)
            if digest(r['binding'])!=digest(intent) or r['report_hash']!=job['result_hash']:raise AccessError('OBSERVATION_RUNTIME_BINDING_CHANGED',409)
            runtime=r['runtime']
        static=None;manifest=None;static_digest=None
        if static_revision is not None:
            revision,static_model=self._discovery_read_inventory(db,project,check_id(static_revision))
            if not any(a.id=='agentguard.static_python' for a in static_model.adapters):raise AccessError('OBSERVATION_STATIC_PROFILE_UNSUPPORTED',409)
            operation=self._discovery_load(db,project,revision['operation'],'operation');binding=revision['binding']
            if binding['connection']!=connection or binding['source_fingerprint']!=spec['connection']['artifact_digest'] or operation.get('revision')!=static_revision:raise AccessError('OBSERVATION_STATIC_BINDING_CHANGED',409)
            state=self._discovery_binding_current(db,operation)
            if state!='current':
                if not historical or state!='stale':raise AccessError('OBSERVATION_STATIC_NOT_CURRENT',409)
                validity='stale'
            static=static_model.canonical();manifest=binding['manifest_digest'];static_digest=revision['content_digest']
        workspace=db.execute('SELECT workspace FROM projects WHERE id=?',(project,)).fetchone()[0]
        binding=dict(project=project,tenant=workspace,connection=connection,source_fingerprint=spec['connection']['artifact_digest'],manifest_digest=manifest,
            runner=job['runner'],job=job_id,suite=spec['suite_id'],suite_fingerprint=spec['snapshot']['fingerprint'],
            execution=intent['execution'],intent_digest=digest(ticket),spec_digest=digest(spec),cases=intent['cases'],report_digest=job['result_hash'],
            job_lifecycle=dict(stored_state=job['state'],cancellation_requested=bool(job['cancel'])),
            static_revision=static_revision,static_content_digest=static_digest,job_seal_digest=digest(job['seal']))
        return binding,spec,static,runtime,validity

    def create_runtime_observation(self,token,project,*,job_id,report,static_revision,request_key):
        check_id(request_key);bounded_json(report,2*1024*1024)
        with self.status_db() as db:
            actor=self._auth(db,token,project,'agent:write');self._auth(db,token,project,'artifact:read')
            binding,spec,static,runtime,_=self._observation_context(db,project,job_id,static_revision)
        if digest(report)!=binding['report_digest']:raise AccessError('OBSERVATION_CANONICAL_REPORT_REQUIRED',409)
        self._evaluate_report(spec,report)
        try:projection=project_inventory(report,binding=binding,spec=spec,static=static,runtime_pins=runtime)
        except (ValueError,KeyError,TypeError):raise AccessError('OBSERVATION_EVIDENCE_OR_LIMIT_INVALID',409) from None
        payload=canonical_json(projection);scope=digest(binding)
        with self.db() as db:
            actor=self._auth(db,token,project,'agent:write');self._auth(db,token,project,'artifact:read')
            current,_,_,_,_=self._observation_context(db,project,job_id,static_revision)
            if digest(current)!=digest(binding):raise AccessError('OBSERVATION_CONTEXT_CHANGED',409)
            rows=db.execute("SELECT id FROM objects WHERE project=? AND kind='discovery_observation' ORDER BY id LIMIT 101",(project,)).fetchall()
            if len(rows)>100:raise AccessError('OBSERVATION_QUERY_LIMIT',409)
            for row in rows:
                old=self._discovery_load(db,project,row['id'],'observation')
                if old['issuer']==actor['id'] and old['request_key']==request_key:
                    if digest(old['binding'])!=digest(binding):raise AccessError('OBSERVATION_REQUEST_REPLAY',409)
                    return dict(id=row['id'],accepted=True,duplicate=True,authorizes_release=False,agent_invoked=False)
                if digest(old['binding'])==digest(binding):
                    raise AccessError('OBSERVATION_ALREADY_RECORDED',409)
            if len(rows)>=100:raise AccessError('OBSERVATION_STORAGE_LIMIT',409)
            nonce=identity();parts=[]
            for index,start in enumerate(range(0,len(payload),16000)):
                parts.append(self._discovery_put(db,project,'observation_part',dict(observation=nonce,binding_digest=scope,index=index,data=payload[start:start+16000])))
            result=self._discovery_put(db,project,'observation',dict(schema_version=1,nonce=nonce,issuer=actor['id'],request_key=request_key,binding=binding,parts=parts,projection_digest=digest(projection)))
            self.event(db,actor['workspace'],project,actor['user'],'discovery.observation',result)
            return dict(id=result,accepted=True,duplicate=False,authorizes_release=False,agent_invoked=False)

    def runtime_observation(self,token,project,observation):
        with self.status_db() as db:
            return self._read_observation(db,token,project,observation)

    def _read_observation(self,db,token,project,observation):
        self._auth(db,token,project,'artifact:read');self._auth(db,token,project,'project:read');value=self._discovery_load(db,project,check_id(observation),'observation')
        if type(value.get('schema_version')) is not int or value['schema_version']!=1:raise AccessError('OBSERVATION_VERSION_UNSUPPORTED',409)
        if not self._source_actor_current(db,value['issuer'],project):raise AccessError('OBSERVATION_ISSUER_AUTHORITY_LOST',409)
        expected=value['binding'];binding,_,_,_,validity=self._observation_context(db,project,expected['job'],expected['static_revision'],historical=True)
        if digest(binding)!=digest(expected):raise AccessError('OBSERVATION_CONTEXT_CHANGED',409)
        if not 1<=len(value['parts'])<=17 or len(set(value['parts']))!=len(value['parts']):raise AccessError('OBSERVATION_PARTS_INVALID',409)
        chunks=[]
        for index,key in enumerate(value['parts']):
            part=self._discovery_load(db,project,key,'observation_part')
            if part['observation']!=value['nonce'] or part['binding_digest']!=digest(binding) or part['index']!=index or len(part['data'])>16000:raise AccessError('OBSERVATION_PARTS_INVALID',409)
            chunks.append(part['data'])
        projection=json.loads(''.join(chunks));bounded_json(projection)
        if type(projection.get('schema_version')) is not int or projection['schema_version']!=1:raise AccessError('OBSERVATION_VERSION_UNSUPPORTED',409)
        if set(projection)!={'schema_version','binding','inventory','cases','coverage_complete','behavioral_evidence','authorizes_release','assurance'} or any(projection[k] is not False for k in ('coverage_complete','behavioral_evidence','authorizes_release')):raise AccessError('OBSERVATION_PROJECTION_INVALID',409)
        inventory=Inventory.model_validate(projection['inventory'])
        if not any(a.id=='agentguard.runtime_observation' and a.version=='1.0.0' for a in inventory.adapters):raise AccessError('OBSERVATION_VERSION_UNSUPPORTED',409)
        if digest(projection['binding'])!=digest(binding) or digest(projection)!=value['projection_digest']:raise AccessError('OBSERVATION_PROJECTION_INVALID',409)
        view=dict(id=observation,validity=validity,**projection)
        fields=json.loads(db.execute('SELECT redact FROM projects WHERE id=?',(project,)).fetchone()[0])
        redacted=redact(view,fields)
        if digest(redacted)!=digest(view):raise AccessError('OBSERVATION_POLICY_WITHHELD',409)
        return redacted

    def runtime_observations(self,token,project,*,limit=20,offset=0,connection=None):
        if type(limit) is not int or not 1<=limit<=50 or type(offset) is not int or not 0<=offset<=100:raise AccessError('OBSERVATION_INVALID_QUERY',400)
        with self.status_db() as db:
            self._auth(db,token,project,'artifact:read');self._auth(db,token,project,'project:read')
            if connection is not None:self._object(db,project,check_id(connection),'connection')
            rows=db.execute("SELECT id,created FROM objects WHERE project=? AND kind='discovery_observation' ORDER BY created DESC,id DESC LIMIT 101",(project,)).fetchall()
            if len(rows)>100:raise AccessError('OBSERVATION_QUERY_LIMIT',409)
            items=[]
            for row in rows:
                value=self._discovery_load(db,project,row['id'],'observation')
                if connection is not None and value['binding']['connection']!=connection:continue
                items.append(dict(id=row['id'],created=row['created'],job=value['binding']['job'],connection=value['binding']['connection'],source_fingerprint=value['binding']['source_fingerprint'],static_revision=value['binding']['static_revision'],validity='not_rechecked',authorizes_release=False))
            result=dict(items=items[offset:offset+limit],has_more=offset+limit<len(items),limit=limit,offset=offset,authorizes_release=False)
            fields=json.loads(db.execute('SELECT redact FROM projects WHERE id=?',(project,)).fetchone()[0])
            if digest(redact(result,fields))!=digest(result):raise AccessError('OBSERVATION_POLICY_WITHHELD',409)
            return result
