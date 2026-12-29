"""Bounded pilot HTTP transport. TLS edge, private storage and single-controller deployment required."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from importlib import resources
import json
import socket
import threading
import time
import uuid
from urllib.parse import urlsplit,parse_qs
from agentguard.management.store import AccessError,encode
from agentguard.integrations.http import _json

CSP="default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"

def dispatch(service,method,path,token,data,query):
    parts=path.strip('/').split('/')
    if path.startswith('/api/runner/discovery') and query:raise AccessError('DISCOVERY_INVALID_QUERY',400)
    if method=='GET' and path=='/api/account':return service.account_info(token)
    if method=='POST' and path=='/api/account/delete':return service.delete_workspace(token,**data)
    if method=='POST' and path=='/api/runner/exchange':return service.exchange_enrollment(**data)
    if method=='POST' and path=='/api/runner/discovery-capabilities':return service.discovery_capabilities(token,**data)
    if method=='POST' and path=='/api/runner/discovery/claim':return service.claim_discovery(token,**data)
    if method=='POST' and path=='/api/runner/discovery/finish':return service.finish_discovery(token,**data)
    if method=='GET' and path=='/api/runner/status':return service.runner_status(token)
    if method=='POST' and path=='/api/runner/source-capabilities':return service.source_capabilities(token,**data)
    if method=='POST' and path=='/api/runner/source-inspection/claim':return service.claim_source_inspection(token,**data)
    if method=='POST' and path=='/api/runner/source-inspection/finish':return service.finish_source_inspection(token,**data)
    if method=='POST' and path=='/api/runner/ping':
        if data:raise AccessError('UNKNOWN_FIELDS',400)
        return service.runner_ping(token)
    if method=='POST' and path=='/api/runner/claim':
        if set(data)-{'source_workspace_id','source_protocol'}:raise AccessError('UNKNOWN_FIELDS',400)
        return service.claim(token,**data)
    if method=='POST' and path in {'/api/runner/heartbeat','/api/runner/finish'}:
        return (service.heartbeat if path.endswith('heartbeat') else service.finish)(token,**data)
    if method=='POST' and path=='/api/runner/recovery-evidence':return service.register_recovery_evidence(token,**data)
    if path=='/api/key/rotate' and method=='POST':
        if data:raise AccessError('UNKNOWN_FIELDS',400)
        return service.rotate_key(token)
    if path=='/api/projects':
        if method=='GET':return service.projects(token)
        if method=='POST':return service.create_project(token,**data)
    if len(parts)<4 or parts[:2]!=['api','projects']:raise AccessError('NOT_FOUND',404)
    project=parts[2];tail=parts[3:]
    if tail[0]=='analyses':
        if query:raise AccessError('ANALYSIS_QUERY_INVALID',400)
        if method=='POST' and len(tail)==1:return service.request_analysis(token,project,data)
        if method=='GET' and len(tail)==2:return service.analysis(token,project,tail[1])
        if method=='POST' and len(tail)==3:
            if tail[2]=='calls':return service.analysis_call(token,project,tail[1],data)
            if tail[2]=='cancel' and not data:return service.cancel_analysis(token,project,tail[1])
        raise AccessError('ANALYSIS_REQUEST_INVALID',400)
    offset=int(query.get('offset',['0'])[0]);limit=int(query.get('limit',['50'])[0])
    if method=='GET':
        if len(tail)==3 and tail[0]=='connections' and tail[2]=='discovery-dashboard':
            if set(query)-{'offset','limit'}:raise AccessError('DISCOVERY_INVALID_QUERY',400)
            return service.discovery_dashboard(token,project,tail[1],offset=offset,limit=int(query.get('limit',['20'])[0]))
        if len(tail)==3 and tail[0]=='connections' and tail[2]=='observation-jobs':
            if set(query)-{'offset','limit'}:raise AccessError('OBSERVATION_INVALID_QUERY',400)
            return service.runtime_observation_jobs(token,project,tail[1],offset=offset,limit=int(query.get('limit',['20'])[0]))
        if len(tail)==3 and tail[0]=='runs' and tail[2]=='observation-options':
            if query:raise AccessError('OBSERVATION_INVALID_QUERY',400)
            return service.runtime_observation_options(token,project,tail[1])
        if tail==['runtime-observations']:
            if set(query)-{'limit','offset','connection'} or any(len(v)!=1 for v in query.values()):raise AccessError('OBSERVATION_INVALID_QUERY',400)
            return service.runtime_observations(token,project,limit=limit,offset=offset,connection=query.get('connection',[None])[0])
        if len(tail)==2 and tail[0]=='runtime-observations':
            if query:raise AccessError('OBSERVATION_INVALID_QUERY',400)
            return service.runtime_observation(token,project,tail[1])
        if tail==['discoveries']:
            if set(query)-{'offset','limit'}:raise AccessError('DISCOVERY_INVALID_PAGE',400)
            return service.discovery_operations(token,project,offset=offset,limit=limit)
        if len(tail)==2 and tail[0] in {'discoveries','discovery-revisions'}:
            if query:raise AccessError('DISCOVERY_INVALID_QUERY',400)
            return (service.discovery_operation if tail[0]=='discoveries' else service.discovery_revision)(token,project,tail[1])
        if tail==['workspace-overview']:
            if query:raise AccessError('INVALID_WORKSPACE_QUERY',400)
            return service.workspace_overview(token,project)
        if tail==['execution-catalogue']:
            if set(query)-{'limit','cursor','q','kind','state'} or any(len(v)!=1 for v in query.values()):raise AccessError('INVALID_EXECUTION_QUERY',400)
            args={k:v[0] for k,v in query.items()}
            if 'limit' in args:
                if not args['limit'].isascii() or not args['limit'].isdigit() or len(args['limit'])>3:raise AccessError('INVALID_EXECUTION_QUERY',400)
                args['limit']=int(args['limit'])
            return service.execution_catalogue(token,project,**args)
        if len(tail)==3 and tail[0]=='runs' and tail[2]=='report':
            if query:raise AccessError('INVALID_EXECUTION_QUERY',400)
            return service.execution_report(token,project,tail[1])
        if tail==['scenario-catalogue']:
            allowed={'limit','cursor','q','sort','connection','artifact_digest','revision','category','risk','severity','ready','status','generation','origin','active'}
            if set(query)-allowed or any(len(v)!=1 for v in query.values()):raise AccessError('INVALID_SCENARIO_QUERY',400)
            args={k:v[0] for k,v in query.items()}
            for key in ('ready','active'):
                if key in args:
                    if args[key] not in {'true','false'}:raise AccessError('INVALID_SCENARIO_QUERY',400)
                    args[key]=args[key]=='true'
            for key in ('limit','revision'):
                if key in args:
                    if not args[key].isascii() or not args[key].isdigit() or len(args[key])>7:raise AccessError('INVALID_SCENARIO_QUERY',400)
                    args[key]=int(args[key])
            return service.scenario_catalogue(token,project,**args)
        if tail==['info']:return service.project(token,project)
        if tail[0] in {'connections','cases','suites'} and len(tail)==1:return service.objects(token,project,{'connections':'connection','cases':'case','suites':'suite'}[tail[0]],offset=offset,limit=limit)
        if tail==['runs']:return service.jobs(token,project,after=offset,limit=limit)
        if tail==['usage']:return service.usage(token,project)
        if tail==['pilot']:return service.pilot_readiness(token,project)
        if tail==['audit']:return service.audit_log(token,project,after=int(query.get('after',['0'])[0]),limit=limit)
        if tail==['runners']:return service.runners(token,project)
        if tail==['source-runners']:return service.source_runner_options(token,project)
        if tail[0]=='source-inspections' and len(tail)==2:return service.source_inspection(token,project,tail[1])
        if tail==['operations']:return service.operations_health(token,project)
        if tail==['onboarding']:return service.onboarding_funnel(token,project)
        if tail[0]=='cases' and len(tail)==2:return service.case(token,project,tail[1])
        if tail[0]=='suites' and len(tail)==2:return service.suite_spec(token,project,tail[1])
        if tail[0]=='runs' and len(tail)==2:return service.job(token,project,tail[1])
        if tail[0]=='runs' and len(tail)==3 and tail[2]=='events':return service.events(token,project,tail[1],after=int(query.get('after',['0'])[0]),limit=limit)
        if tail[0]=='artifacts' and len(tail)==2:return service.artifact(token,project,tail[1],query.get('grant',[''])[0])
        if tail[0]=='feedback' and len(tail)==2:return service.feedback_item(token,project,tail[1])
    if method=='POST':
        if tail==['runtime-observations']:
            if query or set(data)!={'job_id','report','static_revision','request_key'}:raise AccessError('OBSERVATION_INVALID_REQUEST',400)
            return service.create_runtime_observation(token,project,**data)
        if tail==['discoveries']:
            if query:raise AccessError('DISCOVERY_INVALID_QUERY',400)
            return service.request_discovery(token,project,**data)
        if len(tail)==3 and tail[0]=='discoveries' and tail[2]=='cancel':
            if data or query:raise AccessError('UNKNOWN_FIELDS',400)
            return service.cancel_discovery(token,project,tail[1])
        if tail==['authoring']:return service.authoring(token,project,**data)
        if tail==['source-inspections']:return service.request_source_inspection(token,project,**data)
        if len(tail)==3 and tail[0]=='source-inspections' and tail[2]=='cancel':
            if data:raise AccessError('UNKNOWN_FIELDS',400)
            return service.cancel_source_inspection(token,project,tail[1])
        if len(tail)==3 and tail[0]=='runs' and tail[2]=='recover':return service.recover_job(tail[1],token=token,project=project,**data)
        actions={'members':service.add_member,'keys':service.issue_key,'connections':service.connect,
            'generate':service.generate_cases,'suites':service.freeze_suite,'runs':service.enqueue,
            'data-policy':service.set_data_policy,'plans':service.request_plan,'feedback':service.feedback,
            'runner-enrollment':service.enroll_runner,'compare':service.compare_reports}
        actions['delete']=service.delete_project
        if len(tail)==1 and tail[0] in actions:return actions[tail[0]](token,project,**data)
        if tail==['cancellation']:
            if data:raise AccessError('UNKNOWN_FIELDS',400)
            return service.request_cancellation(token,project)
        if tail==['members','remove']:return service.remove_member(token,project,**data)
        if len(tail)==3 and tail[0]=='cases':
            actions={'review':service.review_case,'approve':service.approve_case,'revise':service.revise_case,'retire':service.retire_case}
            if tail[2] in actions:return actions[tail[2]](token,project,tail[1],**data)
        if len(tail)==3 and tail[0]=='suites' and tail[2]=='binding-preview':
            return service.binding_preview(token,project,tail[1],**data)
        if len(tail)==3 and tail[0]=='suites' and tail[2]=='agent-version':return service.bind_agent_version(token,project,tail[1],**data)
        if len(tail)==3 and tail[0]=='runs' and tail[2]=='cancel':
            if data:raise AccessError('UNKNOWN_FIELDS',400)
            return service.cancel(token,project,tail[1])
        if len(tail)==3 and tail[0]=='keys' and tail[2]=='revoke':return service.revoke_key(token,project,tail[1],**data)
        if len(tail)==3 and tail[0]=='runners' and tail[2]=='revoke':return service.revoke_runner(token,project,tail[1],**data)
        if len(tail)==3 and tail[0]=='feedback' and tail[2]=='transition':return service.transition_feedback(token,project,tail[1],**data)
        if len(tail)==3 and tail[0]=='artifacts':
            if tail[2]=='grant':return service.artifact_grant(token,project,tail[1],**data)
            if tail[2]=='delete':return service.delete_artifact(token,project,tail[1],**data)
    raise AccessError('NOT_FOUND',404)

class PilotServer(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,address,handler):
        self.slots=threading.BoundedSemaphore(16);self.rate_lock=threading.Lock();self.windows={}
        super().__init__(address,handler)
    def process_request(self,request,client_address):
        if not self.slots.acquire(blocking=False):self.shutdown_request(request);return
        try:super().process_request(request,client_address)
        except Exception:self.slots.release();raise
    def process_request_thread(self,request,client_address):
        try:super().process_request_thread(request,client_address)
        finally:self.slots.release()
    def handle_error(self,request,client_address):pass
    def service_actions(self):
        if time.monotonic()-getattr(self,'last_maintenance',0)>=30:
            self.last_maintenance=time.monotonic()
            self.service.reconcile();self.service.purge_expired()

def make_server(service,host='127.0.0.1',port=0,*,tls_context=None,public_origin=None,request_timeout=10.0):
    if isinstance(request_timeout,bool) or not isinstance(request_timeout,(int,float)) or not 0<request_timeout<=60:raise ValueError('Bounded request deadline required')
    if host not in {'127.0.0.1','localhost','::1'} and tls_context is None:raise ValueError('Non-loopback binding requires TLS or a loopback TLS reverse proxy')
    if public_origin and (urlsplit(public_origin).scheme!='https' or urlsplit(public_origin).path not in {'','/'} or urlsplit(public_origin).query or urlsplit(public_origin).username):raise ValueError('Explicit HTTPS public origin required')
    class Handler(BaseHTTPRequestHandler):
        server_version='AgentGuard';sys_version='';protocol_version='HTTP/1.0'
        def setup(self):
            super().setup();self.connection.settimeout(request_timeout)
            # HTTP/1.0: one request per connection. Per-read socket timeouts alone
            # permit indefinitely dripping headers/bodies; bound the entire request.
            def expire():
                try:self.connection.shutdown(socket.SHUT_RDWR)
                except OSError:pass
            self.deadline=threading.Timer(request_timeout,expire)
            self.deadline.daemon=True;self.deadline.start()
        def finish(self):
            try:super().finish()
            finally:self.deadline.cancel()
        def log_message(self,*args):pass
        def send_error(self,code,message=None,explain=None):self.respond(code,dict(error='HTTP_PROTOCOL_ERROR'))
        def respond(self,status,value,*,content_type='application/json; charset=utf-8',download=None):
            payload=value if isinstance(value,bytes) else encode(value).encode('utf-8')
            self.send_response(status);self.send_header('Content-Type',content_type);self.send_header('Content-Length',str(len(payload)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',CSP);self.send_header('X-Request-ID',uuid.uuid4().hex)
            self.send_header('X-AgentGuard-API-Version','1')
            if tls_context is not None or public_origin:self.send_header('Strict-Transport-Security','max-age=31536000')
            if download:self.send_header('Content-Disposition','attachment; filename="'+download+'"')
            self.end_headers();self.wfile.write(payload)
        def execute(self):
            try:
                window=int(time.monotonic()//60);peer=self.client_address[0]
                with self.server.rate_lock:
                    self.server.windows={k:v for k,v in self.server.windows.items() if k[1]>=window-1}
                    key=(peer,window);count=self.server.windows.get(key,0)+1;self.server.windows[key]=count
                    if count>600:raise AccessError('REQUEST_RATE_LIMIT',429)
                port=self.server.server_port
                hosts={'127.0.0.1:'+str(port),'localhost:'+str(port),'[::1]:'+str(port)}
                origins={('https' if tls_context else 'http')+'://'+h for h in hosts}
                if public_origin:hosts.add(urlsplit(public_origin).netloc);origins.add(public_origin.rstrip('/'))
                if self.headers.get('Host') not in hosts or len(self.headers.get_all('Host',[]))!=1:raise AccessError('INVALID_HOST',403)
                if self.headers.get('Origin') is not None and self.headers.get('Origin') not in origins:raise AccessError('CROSS_ORIGIN_DENIED',403)
                versions=self.headers.get_all('X-AgentGuard-API-Version',[])
                if versions and versions!=['1']:raise AccessError('UNSUPPORTED_API_VERSION',400)
                if sum(len(k)+len(v) for k,v in self.headers.items())>16384:raise AccessError('HEADERS_TOO_LARGE',431)
                parsed=urlsplit(self.path)
                if len(self.path)>4096 or parsed.scheme or parsed.netloc:raise AccessError('INVALID_PATH',400)
                query=parse_qs(parsed.query,keep_blank_values=True,max_num_fields=18)
                allowed_query={'offset','limit','after','grant'}
                if parsed.path.endswith('/scenario-catalogue'):allowed_query={'limit','cursor','q','sort','connection','artifact_digest','revision','category','risk','severity','ready','status','generation','origin','active'}
                if parsed.path.endswith('/execution-catalogue'):allowed_query={'limit','cursor','q','kind','state'}
                if parsed.path.endswith('/runtime-observations'):allowed_query={'limit','offset','connection'}
                if any(len(v)!=1 for v in query.values()) or set(query)-allowed_query:raise AccessError('INVALID_QUERY',400)
                path=parsed.path
                if self.command=='GET' and path in {'/','/app.js','/app.css','/authoring.js','/reports.js','/workspace.js','/discovery.js'}:
                    filename={'/':'index.html','/app.js':'app.js','/app.css':'app.css','/authoring.js':'authoring.js','/reports.js':'reports.js','/workspace.js':'workspace.js','/discovery.js':'discovery.js'}[path]
                    body=resources.files('agentguard.management.web').joinpath(filename).read_bytes()
                    mime={'/':'text/html; charset=utf-8','/app.js':'text/javascript; charset=utf-8','/app.css':'text/css; charset=utf-8','/authoring.js':'text/javascript; charset=utf-8','/reports.js':'text/javascript; charset=utf-8','/workspace.js':'text/javascript; charset=utf-8','/discovery.js':'text/javascript; charset=utf-8'}[path]
                    self.respond(200,body,content_type=mime);return
                auth=self.headers.get_all('Authorization',[])
                if len(auth)>1:raise AccessError('UNAUTHENTICATED',401)
                token=auth[0][7:] if auth and auth[0].startswith('Bearer ') else ''
                data={}
                if self.command=='POST':
                    lengths=self.headers.get_all('Content-Length',[])
                    if self.headers.get('Transfer-Encoding') is not None or len(lengths)!=1 or not lengths[0].isascii() or not lengths[0].isdigit():raise AccessError('CONTENT_LENGTH_REQUIRED',400)
                    length=int(lengths[0])
                    if length>2*1024*1024:raise AccessError('BODY_TOO_LARGE',413)
                    if self.headers.get_content_type()!='application/json':raise AccessError('JSON_REQUIRED',415)
                    raw=self.rfile.read(length)
                    if len(raw)!=length:raise AccessError('INCOMPLETE_BODY',400)
                    data=_json(raw)
                    if not isinstance(data,dict):raise AccessError('OBJECT_REQUIRED',400)
                result=dispatch(service,self.command,path,token,data,query)
                self.respond(200,result,download=path.split('/')[-1]+'.json' if self.command=='GET' and '/artifacts/' in path else None)
            except AccessError as exc:self.respond(exc.status,dict(error=exc.code))
            except (ValueError,TypeError,KeyError,PermissionError,RecursionError):self.respond(400,dict(error='INVALID_SPEC_OR_STATE'))
            except (BrokenPipeError,ConnectionResetError,TimeoutError):pass
            except Exception:self.respond(500,dict(error='OPERATION_FAILED_NO_RESULT_VERIFIED'))
        do_GET=execute;do_POST=execute
    server=PilotServer((host,port),Handler)
    server.service=service
    if tls_context is not None:server.socket=tls_context.wrap_socket(server.socket,server_side=True,do_handshake_on_connect=False)
    return server

@contextmanager
def running_server(service):
    server=make_server(service);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:yield 'http://127.0.0.1:'+str(server.server_port)
    finally:server.shutdown();server.server_close();thread.join(timeout=5)
