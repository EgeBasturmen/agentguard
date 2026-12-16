"""Bounded discovery operations, separate from behavioral jobs and approval.

Only authenticated customer-runner reports are accepted. The optional static
Python producer is separately negotiated. Immutable revisions use the existing
objects store; result parts and publication are committed in one transaction.
"""
import hashlib
import hmac
import json
import secrets
from agentguard.core.manifest import canonical_json, digest
from agentguard.discovery.models import Adapter, Binding, DiscoveryRequest, DiscoveryRevision, DiscoveryResult, Inventory, ADAPTERS, bounded_json
from agentguard.management.store import AccessError, check_id, identity, token_hash, encode
from agentguard.management.redaction import reject_credentials, redact
from agentguard.management.limits import PLANS, logical_storage

DOMAINS={kind:('agentguard.discovery.'+kind+'.v1\0').encode() for kind in ('operation','revision','part','capabilities')}
DOMAINS.update({kind:('agentguard.discovery.'+kind+'.v1\0').encode() for kind in ('observation','observation_part')})
MAX_OPERATIONS=100


def checked_adapters(adapters):
    if not isinstance(adapters,list) or not 1<=len(adapters)<=16:raise AccessError('DISCOVERY_ADAPTER_UNSUPPORTED',400)
    rows=[Adapter.model_validate(a).model_dump() for a in adapters]
    if any(a['id']=='agentguard.python_topology' for a in rows) and not any(a['id']=='agentguard.static_python' for a in rows):raise AccessError('DISCOVERY_ADAPTER_UNSUPPORTED',400)
    if len({a['id'] for a in rows})!=len(rows) or any(ADAPTERS.get(a['id'])!=a['version'] for a in rows):raise AccessError('DISCOVERY_ADAPTER_UNSUPPORTED',400)
    return sorted(rows,key=lambda a:a['id'])


