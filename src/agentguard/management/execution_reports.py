"""Bounded read-only views of sealed customer-runner presentations, never gate authority."""
import base64,hashlib,hmac,json,re,time
from collections import Counter
from agentguard.core.manifest import digest
from agentguard.management.store import AccessError,check_id,encode
from agentguard.management.locking import state_lock
from agentguard.management.redaction import redact,reject_credentials,SENSITIVE,normalized

CURSOR_DOMAIN=b'agentguard.execution-cursor.v1\0'
ACTIONS={
 'assertion_mismatch':'Beklentiyi ve gözlenen değişikliği inceleyin; oracle doğruysa agent düzeltmesi sonrası açıkça yeni test başlatın.',
 'policy_violation':'Reddedilen tool ve kaynak kapsamını inceleyin; policy izinlerini yalnız doğrulanmış gereksinimle değiştirin.',
 'infrastructure_error':'Hata aşamasını ve runner ortamını inceleyin. Belirsiz execution için otomatik tekrar yapmayın.',
 'cleanup_unknown':'Yeni execution başlatmadan job-bound cleanup kanıtını operatörle doğrulayın; cache silmeyin.',
 'source_drift':'Kaynağı yeniden inceleyin; geçerli kaynak pin ve gerekli review/onayları doğrulayın.',
 'runner_problem':'Runner yetkisini ve bağlantısını kontrol edin; recent contact canlı process garantisi değildir.',
 'timeout':'Deadline ve cleanup kanıtını inceleyin; dış etkilerin oluşmadığını varsaymayın.',
 'transport_error':'Pending evidence korunmalıdır. Sonuç teslimi recovery ile yeni execution farklı işlemlerdir.',
 'tool_failure':'Tool hata kaydını ve effect durumunu inceleyin; yeniden çağrı yan etkiyi tekrarlayabilir.',
 'evidence_unverified':'Kanonik private evidence ve job bağlarını operatörle inceleyin; sunumdan PASS türetmeyin.',
 'admission_changed':'Güncel revision, source, review ve suite izinlerini inceleyin. Eski receipt release yetkisi değildir; yeni execution için geçerli insan onayı gerekir.',
 'preflight':'Yapılandırma kontrolü agent davranışını test etmez. Geçerli suite için ayrıca açık execution gerekir.'}

def text(value,limit=240):
    return redact(value[:limit]) if isinstance(value,str) else None

def scalar(value):
    if value=='[REDACTED]':return dict(available=False,reason='policy_withheld')
    if value is None:return dict(available=True,type='null',value=None)
    if type(value) is bool:return dict(available=True,type='boolean',value=value)
    if type(value) in (int,float):return dict(available=True,type='integer' if type(value) is int else 'number',value=str(value) if type(value) is int else repr(value))
    if isinstance(value,str) and len(value)<=512:return dict(available=True,type='string',value=text(value,512))
    return dict(available=False,reason='complex_or_large_value_withheld',digest=digest(value))

def path_value(value,path):
    from agentguard.core.paths import parse_path
    try:
        for part in parse_path(path):value=value[int(part)] if isinstance(value,list) else value[part]
        return scalar(value)
    except (ValueError,KeyError,TypeError,IndexError):return dict(available=False,reason='not_reported')

def trace_seconds(events):
    from datetime import datetime
    if not isinstance(events,list) or not all(isinstance(x,dict) for x in events):return None
    starts=[e.get('timestamp') for e in events if e.get('event_type')=='run_started'];ends=[e.get('timestamp') for e in events if e.get('event_type')=='run_completed']
    if len(starts)!=1 or len(ends)!=1:return None
    try:
        start=datetime.fromisoformat(starts[0].replace('Z','+00:00'));end=datetime.fromisoformat(ends[0].replace('Z','+00:00'))
        if start.tzinfo is None or end.tzinfo is None:return None
        delta=(end-start).total_seconds();return delta if 0<=delta<=86400 else None
    except (ValueError,TypeError,AttributeError):return None

