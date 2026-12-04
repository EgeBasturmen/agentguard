"""Bounded workspace observations, not onboarding attestation or release authority."""
import json
import time
import sqlite3
from agentguard.core.manifest import digest
from agentguard.generation.repository import ScenarioRepository
from agentguard.management.auth import ROLES
from agentguard.management.locking import state_lock
from agentguard.management.redaction import redact
from agentguard.management.store import AccessError,check_id


class WorkspaceOverview:
    def workspace_overview(self,token,project):
        deadline=time.monotonic()+8
        def budget():
            if time.monotonic()>=deadline:raise AccessError('WORKSPACE_QUERY_BUDGET',409)
        with state_lock(self.root),self._scenario_snapshot(deadline) as db:
            actor=self._auth(db,token,project)
            permissions=set(json.loads(actor['scopes'])) & set(ROLES[actor['role']])
            record=db.execute('SELECT id,name,redact FROM projects WHERE id=?',(project,)).fetchone()
            size=db.execute('SELECT count(*),coalesce(sum(length(CAST(payload AS BLOB))),0) FROM objects WHERE project=?',(project,)).fetchone()
            jobs=db.execute('SELECT count(*),coalesce(sum(length(CAST(spec AS BLOB))),0) FROM jobs WHERE project=?',(project,)).fetchone()
            artifacts=db.execute('SELECT coalesce(sum(length(CAST(payload AS BLOB))),0) FROM artifacts WHERE project=?',(project,)).fetchone()[0]
            if size[0]>5000 or jobs[0]>5000 or size[1]+jobs[1]+artifacts>32*1024*1024:raise AccessError('WORKSPACE_QUERY_BUDGET',409)
            rows=db.execute("SELECT id,kind,payload FROM objects WHERE project=? AND kind IN ('connection','suite','case') ORDER BY created DESC,id DESC",(project,)).fetchall()
            raw={kind:[] for kind in ('connection','suite','case')}
            for row in rows:
                budget();raw[row['kind']].append((row['id'],json.loads(row['payload'])))
            connection_ids={identity for identity,_ in raw['connection']}
            connections=[]
            for identity,value in raw['connection'][:100]:
                budget()
                connections.append(dict(id=identity,name=value.get('name'),transport=value.get('runtime',{}).get('agent',{}).get('transport'),
                    configuration_saved=True,source_registration='runner_registered' if value.get('source_registration') else 'declared',
                    source_pin_matched=None,behavioral_evidence=False))
            suites=[dict(id=identity,name=value.get('name'),connection_id=value.get('connection')) for identity,value in raw['suite'][:100]]
            cases=dict(state='available',total=len(raw['case']),approved=0,review_required=0,ready_for_review=0,retired=0,
                scope='All stored scenario revisions; current repository/source checks, not behavioral coverage.')
            if raw['case']:
                try:
                    path=self.scenario_repository_path(project)
                    if path.is_symlink() or not path.is_file() or path.stat().st_nlink!=1:raise ValueError()
                    schema='scenario_'+check_id(project)
                    db.execute(f'ATTACH DATABASE ? AS "{schema}"',(path.as_uri()+'?mode=ro',))
                    repository=ScenarioRepository(path,connection=db,schema=schema,initialize=False)
                    for identity,value in raw['case']:
                        budget();view=self._case_view(project,identity,value,repository=repository)
                        if view['connection'] not in connection_ids:raise ValueError()
                        if view['status']=='retired':cases['retired']+=1
                        elif view['status']=='approved' and view['ready']:cases['approved']+=1
                        else:
                            cases['review_required']+=1
                            if view['ready']:cases['ready_for_review']+=1
                except (ValueError,KeyError,TypeError,OSError,sqlite3.DatabaseError):
                    cases.update(state='unavailable',code='SCENARIO_REPOSITORY_UNVERIFIED',total=None,approved=None,review_required=None,ready_for_review=None,retired=None)
            recent=[]
            for row in db.execute('SELECT * FROM jobs WHERE project=? ORDER BY created DESC,id DESC LIMIT 5',(project,)):
                budget();summary=self._execution_summary(db,row)
                recent.append({key:summary[key] for key in ['id','project','created','stored_state','execution_type','connection','suite','gate_decision','outcome','cleanup_status','lifecycle','authorizes_release']})
            runners=dict(state='unavailable',total=None,items=[],code='RUNNER_ADMIN_SCOPE_REQUIRED',limited=False)
            if 'project:admin' in permissions:
                count=db.execute('SELECT count(*) FROM runners WHERE project=?',(project,)).fetchone()[0]
                runner_rows=db.execute('SELECT * FROM runners WHERE project=? ORDER BY id LIMIT 100',(project,)).fetchall()
                items=[]
                for row in runner_rows:
                    budget();view=self._runner_view(db,row);status=dict(view['status']);status['authorization_state']=status.pop('authorization');items.append(dict(id=view['id'],name=view['name'],status=status))
                runners=dict(state='available',total=count,items=items,limited=count>len(items),scope='Server contact/authorization snapshot; local process is not observed.')
            steps=[]
            def step(view,label):steps.append(dict(view=view,label=label))
            if not raw['connection']:step('agents','İlk agent bağlantısını oluşturun.')
            if runners['state']=='available' and (not runners['items'] or not any(r['status']['authorization_state']=='authorized' and r['status']['connection']=='recent_contact' for r in runners['items'])):step('runners','Private runner kurulumunu ve bağlantısını doğrulayın.')
            if cases['state']!='available':step('scenarios','Senaryo kayıtları doğrulanamadı; güncel kaynak ve repository durumunu kontrol edin.')
            elif cases['total']==0:step('scenarios','Başlangıç ortamını ve beklentileri belirterek ilk test taslağını hazırlayın.')
            elif cases['review_required']:step('scenarios','Beklentileri bağımsız inceleyin ve gerekli insan onayını tamamlayın.')
            elif not suites:step('scenarios','Geçerli onaylı sürümleri bir test paketine alın.')
            if recent and recent[0]['execution_type']=='preflight':step('runs','Ön kontrol davranış testi değildir; kanıtları inceleyip açıkça davranış testi başlatın.')
            elif recent and recent[0]['gate_decision']=='BLOCK':step('runs','Son koşunun hata ve kanıt ayrıntılarını inceleyin; otomatik tekrar yapılmaz.')
            elif not jobs[0] and suites:step('runs','Test paketini seçip önce ön kontrolü çalıştırın.')
            if not steps:step('runs','Sonuçları ve mevcut kanıt kapsamını inceleyin.')
            result=dict(schema_version=1,project=dict(id=record['id'],name=record['name']),observed_at=self.clock(),
                connections=dict(state='available',total=len(raw['connection']),items=connections,limited=len(raw['connection'])>len(connections)),
                suites=dict(state='available',total=len(raw['suite']),items=suites,limited=len(raw['suite'])>len(suites)),
                scenarios=cases,runners=runners,runs=dict(state='available',total=jobs[0],recent=recent,recent_limit=5,scope='Historical records; latest five, not overall test coverage or release approval.'),
                permissions=dict(can_connect='agent:write' in permissions,can_generate='suite:write' in permissions,can_review='suite:review' in permissions,can_bind_version='suite:review' in permissions,can_run='run:write' in permissions,can_manage_runners='project:admin' in permissions,can_read_artifacts='artifact:read' in permissions),
                next_steps=steps,agent_invoked=False,authorizes_release=False,recomputable=False,external_pilot_verified=False,
                assurance='Operator-provisioned private pilot; customer-runner observations, not independent attestation.',authentication_counters_may_change=True)
            budget()
            result=redact(dict(view=result,source=[value for values in raw.values() for _,value in values]),json.loads(record['redact']))['view']
            result['snapshot']=digest(result)
            return result