class Discoveries:
    def _connection_discovery_rows(self, db, project, connection):
        source = json.loads(self._object(db, project, check_id(connection), 'connection')['payload'])
        rows = db.execute("SELECT id,created FROM objects WHERE project=? AND kind='discovery_operation' ORDER BY created DESC,id DESC LIMIT ?", (project, MAX_OPERATIONS+1)).fetchall()
        if len(rows) > MAX_OPERATIONS:
            raise AccessError('DISCOVERY_QUERY_LIMIT', 409)
        selected = []
        for row in rows:
            value = self._discovery_load(db, project, row['id'], 'operation')
            if value['binding']['connection'] == connection:
                selected.append((row, value))
        return source, selected

    def discovery_dashboard(self, token, project, connection, *, offset=0, limit=20):
        """Bounded readonly index; immutable inventory remains the authority.

        A missing producer profile is unknown, never evidence of zero tools.
        No private report, lease, config, source text or symbol is projected.
        """
        if type(offset) is not int or not 0 <= offset <= 100 or type(limit) is not int or not 1 <= limit <= 50:
            raise AccessError('DISCOVERY_INVALID_PAGE', 400)
        with self.status_db() as db:
            self._auth(db, token, project)
            source, rows = self._connection_discovery_rows(db, project, connection)
            operations, revisions = [], []
            for row, operation in rows:
                view = dict(self._discovery_view(db, row['id'], operation), created=row['created'])
                operations.append(view)
                if not operation.get('revision'):
                    continue
                value, inventory = self._discovery_read_inventory(db, project, operation['revision'])
                if value['operation'] != row['id'] or digest(value['binding']) != digest(operation['binding']) or value['content_digest'] != operation.get('content_digest'):
                    raise AccessError('DISCOVERY_REVISION_UNVERIFIED', 409)
                revisions.append(dict(id=operation['revision'], operation=row['id'], created=row['created'], validity=view['validity'],
                    source_fingerprint=inventory.source_fingerprint, manifest_digest=inventory.manifest_digest,
                    content_digest=value['content_digest'], adapters=[a.model_dump() for a in inventory.adapters]))
            current = [r for r in revisions if r['validity'] == 'current' and r['source_fingerprint'] == source['artifact_digest']]
            automatic = current[0]['id'] if len(current) == 1 and not any(r['validity'] == 'unknown' for r in revisions) else None
            result = dict(schema_version=1, project=project, connection=connection, source_fingerprint=source['artifact_digest'],
                operations=operations[offset:offset+limit], total=len(operations), offset=offset, limit=limit,
                has_more=offset+limit<len(operations), revisions=revisions, automatic_revision=automatic,
                coverage_complete=False, behavioral_evidence=False, agent_invoked=False, authorizes_release=False)
            fields=json.loads(db.execute('SELECT redact FROM projects WHERE id=?', (project,)).fetchone()[0])
            if digest(redact(result, fields)) != digest(result):
                raise AccessError('DISCOVERY_POLICY_WITHHELD', 409)
            return result

    def _discovery_seal(self,kind,value):
        return hmac.new(self.signing_key,DOMAINS[kind]+canonical_json(value).encode(),hashlib.sha256).hexdigest()

    def _discovery_put(self,db,project,kind,value):
        # Reserve the exact final metadata size through the existing quota path;
        # bind the generated object identity before this transaction can commit.
        record=dict(value,project=project,record_id='0'*32,seal='0'*64)
        object_id=self._put(db,project,'discovery_'+kind,record)['id']
        record.pop('seal');record['record_id']=object_id
        record['seal']=self._discovery_seal(kind,record)
        db.execute('UPDATE objects SET payload=? WHERE id=?',(encode(record),object_id))
        return object_id

    def _discovery_load(self,db,project,object_id,kind):
        row=self._object(db,project,object_id,'discovery_'+kind)
        value=json.loads(row['payload']);seal=value.pop('seal',None)
        if value.get('project')!=project or value.get('record_id')!=object_id or not isinstance(seal,str) or not hmac.compare_digest(seal,self._discovery_seal(kind,value)):
            raise AccessError('DISCOVERY_RECORD_UNVERIFIED',409)
        return value

    def _discovery_update(self,db,object_id,value):
        # Immutable revisions/parts have no update path.
        self._object(db,value['project'],object_id,'discovery_operation')
        if value.get('record_id')!=object_id:raise AccessError('DISCOVERY_RECORD_UNVERIFIED',409)
        record=dict(value);record['seal']=self._discovery_seal('operation',record);payload=encode(record)
        plan=PLANS[db.execute('SELECT plan FROM projects WHERE id=?',(value['project'],)).fetchone()[0]]
        old=db.execute('SELECT payload FROM objects WHERE id=?',(object_id,)).fetchone()[0]
        if len(payload.encode())>128*1024 or logical_storage(db,value['project'])-len(old.encode())+len(payload.encode())>plan['storage']:raise AccessError('STORAGE_QUOTA',409)
        reject_credentials(record)
        db.execute('UPDATE objects SET payload=? WHERE id=?',(payload,object_id))

    def _discovery_cap(self,db,runner):
        rows=db.execute("SELECT id FROM objects WHERE project=? AND kind='discovery_capabilities' ORDER BY created DESC,id DESC LIMIT 101",(runner['project'],)).fetchall()
        if len(rows)>100:raise AccessError('DISCOVERY_QUERY_LIMIT',409)
        for row in rows:
            cap=self._discovery_load(db,runner['project'],row['id'],'capabilities')
            if cap['runner_id']==runner['id']:return cap
        return None

    def discovery_capabilities(self,token,*,workspace_id,session,adapters):
        check_id(session)
        adapters=checked_adapters(adapters)
        with self.db() as db:
            runner=self._runner(db,token);source=self._source_cap(db,runner)
            if not source or (source['workspace_id'],source['session'])!=(workspace_id,session):raise AccessError('DISCOVERY_SESSION_UNVERIFIED',409)
            cap=dict(runner_id=runner['id'],workspace_id=workspace_id,session=session,adapters=adapters,protocol=1)
            # One bounded mutable advertisement per runner; repeated negotiation
            # returns the same object. Session change is separately fenced below.
            old=self._discovery_cap(db,runner)
            available=any(a['id']=='agentguard.static_python' for a in adapters)
            if old and all(old[k]==v for k,v in cap.items()):return dict(enabled=True,protocol=1,producer_available=available)
            if old:
                rows=db.execute("SELECT id FROM objects WHERE project=? AND kind='discovery_capabilities'",(runner['project'],)).fetchall()
                for row in rows:
                    previous=self._discovery_load(db,runner['project'],row['id'],'capabilities')
                    if previous['runner_id']==runner['id']:
                        record=dict(cap,project=runner['project'],record_id=row['id']);record['seal']=self._discovery_seal('capabilities',record)
                        # Fixed-size capability fields replace only the runner's
                        # advertisement; immutable revisions are never updated.
                        payload=encode(record)
                        old_payload=db.execute('SELECT payload FROM objects WHERE id=?',(row['id'],)).fetchone()[0]
                        plan=PLANS[db.execute('SELECT plan FROM projects WHERE id=?',(runner['project'],)).fetchone()[0]]
                        if len(payload.encode())>128*1024 or logical_storage(db,runner['project'])-len(old_payload.encode())+len(payload.encode())>plan['storage']:raise AccessError('STORAGE_QUOTA',409)
                        db.execute('UPDATE objects SET payload=? WHERE id=?',(payload,row['id']))
                        return dict(enabled=True,protocol=1,producer_available=available)
            self._discovery_put(db,runner['project'],'capabilities',cap)
            return dict(enabled=True,protocol=1,producer_available=available)

    def _discovery_binding_current(self,db,value):
        b=value['binding'];project=b['project']
        if not self._source_actor_current(db,value['issuer'],project):return 'invalidated'
        runner=db.execute('SELECT * FROM runners WHERE id=? AND project=?',(b['runner_id'],project)).fetchone()
        if runner is None or runner['revoked'] or not self._issuer_admin(db,runner['issuer'],project):return 'invalidated'
        cap=self._source_cap(db,runner)
        advertised=self._discovery_cap(db,runner)
        if not cap or not advertised or any(cap[k]!=b[k] or advertised[k]!=b[k] for k in ('workspace_id','session')) or advertised['adapters']!=b['adapters']:return 'invalidated'
        try:
            connection=json.loads(self._object(db,project,b['connection'],'connection')['payload'])
            if digest(connection)!=b['connection_fingerprint'] or connection['artifact_digest']!=b['source_fingerprint']:return 'stale'
            if not self._source_connection_current(db,project,connection):return 'stale'
            registration=connection.get('source_registration',{})
            if registration.get('manifest_digest')!=b['manifest_digest'] or registration.get('inspection_id')!=b['source_inspection']:return 'stale'
        except (AccessError,ValueError,KeyError,TypeError):return 'unknown'
        return 'current'

    def _discovery_view(self,db,operation,value):
        validity=self._discovery_binding_current(db,value)
        state=value['state']
        if state in {'queued','inspecting'} and self.clock()>=value['expires']:state='expired'
        return dict(id=operation,state=state,validity=validity,revision=value.get('revision'),error_code=value.get('error_code'),
            connection=value['binding']['connection'],schema_version=1,coverage_complete=False,
            agent_invoked=False,behavioral_evidence=False,authorizes_release=False,
            assurance='Authenticated customer runner metadata; not independent remote attestation.')

    def request_discovery(self,token,project,*,connection,runner_id,request_key,config=None):
        check_id(connection);check_id(runner_id);check_id(request_key)
        config={} if config is None else config
        if not isinstance(config,dict):raise AccessError('DISCOVERY_CONFIG_INVALID',400)
        bounded_json(config,8192);reject_credentials(config)
        DiscoveryRequest(connection=connection,runner_id=runner_id,request_key=request_key,config=config)
        # Core has no parser options yet. Arbitrary knobs may be recorded but do
        # not enable network, execution, imports or wider filesystem scope.
        with self.db() as db:
            actor=self._auth(db,token,project,'agent:write')
            rows=db.execute("SELECT id,created FROM objects WHERE project=? AND kind='discovery_operation' ORDER BY created,id LIMIT ?",(project,MAX_OPERATIONS+1)).fetchall()
            if len(rows)>MAX_OPERATIONS:raise AccessError('DISCOVERY_QUERY_LIMIT',409)
            request_digest=digest(dict(connection=connection,runner_id=runner_id,config=config))
            for row in rows:
                old=self._discovery_load(db,project,row['id'],'operation')
                if old['request_key']==request_key and old['issuer']==actor['id']:
                    if old['request_digest']!=request_digest:raise AccessError('DISCOVERY_REQUEST_CONFLICT',409)
                    return self._discovery_view(db,row['id'],old)
            runner=db.execute('SELECT * FROM runners WHERE id=? AND project=?',(runner_id,project)).fetchone()
            if runner is None:raise AccessError('NOT_FOUND',404)
            self._source_available(db,runner);cap=self._discovery_cap(db,runner);source_cap=self._source_cap(db,runner)
            if not cap or not source_cap or any(cap[k]!=source_cap[k] for k in ('workspace_id','session')):raise AccessError('DISCOVERY_UNSUPPORTED_RUNNER',409)
            source=json.loads(self._object(db,project,connection,'connection')['payload'])
            registration=source.get('source_registration')
            if not registration or registration['runner_id']!=runner_id or not self._source_connection_current(db,project,source):raise AccessError('DISCOVERY_SOURCE_REGISTRATION_REQUIRED',409)
            for row in rows:
                old=self._discovery_load(db,project,row['id'],'operation')
                if old['binding']['runner_id']==runner_id and self._discovery_view(db,row['id'],old)['state'] in {'queued','inspecting'}:raise AccessError('DISCOVERY_BUSY',409)
            if len(rows)>=MAX_OPERATIONS:raise AccessError('DISCOVERY_RETENTION_QUOTA_OPERATOR_REQUIRED',409)
            if sum(row['created']>self.clock()-60 for row in rows)>=4:raise AccessError('DISCOVERY_RATE_LIMIT',429)
            scope=digest(dict(runtime=source['runtime'],manifest=registration['manifest_digest'],config=config,adapters=cap['adapters']))
            binding=Binding(project=project,connection=connection,connection_fingerprint=digest(source),source_fingerprint=source['artifact_digest'],
                manifest_digest=registration['manifest_digest'],source_inspection=registration['inspection_id'],runner_id=runner_id,
                workspace_id=cap['workspace_id'],session=cap['session'],request=identity(),scope_digest=scope,adapters=cap['adapters']).model_dump(mode='json')
            value=dict(issuer=actor['id'],request_key=request_key,request_digest=request_digest,binding=binding,config=config,state='queued',expires=self.clock()+120)
            object_id=self._discovery_put(db,project,'operation',value)
            self.event(db,actor['workspace'],project,actor['user'],'discovery.request',object_id)
            return self._discovery_view(db,object_id,self._discovery_load(db,project,object_id,'operation'))

    def discovery_operation(self,token,project,operation):
        with self.status_db() as db:
            self._auth(db,token,project)
            return self._discovery_view(db,operation,self._discovery_load(db,project,operation,'operation'))

    def discovery_operations(self,token,project,*,offset=0,limit=50):
        if type(offset) is not int or not 0<=offset<=100 or type(limit) is not int or not 1<=limit<=100:raise AccessError('DISCOVERY_INVALID_PAGE',400)
        with self.status_db() as db:
            self._auth(db,token,project)
            rows=db.execute("SELECT id FROM objects WHERE project=? AND kind='discovery_operation' ORDER BY created,id LIMIT ? OFFSET ?",(project,limit+1,offset)).fetchall()
            return dict(items=[self._discovery_view(db,r['id'],self._discovery_load(db,project,r['id'],'operation')) for r in rows[:limit]],has_more=len(rows)>limit)

    def cancel_discovery(self,token,project,operation):
        with self.db() as db:
            actor=self._auth(db,token,project,'agent:write');value=self._discovery_load(db,project,operation,'operation')
            if self._discovery_view(db,operation,value)['state'] in {'queued','inspecting'}:
                value['state']='cancelled';value.pop('lease_hash',None);self._discovery_update(db,operation,value)
                self.event(db,actor['workspace'],project,actor['user'],'discovery.cancelled',operation)
            return self._discovery_view(db,operation,value)

    def claim_discovery(self,token,*,workspace_id,session):
        check_id(session)
        with self.db() as db:
            runner=self._runner(db,token);self._source_available(db,runner);cap=self._discovery_cap(db,runner);source=self._source_cap(db,runner)
            if not cap or not source or any(c[k]!=v for c in (cap,source) for k,v in [('workspace_id',workspace_id),('session',session)]):raise AccessError('DISCOVERY_SESSION_UNVERIFIED',409)
            rows=db.execute("SELECT id FROM objects WHERE project=? AND kind='discovery_operation' ORDER BY created,id LIMIT ?",(runner['project'],MAX_OPERATIONS+1)).fetchall()
            if len(rows)>MAX_OPERATIONS:raise AccessError('DISCOVERY_QUERY_LIMIT',409)
            for row in rows:
                value=self._discovery_load(db,runner['project'],row['id'],'operation')
                view=self._discovery_view(db,row['id'],value)
                if value['binding']['runner_id']!=runner['id'] or view['state']!='queued' or view['validity']!='current':continue
                lease=secrets.token_urlsafe(32);value.update(state='inspecting',expires=self.clock()+15,lease_hash=token_hash(lease))
                self._discovery_update(db,row['id'],value)
                self._discovery_event(db,runner,'discovery.claim',row['id'])
                claim=dict(id=row['id'],lease=lease,binding=value['binding'],config=value['config'],budget_seconds=5,parser_budget_seconds=5)
                if any(a['id']=='agentguard.static_python' for a in value['binding']['adapters']):
                    connection=json.loads(self._object(db,runner['project'],value['binding']['connection'],'connection')['payload'])
                    claim['runtime']=connection['runtime']
                return claim
            return None

    def _discovery_event(self,db,runner,action,object_id):
        workspace=db.execute('SELECT workspace FROM projects WHERE id=?',(runner['project'],)).fetchone()[0]
        self.event(db,workspace,runner['project'],runner['id'],action,object_id)

    def finish_discovery(self,token,*,operation,lease,result=None,error_code=None):
        # Parse outside the write lock. Recheck all mutable bindings inside it.
        report=DiscoveryResult.model_validate(result) if result is not None else None
        if report is not None:reject_credentials(report.model_dump(mode='json'))
        canonical_payload=canonical_json(report.inventory.canonical()) if report is not None else None
        with self.db() as db:
            runner=self._runner(db,token);value=self._discovery_load(db,runner['project'],operation,'operation')
            if value['binding']['runner_id']!=runner['id'] or not isinstance(lease,str) or not hmac.compare_digest(value.get('lease_hash',''),token_hash(lease)):
                raise AccessError('DISCOVERY_LEASE_UNVERIFIED',409)
            if self._discovery_binding_current(db,value)!='current':raise AccessError('DISCOVERY_BINDING_CHANGED',409)
            if report is not None and report.binding.model_dump(mode='json')!=value['binding']:raise AccessError('DISCOVERY_BINDING_CHANGED',409)
            if canonical_payload is not None and lease in canonical_payload:raise AccessError('DISCOVERY_SENSITIVE_CONTENT_REJECTED',400)
            if report is not None:
                inv=report.inventory
                if any(a.id=='agentguard.static_python' for a in inv.adapters) and any(a.kind=='instance' for a in inv.agents):raise AccessError('DISCOVERY_AUTHORITY_UNSUPPORTED',400)
                if digest(inv.config)!=digest(value['config']):raise AccessError('DISCOVERY_CONFIG_CHANGED',409)
                if any(e.authority!='customer_reported' or e.origin not in {'declared','static','contract'} for e in inv.evidence) or any(f.verification not in {'unverified','structurally_validated','conflicting'} or f.authority!='customer_reported' or f.origin not in {'declared','static','contract'} for f in inv.findings):raise AccessError('DISCOVERY_AUTHORITY_UNSUPPORTED',400)
                if any(c.dimension in {'enforced_permission','observed_behavior'} for c in inv.capabilities) or any(e.status=='observed' for e in inv.edges):raise AccessError('DISCOVERY_AUTHORITY_UNSUPPORTED',400)
                source=self._source_object(db,runner['project'],value['binding']['source_inspection'])
                file_ids={f['path_digest'] for f in source['result']['manifest']['files']}
                if any(e.observation_id is not None or e.file_digest is not None and e.file_digest not in file_ids for e in inv.evidence):raise AccessError('DISCOVERY_EVIDENCE_BINDING_CHANGED',409)
            if value['state']=='completed':
                if report is None or error_code is not None or report.inventory.content_digest()!=value['content_digest']:raise AccessError('DISCOVERY_FINISH_CONFLICT',409)
                # Historical receipt only; never create a second revision/audit.
                self._discovery_read_inventory(db,runner['project'],value['revision'])
                return value['receipt']
            if value['state']!='inspecting' or self.clock()>=value['expires']:raise AccessError('DISCOVERY_LEASE_EXPIRED_OR_CANCELLED',409)
            if error_code is not None:
                if report is not None or error_code not in {'DISCOVERY_FAILED','DISCOVERY_BUDGET','SOURCE_CHANGED','DISCOVERY_CANCELLED'}:raise AccessError('DISCOVERY_RESULT_INVALID',400)
                value.update(state='failed',error_code=error_code);value.pop('lease_hash',None)
                self._discovery_update(db,operation,value);self._discovery_event(db,runner,'discovery.failed',operation)
                return self._discovery_view(db,operation,value)
            if report is None:raise AccessError('DISCOVERY_RESULT_REQUIRED',400)
            payload=canonical_payload;parts=[]
            for index,start in enumerate(range(0,len(payload),16000)):
                parts.append(self._discovery_put(db,runner['project'],'part',dict(operation=operation,binding_digest=digest(value['binding']),index=index,data=payload[start:start+16000])))
            content_digest=report.inventory.content_digest()
            revision=self._discovery_put(db,runner['project'],'revision',dict(operation=operation,binding=value['binding'],content_digest=content_digest,parts=parts,schema_version=1))
            receipt=dict(operation=operation,revision=revision,content_digest=content_digest,accepted=True,behavioral_evidence=False,authorizes_release=False)
            value.update(state='completed',revision=revision,content_digest=content_digest,receipt=receipt)
            self._discovery_update(db,operation,value);self._discovery_event(db,runner,'discovery.completed',operation)
            return receipt

    def _discovery_read_inventory(self,db,project,revision):
        value=DiscoveryRevision.model_validate(self._discovery_load(db,project,revision,'revision')).model_dump(mode='json');chunks=[]
        if not 1<=len(value['parts'])<=17 or len(set(value['parts']))!=len(value['parts']):raise AccessError('DISCOVERY_REVISION_UNVERIFIED',409)
        for index,part in enumerate(value['parts']):
            row=self._discovery_load(db,project,part,'part')
            if row['operation']!=value['operation'] or row['index']!=index or row['binding_digest']!=digest(value['binding']) or len(row['data'])>16000:raise AccessError('DISCOVERY_REVISION_UNVERIFIED',409)
            chunks.append(row['data'])
        inventory=Inventory.model_validate_json(''.join(chunks))
        DiscoveryResult(binding=value['binding'],inventory=inventory)
        if inventory.content_digest()!=value['content_digest']:raise AccessError('DISCOVERY_REVISION_UNVERIFIED',409)
        return value,inventory

    def discovery_revision(self,token,project,revision):
        with self.status_db() as db:
            self._auth(db,token,project)
            value,inventory=self._discovery_read_inventory(db,project,revision)
            operation=self._discovery_load(db,project,value['operation'],'operation')
            if operation.get('revision')!=revision or operation['binding']!=value['binding'] or operation.get('content_digest')!=value['content_digest']:raise AccessError('DISCOVERY_REVISION_UNVERIFIED',409)
            return redact(dict(id=revision,binding=value['binding'],inventory=inventory.canonical(),content_digest=value['content_digest'],
                validity=self._discovery_binding_current(db,operation),coverage_complete=False,behavioral_evidence=False,
                authorizes_release=False,assurance='Customer runner metadata; hashes/HMAC are not independent remote attestation.'))
