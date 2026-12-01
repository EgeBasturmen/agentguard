"""Separate single-dispatch source operations, never behavioral jobs or recovery receipts."""
import hashlib
import hmac
import json
import re
import secrets
from pydantic import BaseModel,ConfigDict,Field,model_validator
from agentguard.core.manifest import digest
from agentguard.management.objects import safe_runtime
from agentguard.management.store import AccessError,check_id,encode,token_hash
from agentguard.management.auth import ROLES

DOMAIN=b'agentguard.source-inspection.v1\0'
HASH=r'^[0-9a-f]{64}$'

def source_scope(runtime):
    value=dict(runtime);value.pop('source_inspection_version',None);return value

class FileMetadata(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    path_digest:str=Field(pattern=HASH)
    content_digest:str=Field(pattern=HASH)
    bytes:int=Field(ge=0,le=1024*1024)

class SourceManifest(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    schema_version:int=Field(ge=1,le=1)
    file_count:int=Field(ge=1,le=128)
    total_bytes:int=Field(ge=0,le=8*1024*1024)
    files:list[FileMetadata]=Field(min_length=1,max_length=128)
    @model_validator(mode='after')
    def consistent(self):
        if self.file_count!=len(self.files) or len({r.path_digest for r in self.files})!=len(self.files) or self.total_bytes!=sum(r.bytes for r in self.files):raise ValueError('SOURCE_MANIFEST_UNVERIFIED')
        return self

class InspectionResult(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    inspection_id:str=Field(pattern=r'^[0-9a-f]{32}$')
    source_draft:str=Field(pattern=r'^[0-9a-f]{32}$')
    scope_fingerprint:str=Field(pattern=HASH)
    workspace_id:str=Field(pattern=HASH)
    session:str=Field(pattern=r'^[0-9a-f]{32}$')
    artifact_digest:str=Field(pattern=HASH)
    manifest:SourceManifest

class SourceInspections:
    def source_runner_options(self,token,project):
        """Purpose-limited agent-writer view; admin runner inventory remains unchanged."""
        with self.status_db() as db:
            self._auth(db,token,project,'agent:write');result=[]
            for runner in db.execute('SELECT * FROM runners WHERE project=? ORDER BY id LIMIT 100',(project,)):
                row=self._runner_view(db,runner)
                result.append({k:row[k] for k in ['id','name','status','source_inspection'] if k in row})
            return result

    def _source_seal(self,value):return hmac.new(self.signing_key,DOMAIN+encode(value).encode(),hashlib.sha256).hexdigest()

    def _source_store(self,db,object_id,value):
        value=dict(value);value.pop('seal',None);value['seal']=self._source_seal(value)
        from agentguard.management.limits import PLANS,logical_storage
        payload=encode(value);old=db.execute('SELECT payload FROM objects WHERE id=?',(object_id,)).fetchone()
        plan=PLANS[db.execute('SELECT plan FROM projects WHERE id=?',(value['project'],)).fetchone()[0]]
        if len(payload.encode())>128*1024 or logical_storage(db,value['project'])-len(old[0].encode())+len(payload.encode())>plan['storage']:raise AccessError('STORAGE_QUOTA',409)
        db.execute('UPDATE objects SET payload=? WHERE id=?',(payload,object_id))

    def _source_object(self,db,project,object_id,kind='source_inspection'):
        row=self._object(db,project,object_id,kind);value=json.loads(row['payload']);seal=value.pop('seal',None)
        if not isinstance(seal,str) or not hmac.compare_digest(seal,self._source_seal(value)) or value.get('project')!=project:raise AccessError('SOURCE_RECORD_UNVERIFIED',409)
        return value

    def _source_actor_current(self,db,issuer,project):
        key=db.execute('SELECT * FROM keys WHERE id=?',(issuer,)).fetchone()
        if key is None or key['revoked'] or key['expires']<=self.clock() or 'agent:write' not in json.loads(key['scopes']):return False
        try:return 'agent:write' in ROLES.get(self._current_role(db,key,project),())
        except AccessError:return False

    def _source_cap(self,db,runner):
        row=db.execute("SELECT id FROM objects WHERE project=? AND kind='source_capabilities' AND id=?",(runner['project'],runner['id'])).fetchone()
        return None if row is None else self._source_object(db,runner['project'],row['id'],'source_capabilities')

    def source_capabilities(self,token,*,workspace_id,session):
        if not isinstance(workspace_id,str) or not re.fullmatch(HASH,workspace_id):raise AccessError('SOURCE_SCOPE_INVALID',400)
        check_id(session)
        with self.db() as db:
            runner=self._runner(db,token)
            value=dict(project=runner['project'],runner_id=runner['id'],workspace_id=workspace_id,session=session,
                protocol=1,profiles=['python'],algorithm='agentguard.python-source.v1')
            if not db.execute('SELECT 1 FROM objects WHERE id=?',(runner['id'],)).fetchone():
                from agentguard.management.limits import PLANS
                plan=PLANS[db.execute('SELECT plan FROM projects WHERE id=?',(runner['project'],)).fetchone()[0]]
                if db.execute('SELECT count(*) FROM objects WHERE project=?',(runner['project'],)).fetchone()[0]>=plan['objects']:raise AccessError('STORAGE_QUOTA',409)
                db.execute('INSERT INTO objects VALUES(?,?,?,?,?)',(runner['id'],runner['project'],'source_capabilities','{}',self.clock()))
            else:self._source_object(db,runner['project'],runner['id'],'source_capabilities')
            self._source_store(db,runner['id'],value)
            return dict(enabled=True,protocol=1,workspace_id=workspace_id,session=session,agent_invoked=False,authorizes_release=False)

    def _source_available(self,db,runner):
        status=self._runner_view(db,runner)['status']
        if status['authorization']!='authorized' or status['connection']!='recent_contact' or status['recovery_required'] or status['execution']!='idle':raise AccessError('SOURCE_RUNNER_NOT_READY',409)

    def _source_view(self,db,value,object_id):
        state=value['state']
        runner=db.execute('SELECT * FROM runners WHERE id=? AND project=?',(value['runner_id'],value['project'])).fetchone()
        authorized=runner is not None and not runner['revoked'] and self._issuer_admin(db,runner['issuer'],runner['project']) and self._source_actor_current(db,value['issuer'],value['project'])
        cap=self._source_cap(db,runner) if runner is not None else None
        if not authorized or not cap or (state!='registered' and cap['session']!=value['session']) or cap['workspace_id']!=value['workspace_id']:state='invalidated'
        elif state in {'queued','inspecting','completed'} and self.clock()>=value['expires']:state='expired'
        return dict(id=object_id,request_key=value['request_key'],source_draft=value['source_draft'],project=value['project'],runner_id=value['runner_id'],
            scope_fingerprint=value['scope_fingerprint'],workspace_id=value['workspace_id'],state=state,
            result=value.get('result') if state in {'completed','registered'} else None,error_code=value.get('error_code'),
            connection_id=value.get('connection_id'),schema_version=1,agent_invoked=False,behavioral_evidence=False,authorizes_release=False,
            assurance='Authenticated customer runner report; not independent remote attestation.')

    def request_source_inspection(self,token,project,*,runner_id,runtime,source_draft,request_key):
        check_id(runner_id);check_id(source_draft);check_id(request_key)
        value=source_scope(safe_runtime(runtime,allow_live_models=True).model_dump(mode='json'))
        if value['agent']['transport']!='python':raise AccessError('SOURCE_PROFILE_MANUAL',400)
        fingerprint=digest(value)
        with self.db() as db:
            actor=self._auth(db,token,project,'agent:write')
            for row in db.execute("SELECT id,payload,created FROM objects WHERE project=? AND kind='source_inspection'",(project,)):
                old=self._source_object(db,project,row['id'])
                if old['request_key']==request_key:
                    if (old['runner_id'],old['source_draft'],old['scope_fingerprint'],old['issuer'])!=(runner_id,source_draft,fingerprint,actor['id']):raise AccessError('SOURCE_REQUEST_CONFLICT',409)
                    return self._source_view(db,old,row['id'])
            runner=db.execute('SELECT * FROM runners WHERE id=? AND project=?',(runner_id,project)).fetchone()
            if runner is None:raise AccessError('NOT_FOUND',404)
            self._source_available(db,runner);cap=self._source_cap(db,runner)
            if not cap:raise AccessError('SOURCE_INSPECTION_UNSUPPORTED_MANUAL_REQUIRED',409)
            recent=0;active=0
            for row in db.execute("SELECT id,created FROM objects WHERE project=? AND kind='source_inspection'",(project,)):
                old=self._source_object(db,project,row['id'])
                if row['created']>self.clock()-60:recent+=1
                if old['runner_id']==runner_id and self._source_view(db,old,row['id'])['state'] in {'queued','inspecting'}:active+=1
            if active:raise AccessError('SOURCE_INSPECTION_BUSY',409)
            if recent>=4:raise AccessError('SOURCE_INSPECTION_RATE_LIMIT',429)
            stored=dict(project=project,issuer=actor['id'],runner_id=runner_id,source_draft=source_draft,request_key=request_key,
                runtime=value,scope_fingerprint=fingerprint,workspace_id=cap['workspace_id'],session=cap['session'],state='queued',expires=self.clock()+120)
            stored['seal']=self._source_seal(stored)
            result=self._put(db,project,'source_inspection',stored)
            self.event(db,actor['workspace'],project,actor['user'],'source_inspection.request',result['id'])
            stored.pop('seal');return self._source_view(db,stored,result['id'])

    def source_inspection(self,token,project,inspection_id):
        with self.status_db() as db:
            self._auth(db,token,project)
            return self._source_view(db,self._source_object(db,project,inspection_id),inspection_id)

    def cancel_source_inspection(self,token,project,inspection_id):
        with self.db() as db:
            self._auth(db,token,project,'agent:write');value=self._source_object(db,project,inspection_id)
            if value['state'] in {'queued','inspecting','completed'}:
                value['state']='cancelled';value.pop('lease_hash',None);self._source_store(db,inspection_id,value)
                workspace=db.execute('SELECT workspace FROM projects WHERE id=?',(project,)).fetchone()[0]
                self.event(db,workspace,project,value['issuer'],'source_inspection.cancel',inspection_id)
            return self._source_view(db,value,inspection_id)

    def claim_source_inspection(self,token,*,session,workspace_id):
        check_id(session)
        with self.db() as db:
            runner=self._runner(db,token);self._source_available(db,runner)
            cap=self._source_cap(db,runner)
            if not cap or (cap['session'],cap['workspace_id'])!=(session,workspace_id):raise AccessError('SOURCE_SESSION_CHANGED',409)
            for row in db.execute("SELECT id FROM objects WHERE project=? AND kind='source_inspection' ORDER BY created,id",(runner['project'],)):
                value=self._source_object(db,runner['project'],row['id'])
                if value['runner_id']!=runner['id'] or value['state']!='queued':continue
                if self._source_view(db,value,row['id'])['state']!='queued':continue
                lease=secrets.token_urlsafe(32);value.update(state='inspecting',lease_hash=token_hash(lease),expires=self.clock()+15)
                self._source_store(db,row['id'],value)
                workspace=db.execute('SELECT workspace FROM projects WHERE id=?',(runner['project'],)).fetchone()[0]
                self.event(db,workspace,runner['project'],runner['id'],'source_inspection.claim',row['id'])
                return dict(id=row['id'],project=runner['project'],lease=lease,runtime=value['runtime'],source_draft=value['source_draft'],
                    scope_fingerprint=value['scope_fingerprint'],workspace_id=workspace_id,session=session,budget_seconds=5)
            return None

    def finish_source_inspection(self,token,*,inspection_id,lease,result=None,error_code=None):
        with self.db() as db:
            runner=self._runner(db,token);value=self._source_object(db,runner['project'],inspection_id)
            if value['runner_id']!=runner['id'] or value['state']!='inspecting' or self._source_view(db,value,inspection_id)['state']!='inspecting' or not isinstance(lease,str) or not hmac.compare_digest(value.get('lease_hash',''),token_hash(lease)):
                raise AccessError('SOURCE_LEASE_UNVERIFIED',409)
            if error_code is not None:
                if result is not None or error_code not in {'SOURCE_UNSAFE','SOURCE_CHANGED','INSPECTION_BUDGET','INSPECTION_CANCELLED','INSPECTION_FAILED'}:raise AccessError('SOURCE_RESULT_UNVERIFIED',400)
                value.update(state='failed',error_code=error_code)
            else:
                report=InspectionResult.model_validate(result).model_dump(mode='json')
                if report['inspection_id']!=inspection_id or any(report[k]!=value[k] for k in ['source_draft','scope_fingerprint','workspace_id','session']):raise AccessError('SOURCE_RESULT_BINDING_CHANGED',409)
                value.update(state='completed',result=dict(artifact_digest=report['artifact_digest'],manifest=report['manifest'],manifest_digest=digest(report['manifest'])))
                # Registration is time-bounded; execution always recomputes the content pin.
                value['expires']=self.clock()+600
            value.pop('lease_hash',None);self._source_store(db,inspection_id,value)
            workspace=db.execute('SELECT workspace FROM projects WHERE id=?',(runner['project'],)).fetchone()[0]
            self.event(db,workspace,runner['project'],runner['id'],'source_inspection.'+value['state'],inspection_id)
            return self._source_view(db,value,inspection_id)

    def _source_registration(self,db,project,inspection_id,source_draft,runtime,actor):
        value=self._source_object(db,project,inspection_id);view=self._source_view(db,value,inspection_id)
        if value['issuer']!=actor['id'] or value['source_draft']!=source_draft or value['scope_fingerprint']!=digest(source_scope(runtime)):raise AccessError('SOURCE_REGISTRATION_BINDING_CHANGED',409)
        if view['state'] not in {'completed','registered'}:raise AccessError('SOURCE_REGISTRATION_UNVERIFIED',409)
        return value

    def _source_connection_current(self,db,project,connection):
        try:
            binding=connection['source_registration'];value=self._source_object(db,project,binding['inspection_id'])
            if self._source_view(db,value,binding['inspection_id'])['state']!='registered':return False
            stored=json.loads(self._object(db,project,value['connection_id'],'connection')['payload'])
            return stored==connection and connection['runtime'].get('source_inspection_version')==1 and value['scope_fingerprint']==digest(source_scope(connection['runtime'])) and value['result']['artifact_digest']==connection['artifact_digest'] and all(binding[k]==value[k] for k in ['runner_id','workspace_id','scope_fingerprint']) and binding['manifest_digest']==value['result']['manifest_digest']
        except (AccessError,ValueError,KeyError,TypeError):return False
