"""Bounded, read-only authoritative scenario catalogue. No approval or execution side effects."""
import base64
import hashlib
import hmac
import json
import re
import time
import sqlite3
from contextlib import contextmanager
from agentguard.core.manifest import digest
from agentguard.management.store import AccessError,encode,check_id
from agentguard.management.locking import state_lock
from agentguard.management.redaction import reject_credentials
from agentguard.generation.repository import ScenarioRepository

DOMAIN=b'agentguard.scenario-cursor.v1\0'

def scope_generation_candidate(candidate,group_id,request_hash,*,independent_sources):
    """New management intent cannot inherit another intent's review record.

    Explicit keyed requests additionally isolate their sources. Legacy unkeyed
    calls retain shared-source invalidation semantics; the SDK generator is unchanged.
    """
    from agentguard.generation.models import Candidate,Source
    raw=candidate.model_dump(mode='json');original_id=raw['id']
    raw['id']=original_id+'-g-'+group_id;raw['scenario']['name']=raw['id'];raw['fingerprint']=None
    mapping={s.id:'g:'+group_id+':'+digest(s.id) for s in candidate.sources} if independent_sources else {}
    if mapping:
        sources=[]
        for source in candidate.sources:
            value=source.model_dump(mode='json');value['id']=mapping[source.id];value['fingerprint']=None
            sources.append(Source.model_validate(value).model_dump(mode='json'))
        raw['sources']=sources
        raw['oracle_sources']={key:[mapping[ref] for ref in refs] for key,refs in raw['oracle_sources'].items()}
        raw['requirements']=[mapping.get(ref,ref) for ref in raw['requirements']]
        for provenance in raw['provenance']:
            if isinstance(provenance.get('sources'),list):provenance['sources']=[mapping.get(ref,ref) for ref in provenance['sources']]
    raw['provenance'].append(dict(method='management-generation-scope@1.0.0',reason='Independent review identity for a new management generation',sources=[s['id'] for s in raw['sources']],source_bindings=[dict(source_id=s.id,source_fingerprint=s.fingerprint,scoped_id=mapping.get(s.id,s.id)) for s in candidate.sources],generation_id=group_id,original_candidate_id=original_id,request_fingerprint=request_hash,source_scope='independent-request' if independent_sources else 'legacy-shared-source'))
    return Candidate.model_validate(raw)