def model_usage(ledgers,*,missing=False):
    output=dict(model_calls=None,model_attempt_records=None,completed_model_calls=None,input_tokens=None,output_tokens=None,estimated_cost_micro_usd=None,unknown_model_attempts=None,model_error_codes=None)
    calls=[]
    for ledger in ledgers:
        if isinstance(ledger,dict):
            if not isinstance(ledger.get('calls'),list) or any(not isinstance(c,dict) for c in ledger['calls']):return output
            calls.extend(ledger['calls'])
    if not calls:return output
    output['model_error_codes']=sorted({c['error_code'] for c in calls if isinstance(c.get('error_code'),str) and re.fullmatch(r'HTTP_[1-5][0-9]{2}|MODEL_TIMEOUT|MODEL_TLS_OR_NETWORK_ERROR|PROVIDER_MAX_TOKENS|BUDGET_OR_RATE_DENIED|MODEL_RESPONSE_UNVERIFIED',c['error_code'])})
    completed=[c for c in calls if c.get('status')=='completed']
    def measured(c):return c.get('usage_source')=='provider-reported' and all(type(c.get(k)) is int and c[k]>=0 for k in ('input_tokens','output_tokens','estimated_cost_micro_usd'))
    known=not missing and all(c.get('status')=='blocked' or c.get('status')=='completed' and measured(c) for c in calls)
    output.update(model_attempt_records=len(calls),completed_model_calls=len(completed),unknown_model_attempts=sum(c.get('status') not in {'completed','blocked'} or c.get('status')=='completed' and not measured(c) for c in calls))
    if missing:output['unknown_model_attempts']=None
    if known:output.update(model_calls=len(completed),input_tokens=sum(c['input_tokens'] for c in completed),output_tokens=sum(c['output_tokens'] for c in completed),estimated_cost_micro_usd=sum(c['estimated_cost_micro_usd'] for c in completed),model_metric_source='provider-reported tokens; configured price estimate, not invoice')
    return output

def _evaluator_summary(event):
    summary = dict(id=text(event.get("id")), kind=text(event.get("kind")),
                   status=event.get("status"), fingerprint=event.get("fingerprint"))
    details = event.get("details")
    if event.get("kind") == "ordered_calls_v1" and isinstance(details, dict):
        code = details.get("code")
        if isinstance(code, str) and code in {
            "matched", "wrong_order", "call_mismatch", "extra_call", "missing_call",
            "audit_limit", "unsupported_profile", "audit_conflict", "incomplete_audit",
            "ambiguous_binding", "completion_unverified"
        }:
            summary["order_code"] = code
        step = details.get("step")
        if type(step) is int and 1 <= step <= 32:
            summary["step"] = step
    return summary


def project_case(member,declared,gate_case):
    from agentguard.reporting.diagnosis import execution, public_error_type
    run=member.get('result');identity=dict(id=text(member.get('id')),revision=member.get('revision'),admission=text(member.get('admission')))
    if not isinstance(run,dict):return dict(**identity,observations_complete=False,outcome='not_executed' if run is None else 'unverified',assertions=[],evaluators=[],tools=[],net_mutations=[],mutation_journal=[],invocation=None,completion=None,policy='unknown',cleanup='unverified',failure_categories=['evidence_unverified'])
    manifest=run.get('run_manifest') if isinstance(run.get('run_manifest'),dict) else {};comparison=run.get('comparison_manifest') if isinstance(run.get('comparison_manifest'),dict) else {};sc=comparison.get('scenario') if isinstance(comparison.get('scenario'),dict) else {}
    def records(key):
        v=run.get(key);return v if isinstance(v,list) and all(isinstance(x,dict) for x in v) else None
    mutations=records('mutations');audit=records('audit');assertions=records('assertions');evaluators=records('evaluations')
    complete=(run.get('status')!='passed' or bool(sc)) and all(v is not None for v in [mutations,audit,assertions,evaluators]) and all(type(a.get('passed')) is bool for a in assertions or []) and all(e.get('status') in {'pass','fail','error','inconclusive'} for e in evaluators or [])
    uncertain = {"evaluation:" + e["id"] for e in evaluators or []
                 if e.get("kind") == "ordered_calls_v1" and isinstance(e.get("id"), str)
                 and e.get("status") not in ("pass", "fail")}
    if uncertain:
        complete = False
    categories=[] if complete else ['evidence_unverified']
    if run.get('policy_status')=='violation':categories.append('policy_violation')
    if run.get('cleanup_status')=='unverified':categories.append('cleanup_unknown')
    if run.get('status')=='error' and run.get('policy_status')!='violation':categories.append('infrastructure_error')
    if run.get('error_stage') is None and run.get('status')!='error' and run.get('policy_status')!='violation' and (any(a.get('passed') is False and str(a.get('name')) not in uncertain for a in (assertions or [])) or any(e.get('status')=='fail' for e in (evaluators or []))):categories.append('assertion_mismatch')
    if any(a.get('status')=='error' for a in audit or []):categories.append('tool_failure')
    if run.get('error_type') in {'ConnectionError','ConnectionRefusedError','ConnectionResetError','SSLError','URLError','RemoteDisconnected','IncompleteRead','RPCTransportError','RPCDeadlineError'}:categories.append('transport_error')
    if run.get('error_type') in {'ExecutionTimeout','TimeoutError','BuildTimeout','ProcessLaunchTimeout','ProcessIPCTimeout','ToolDeadlineError'}:categories.append('timeout')
    outcome='unverified' if not complete or run.get('cleanup_status')=='unverified' and run.get('status')!='error' else 'passed' if gate_case.get('candidate_pass_rate')==1 and member.get('admission')=='approved' else 'error' if 'infrastructure_error' in categories else 'failed' if categories else 'unverified'
    checks=[]
    for a in (assertions or [])[:200]:checks.append(dict(id=a.get('assertion_id'),name=text(a.get('name')),passed=None if str(a.get('name')) in uncertain else a.get('passed')))
    expected=[]
    for check in (sc.get('expected_state') if isinstance(sc.get('expected_state'),list) else [])[:100]:
        path=check.get('path');actual=dict(available=False,reason='not_reported')
        if isinstance(run.get('evaluation_evidence'),dict) and 'after' in run['evaluation_evidence']:actual=path_value(run['evaluation_evidence']['after'],path)
        else:
            matches=[m for m in mutations or [] if m.get('path')==path]
            if len(matches)==1:actual=dict(available=False,reason='field_absent') if matches[0].get('mutation_type')=='deleted' else scalar(matches[0].get('after'))
        expected.append(dict(path=text(path),expected=scalar(check.get('value')),actual=actual))
    def mutation(m):return dict(path=text(m.get('path')),kind=m.get('mutation_type'),before=dict(available=False,reason='field_absent') if m.get('mutation_type')=='created' else scalar(m.get('before')),after=dict(available=False,reason='field_absent') if m.get('mutation_type')=='deleted' else scalar(m.get('after')))
    journal=[dict(sequence=a.get('sequence'),**mutation(m)) for a in audit or [] for m in (a.get('mutations') if isinstance(a.get('mutations'),list) and all(isinstance(x,dict) for x in a['mutations']) else [])][:200]
    counts=Counter(m['path'] for m in journal)
    behavior='checks_failed' if run.get('evaluation_status')=='complete' and 'assertion_mismatch' in categories else 'checks_passed' if complete and run.get('evaluation_status')=='complete' and bool(assertions or evaluators) and all(a.get('passed') is True for a in assertions or []) and all(e.get('status')=='pass' for e in evaluators or []) else 'not_verified'
    return dict(**identity,diagnosis=execution(run),behavioral_outcome=behavior,observations_complete=complete,reported_trace_seconds=trace_seconds(run.get('traces')),execution_id=manifest.get('run_id'),outcome=outcome,invocation=manifest.get('started') if type(manifest.get('started')) is bool else None,completion=manifest.get('completed') if type(manifest.get('completed')) is bool else None,
        policy=run.get('policy_status','unknown'),cleanup=run.get('cleanup_status','unverified'),error_stage=run.get('error_stage'),error_type=public_error_type(run.get('error_type')),failure_categories=categories,
        assertions=checks,evaluators=[_evaluator_summary(e) for e in (evaluators or [])[:200]],expected_state=expected,
        tools=[dict(sequence=a.get('sequence'),name=text(a.get('tool_name')),status=a.get('status'),effect_status=a.get('effect_status','unknown'),argument_keys=[text(k,80) for k in (a.get('arguments') if isinstance(a.get('arguments'),dict) else {}) if normalized(k) not in SENSITIVE][:30],arguments_withheld=True) for a in audit or []][:200],
        tool_count=len(audit) if isinstance(audit,list) else None,net_mutations=[mutation(m) for m in mutations or []][:200],mutation_journal=journal,repeated_mutation_paths=[dict(path=k,observations=v) for k,v in counts.items() if v>1],
        details_truncated=len((assertions or []))>200 or len((evaluators or []))>200 or len(audit or [])>200 or len(mutations or [])>200 or sum(len(a.get('mutations',[])) for a in audit or [] if isinstance(a.get('mutations'),list))>200,
        side_effect_note='Net diff ve sıralı audit mutation gözlemleri farklıdır. Tekrarlanan path tek başına duplicate business effect kanıtı değildir.')