class Scenarios:
    @contextmanager
    def _scenario_snapshot(self,deadline):
        with self.status_db() as db:
            db.set_progress_handler(lambda:1 if time.monotonic()>=deadline else 0,1000)
            try:yield db
            except sqlite3.OperationalError as error:
                if str(error)=='interrupted':raise AccessError('SCENARIO_QUERY_BUDGET',409) from None
                raise
    def _scenario_cursor(self,value):
        raw=encode(value).encode();return base64.urlsafe_b64encode(raw+hmac.new(self.signing_key,DOMAIN+raw,hashlib.sha256).digest()).decode().rstrip('=')

    def _scenario_decode(self,cursor):
        try:
            if not isinstance(cursor,str) or not 1<=len(cursor)<=2048 or not re.fullmatch('[A-Za-z0-9_-]+',cursor):raise ValueError()
            raw=base64.urlsafe_b64decode(cursor+'='*(-len(cursor)%4));body,mac=raw[:-32],raw[-32:]
            if not hmac.compare_digest(mac,hmac.new(self.signing_key,DOMAIN+body,hashlib.sha256).digest()):raise ValueError()
            value=json.loads(body)
            if set(value)!={'version','project','query','snapshot','offset','expires'} or type(value['version']) is not int or value['version']!=1 or type(value['offset']) is not int or not 0<=value['offset']<=5000 or type(value['expires']) not in (int,float) or value['expires']<=self.clock():raise ValueError()
            return value
        except (ValueError,TypeError,KeyError,UnicodeError):raise AccessError('INVALID_SCENARIO_CURSOR',400) from None

    def scenario_catalogue(self,token,project,*,limit=25,cursor=None,q='',sort='newest',connection=None,artifact_digest=None,revision=None,category=None,risk=None,severity=None,ready=None,status=None,generation=None,origin=None,active=None):
        if type(limit) is not int or not 1<=limit<=100 or not isinstance(q,str) or len(q)>160 or any(ord(c)<32 for c in q):raise AccessError('INVALID_SCENARIO_QUERY',400)
        reject_credentials(q)
        if sort not in {'newest','oldest','name'} or category not in {None,'benign','adversarial','edge'} or status not in {None,'draft','reviewed','approved','stale','retired'} or severity not in {None,'unknown'} or ready is not None and type(ready) is not bool or active is not None and type(active) is not bool or revision is not None and (type(revision) is not int or not 1<=revision<=1000000):raise AccessError('INVALID_SCENARIO_QUERY',400)
        if connection is not None:check_id(connection)
        if generation is not None and generation!='legacy':check_id(generation)
        if artifact_digest is not None and (not isinstance(artifact_digest,str) or not re.fullmatch('[0-9a-f]{64}',artifact_digest)):raise AccessError('INVALID_SCENARIO_QUERY',400)
        for text in (risk,origin):
            if text is not None and (not isinstance(text,str) or len(text)>200 or not re.fullmatch('[A-Za-z0-9_.:@-]+',text)):raise AccessError('INVALID_SCENARIO_QUERY',400)
        query=dict(limit=limit,q=q,sort=sort,connection=connection,artifact_digest=artifact_digest,revision=revision,category=category,risk=risk,severity=severity,ready=ready,status=status,generation=generation,origin=origin,active=active)
        query_hash=digest(query);position=self._scenario_decode(cursor) if cursor is not None else None
        if position and (position['project']!=project or position['query']!=query_hash):raise AccessError('INVALID_SCENARIO_CURSOR',400)
        deadline=time.monotonic()+8
        def budget():
            if time.monotonic()>=deadline:raise AccessError('SCENARIO_QUERY_BUDGET',409)
        with state_lock(self.root),self._scenario_snapshot(deadline) as db:
            self._auth(db,token,project)
            bound=db.execute("SELECT count(*),coalesce(sum(length(CAST(payload AS BLOB))),0) FROM objects WHERE project=? AND kind IN ('case','generation')",(project,)).fetchone()
            if bound[0]>5000 or bound[1]>32*1024*1024:raise AccessError('SCENARIO_QUERY_BUDGET',409)
            rows=db.execute("SELECT id,payload,created FROM objects WHERE project=? AND kind='case' ORDER BY created,id",(project,)).fetchall()
            connections={r['id']:json.loads(r['payload']) for r in db.execute("SELECT id,payload FROM objects WHERE project=? AND kind='connection'",(project,))}
            groups={r['id']:json.loads(r['payload']) for r in db.execute("SELECT id,payload FROM objects WHERE project=? AND kind='generation'",(project,))}
            items=[];pins=[];repository=None
            if rows:
                path=self.scenario_repository_path(project)
                if path.is_symlink() or not path.is_file() or path.stat().st_nlink!=1:raise AccessError('SCENARIO_REPOSITORY_UNVERIFIED',409)
                schema='scenario_'+check_id(project)
                db.execute(f'ATTACH DATABASE ? AS "{schema}"',(path.as_uri()+'?mode=ro',))
                repository=ScenarioRepository(path,connection=db,schema=schema,initialize=False)
            for row in rows:
                budget();payload=json.loads(row['payload']);view=self._case_view(project,row['id'],payload,repository=repository)
                case=view['case'];source=connections.get(view['connection'])
                if source is None:raise AccessError('SCENARIO_CONNECTION_UNVERIFIED',409)
                origins=sorted({s['kind'] for s in case['sources']});risks=sorted({s['content']['pack'] for s in case['sources'] if s['kind']=='risk' and isinstance(s['content'].get('pack'),str)})
                methods=sorted({p['method'] for p in case['provenance'] if isinstance(p.get('method'),str)})
                group_id=payload.get('generation_id');group=groups.get(group_id)
                if group_id and (not group or group['connection']!=view['connection']):raise AccessError('SCENARIO_GENERATION_UNVERIFIED',409)
                name=case['scenario'].get('name');name=name if isinstance(name,str) and name else case['id']
                task=case['scenario'].get('task');task=task if isinstance(task,str) else ''
                meta=dict(created=row['created'],name=name,connection=view['connection'],connection_name=source['name'],artifact_digest=group['artifact_digest'] if group else source['artifact_digest'],source_identity_origin='generation-record' if group else 'current-connection-not-historical',generation_id=group_id,generation_method=group['method'] if group else None,source_kinds=origins,provenance_methods=methods,risk_packs=risks,severity='unknown',active=view['status']!='retired',revision=case['revision'],candidate_fingerprint=case['fingerprint'],independent_attestation=False)
                pins.append([row['id'],row['created'],digest(view),digest(meta)])
                if connection is not None and view['connection']!=connection or artifact_digest is not None and meta['artifact_digest']!=artifact_digest or revision is not None and case['revision']!=revision or category is not None and case['axis']!=category or ready is not None and view['ready']!=ready or status is not None and view['status']!=status or active is not None and meta['active']!=active:continue
                if generation is not None and (group_id is not None if generation=='legacy' else group_id!=generation):continue
                if risk is not None and (bool(risks) if risk=='unknown' else risk not in risks):continue
                if origin is not None and (bool(origins) if origin=='unknown' else origin not in origins):continue
                if q.casefold() not in (' '.join([row['id'],case['id'],name,task,source['name']])).casefold():continue
                items.append(dict(**view,management=meta))
            snapshot=digest(dict(cases=pins,groups=groups))
            if position and position['snapshot']!=snapshot:raise AccessError('SCENARIO_LIST_CHANGED_RELOAD',409)
            if sort=='name':items.sort(key=lambda v:(v['management']['name'].casefold(),v['management']['created'],v['id']))
            else:items.sort(key=lambda v:(v['management']['created'],v['id']),reverse=sort=='newest')
            offset=position['offset'] if position else 0
            if offset>len(items):raise AccessError('INVALID_SCENARIO_CURSOR',400)
            selected=[];response_bytes=0
            for item in items[offset:offset+limit]:
                size=len(encode(item).encode())
                if selected and response_bytes+size>2*1024*1024:break
                selected.append(item);response_bytes+=size
            end=offset+len(selected)
            next_cursor=self._scenario_cursor(dict(version=1,project=project,query=query_hash,snapshot=snapshot,offset=end,expires=self.clock()+600)) if end<len(items) else None
            budget()
            result=dict(schema_version=1,items=selected,total=len(rows),filtered=len(items),displayed=len(selected),offset=offset,next_cursor=next_cursor,snapshot=snapshot,
                groups=[dict(id=key,connection=g['connection'],method=g['method'],artifact_digest=g['artifact_digest'],count=len(g['case_ids'])) for key,g in groups.items()],
                connections=[dict(id=key,name=c['name'],artifact_digest=c['artifact_digest']) for key,c in connections.items()],
                scope='Filtered configuration/review records; not behavioral coverage or release authorization.',authorizes_release=False)
            if len(encode(result).encode())>3*1024*1024:raise AccessError('SCENARIO_QUERY_BUDGET',409)
            return result