class ExecutionReports:
    def _execution_cursor(self,payload):
        raw=encode(payload).encode();return base64.urlsafe_b64encode(raw+hmac.new(self.signing_key,CURSOR_DOMAIN+raw,hashlib.sha256).digest()).decode().rstrip('=')
    def _execution_position(self,cursor):
        try:
            if not isinstance(cursor,str) or not 1<=len(cursor)<=2048 or not re.fullmatch('[A-Za-z0-9_-]+',cursor):raise ValueError()
            raw=base64.urlsafe_b64decode(cursor+'='*(-len(cursor)%4));body,mac=raw[:-32],raw[-32:]
            if not hmac.compare_digest(mac,hmac.new(self.signing_key,CURSOR_DOMAIN+body,hashlib.sha256).digest()):raise ValueError()
            p=json.loads(body)
            if set(p)!={'project','query','snapshot','offset','expires'} or type(p['offset']) is not int or not 0<=p['offset']<=5000 or type(p['expires']) not in (int,float) or p['expires']<=self.clock():raise ValueError()
            return p
        except (ValueError,TypeError,UnicodeError,KeyError):raise AccessError('INVALID_EXECUTION_CURSOR',400) from None

    def _execution_summary(self,db,job):
        view=self._job_view(job);spec=json.loads(job['spec']);connection=spec.get('connection',{});snapshot=spec.get('snapshot',{});suite_id=spec.get('suite_id');suite=db.execute("SELECT payload FROM objects WHERE id=? AND project=? AND kind='suite'",(suite_id,job['project'])).fetchone()
        suite_payload=json.loads(suite[0]) if suite else {};connection_id=suite_payload.get('connection');current=db.execute("SELECT payload FROM objects WHERE id=? AND project=? AND kind='connection'",(connection_id,job['project'])).fetchone()
        fields=json.loads(db.execute('SELECT redact FROM projects WHERE id=?',(job['project'],)).fetchone()[0])
        labels=redact(dict(view=dict(connection_name=connection.get('name'),suite_name=suite_payload.get('name')),source=[spec,suite_payload]),fields)['view']
        source=connection.get('artifact_digest');lifecycle=job['state'];reason=None
        if lifecycle in {'leased','running'} and (job['lease_until'] or 0)<=self.clock():lifecycle='expired';reason='LEASE_EXPIRED_CLEANUP_UNVERIFIED'
        elif lifecycle in {'leased','running'} and job['started'] is not None and job['started']+job['reserved_seconds']<=self.clock():lifecycle='expired';reason='JOB_DEADLINE_CLEANUP_UNVERIFIED'
        elif job['cancel'] and lifecycle in {'leased','running'}:reason='CANCELLATION_REQUESTED'
        retained='not_available';integrity='not_verified';artifact=None
        if job['state']=='completed' and view.get('evidence_retained'):
            try:
                metadata=json.loads(job['view']);artifact=db.execute('SELECT * FROM artifacts WHERE id=? AND job=? AND project=?',(metadata['id'],job['id'],job['project'])).fetchone()
                if artifact is None:retained='unavailable'
                elif artifact['expires']<=self.clock():retained='expired'
                elif metadata!=dict(id=artifact['id'],hash=artifact['hash'],expires=artifact['expires']) or digest(json.loads(artifact['payload']))!=artifact['hash']:retained='corrupt';integrity='invalid'
                else:retained='retained';integrity='verified_stored_presentation'
            except (KeyError,ValueError,TypeError):retained='corrupt';integrity='invalid'
        elif job['state']=='completed':retained='expired_or_removed'
        if view.get('decision',{}).get('reasons')==['STORED_RESULT_INTEGRITY_ERROR']:retained='corrupt';integrity='invalid';artifact=None
        binding='not_dispatched' if job['runner'] is None and job['started'] is None else 'legacy_unverified';execution_intent=None
        tickets=db.execute("SELECT reference FROM recovery_receipts WHERE job=? AND project=? AND kind='execution_intent_v1'",(job['id'],job['project'])).fetchall()
        if tickets:
            try:
                from agentguard.management.operator_recovery import verify,INTENT
                if len(tickets)!=1:raise ValueError()
                b=verify(self,json.loads(tickets[0][0]),INTENT)
                if b['job']!=job['id'] or b['project']!=job['project'] or b['runner']!=job['runner'] or b['spec_hash']!=digest(spec):raise ValueError()
                binding='signed_dispatch_intent';execution_intent=b['execution']
            except (ValueError,KeyError,TypeError,AccessError):binding='invalid'
        valid=retained=='retained' and lifecycle=='completed' and binding!='invalid';gate=view.get('gate_decision','BLOCK') if valid else 'BLOCK'
        return dict(schema_version=1,id=job['id'],project=job['project'],stored_state=job['state'],lifecycle=dict(status=lifecycle,reason=reason,cancellation_requested=bool(job['cancel'])),execution_type='preflight' if spec.get('kind')=='preflight' else 'behavioral' if spec.get('kind')=='suite' else 'unknown',
            binding=binding,execution_intent_id=execution_intent,created=job['created'],updated=job['updated'],started=job['started'],runner_id=job['runner'],connection=dict(id=connection_id,name=text(labels.get('connection_name')),transport=connection.get('runtime',{}).get('agent',{}).get('transport'),source_digest=source,source_identity='declared_at_enqueue',registered_source_matches=json.loads(current[0]).get('artifact_digest')==source if current else None),
            suite=dict(id=suite_id,name=text(labels.get('suite_name')),fingerprint=snapshot.get('fingerprint'),revisions=[dict(id=text(p.get('id')),revision=p.get('revision'),fingerprint=p.get('fingerprint')) for p in snapshot.get('cases',[])][:100]),
            evidence=dict(availability=retained,integrity=integrity,report_digest=job['result_hash'],presentation_digest=artifact['hash'] if valid else None,artifact_id=artifact['id'] if valid else None,expires=artifact['expires'] if valid else None,assurance='customer-private-runner-reported; not independent attestation'),
            cleanup_status=view.get('cleanup_status','unverified'),gate_decision=gate,decision_status=view.get('decision',{}).get('decision_status','unverified') if valid else 'unverified',outcome=view.get('decision',{}).get('outcome','ERROR') if valid else 'UNVERIFIED',authorizes_release=False,recomputable=False)

    def execution_catalogue(self,token,project,*,limit=25,cursor=None,q='',kind=None,state=None):
        if type(limit) is not int or not 1<=limit<=100 or not isinstance(q,str) or len(q)>160 or any(ord(c)<32 for c in q) or kind not in {None,'preflight','behavioral'} or state not in {None,'queued','leased','running','completed','cancelled','error','expired'}:raise AccessError('INVALID_EXECUTION_QUERY',400)
        reject_credentials(q);query=digest(dict(limit=limit,q=q,kind=kind,state=state));position=self._execution_position(cursor) if cursor is not None else None
        if position and (position['project']!=project or position['query']!=query):raise AccessError('INVALID_EXECUTION_CURSOR',400)
        with state_lock(self.root),self._scenario_snapshot(time.monotonic()+8) as db:
            self._auth(db,token,project)
            bound=db.execute('SELECT count(*),coalesce(sum(length(CAST(spec AS BLOB))),0) FROM jobs WHERE project=?',(project,)).fetchone()
            if bound[0]>5000 or bound[1]>32*1024*1024 or db.execute('SELECT coalesce(sum(length(CAST(payload AS BLOB))),0) FROM artifacts WHERE project=?',(project,)).fetchone()[0]>32*1024*1024:raise AccessError('EXECUTION_QUERY_BUDGET',409)
            deadline=time.monotonic()+8
            rows=db.execute('SELECT * FROM jobs WHERE project=? ORDER BY created DESC,id DESC',(project,)).fetchall();items=[];pins=[]
            for row in rows:
                if time.monotonic()>=deadline:raise AccessError('EXECUTION_QUERY_BUDGET',409)
                item=self._execution_summary(db,row);pins.append([row['id'],row['updated'],digest(dict(row)),item['evidence']['availability'],item['lifecycle']['status']])
                if kind and item['execution_type']!=kind or state and item['lifecycle']['status']!=state:continue
                if q and q.casefold() not in ' '.join(str(x or '') for x in [item['id'],item['connection']['name'],item['connection']['source_digest'],item['suite']['name']]).casefold():continue
                items.append(item)
            snapshot=digest(pins)
            if position and position['snapshot']!=snapshot:raise AccessError('EXECUTION_CATALOGUE_CHANGED',409)
            offset=position['offset'] if position else 0;page=items[offset:offset+limit];end=offset+len(page)
            fields=json.loads(db.execute('SELECT redact FROM projects WHERE id=?',(project,)).fetchone()[0])
            return redact(dict(schema_version=1,items=page,total=len(items),unfiltered_total=len(rows),filtered=bool(q or kind or state),snapshot=snapshot,next_cursor=self._execution_cursor(dict(project=project,query=query,snapshot=snapshot,offset=end,expires=self.clock()+600)) if end<len(items) else None,authorizes_release=False),fields)

    def execution_report(self,token,project,job_id):
        with state_lock(self.root),self._scenario_snapshot(time.monotonic()+8) as db:
            self._auth(db,token,project,'artifact:read');job=db.execute('SELECT * FROM jobs WHERE id=? AND project=?',(check_id(job_id),project)).fetchone()
            if job is None:raise AccessError('NOT_FOUND',404)
            summary=self._execution_summary(db,job);spec=json.loads(job['spec']);total=len(spec.get('snapshot',{}).get('cases',[]));summary.update(cases=[],counts=dict(total=total,reported=None,invoked=None,passed=None,failed=None,error=None,not_executed=None),failure_categories=[],next_actions=[],usage=dict(cpu_seconds=None,memory_bytes=None,execution_duration_seconds=None,transport_retries=None,model_calls=None,model_attempt_records=None,completed_model_calls=None,input_tokens=None,output_tokens=None,estimated_cost_micro_usd=None,unknown_model_attempts=None,reserved_model_tokens=job['reserved_model_tokens'],reserved_model_cost_micro_usd=job['reserved_model_cost'],lease_wall_seconds=None,metric_source='not_reported'))
            usage=db.execute('SELECT kind,amount,source FROM usage WHERE project=? AND job=?',(project,job_id)).fetchall()
            for u in usage:
                if u['kind']=='lease_wall_seconds':summary['usage']['lease_wall_seconds']=u['amount'];summary['usage']['metric_source']=u['source']
            if summary['binding']=='invalid':summary['failure_categories']=['evidence_unverified']
            elif summary['evidence']['availability']=='retained':
                artifact=db.execute('SELECT payload FROM artifacts WHERE id=?',(summary['evidence']['artifact_id'],)).fetchone();view=json.loads(artifact[0])
                if view.get('job')!=job_id or view.get('original_evidence_digest')!=job['result_hash'] or view.get('recomputable') is not False:raise AccessError('REPORT_BINDING_UNVERIFIED',409)
                evidence=view.get('evidence',{})
                if summary['execution_type']=='preflight':summary['preflight']=dict(agent_invoked=False,checks=evidence.get('preflight',{}).get('checks',[]));summary['failure_categories']=['preflight']
                else:
                    execution=evidence.get('execution',{});declared={p['case']['id']:p['case'] for p in spec.get('cases',[])}
                    if execution.get('snapshot')!=spec.get('snapshot') or {m.get('id') for m in execution.get('cases',[])}!=set(declared):raise AccessError('REPORT_BINDING_UNVERIFIED',409)
                    gated={x['case_id']:x for x in view.get('decision',{}).get('cases',[])}
                    summary['cases']=[project_case(m,declared[m['id']],gated.get(m['id'],{})) for m in execution.get('cases',[])];members=summary['cases']
                    summary['counts'].update(reported=len(members),invoked=sum(m['invocation'] is True for m in members) if all(m['invocation'] is not None for m in members) else None,passed=sum(m['outcome']=='passed' for m in members),failed=sum(m['outcome']=='failed' for m in members),error=sum(m['outcome']=='error' for m in members),not_executed=sum(m['outcome']=='not_executed' for m in members),unverified=sum(m['outcome']=='unverified' for m in members))
                    summary['failure_categories']=sorted({c for m in members for c in m['failure_categories']})
                    intervals=[m.get('reported_trace_seconds') for m in members]
                    if intervals and all(v is not None for v in intervals):summary['usage']['execution_duration_seconds']=sum(intervals)
                    summary['usage']['duration_source']='customer-reported trace interval; not CPU or server lease wall time'
                    if any(not m.get('observations_complete') or m.get('outcome')=='unverified' for m in members):
                        if 'evidence_unverified' not in summary['failure_categories']:summary['failure_categories'].append('evidence_unverified')
                        summary['historical_receipt']=dict(gate_decision=summary['gate_decision'],outcome=summary['outcome']);summary.update(gate_decision='BLOCK',outcome='UNVERIFIED',decision_status='unverified')
                    ledgers=[m.get('result',{}).get('model_evidence') for m in execution.get('cases',[]) if isinstance(m.get('result'),dict)]
                    missing=any(declared[m['id']].get('runtime',{}).get('model') and (not isinstance(m.get('result'),dict) or not isinstance(m['result'].get('model_evidence'),dict)) for m in execution.get('cases',[]))
                    summary['usage'].update(model_usage(ledgers,missing=missing))
                    codes=summary['usage'].get('model_error_codes') or []
                    if 'MODEL_TIMEOUT' in codes and 'timeout' not in summary['failure_categories']:summary['failure_categories'].append('timeout')
                    if 'MODEL_TLS_OR_NETWORK_ERROR' in codes and 'transport_error' not in summary['failure_categories']:summary['failure_categories'].append('transport_error')
            elif job['state'] in {'completed','error'}:summary['failure_categories']=['evidence_unverified']
            reason_codes=json.loads(job['decision'] or '{}').get('reasons',[])
            summary['reason_codes']=[r for r in reason_codes if isinstance(r,str) and re.fullmatch('[A-Za-z0-9_:.@-]{1,120}',r)]
            for reason in summary['reason_codes']:
                for pattern,category in [('APPROVAL','admission_changed'),('REVISION','admission_changed'),('SUITE','admission_changed'),('SOURCE','source_drift'),('RUNNER','runner_problem'),('TIMEOUT','timeout'),('CLEANUP','cleanup_unknown'),('DELIVERY','transport_error')]:
                    if pattern in reason and category not in summary['failure_categories']:summary['failure_categories'].append(category)
            if summary['lifecycle']['status']=='expired' and 'cleanup_unknown' not in summary['failure_categories']:summary['failure_categories'].append('cleanup_unknown')
            from agentguard.reporting.diagnosis import suite
            summary['diagnosis'] = suite(summary)
            summary['next_actions']=[dict(category=c,message=ACTIONS[c]) for c in summary['failure_categories'] if c in ACTIONS]
            fields=json.loads(db.execute('SELECT redact FROM projects WHERE id=?',(project,)).fetchone()[0]);summary=redact(summary,fields);summary['projection_digest']=digest(summary);return summary
