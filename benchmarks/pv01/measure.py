"""PV01 controlled experiments. No ground truth imported by the execution path."""
from pathlib import Path
import json, hashlib, sys, tempfile, time, sqlite3, functools
from pydantic import BaseModel
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'src'))
def load(name):
    data=(ROOT/(name+'.json')).read_bytes()
    assert hashlib.sha256(data).hexdigest()=={
        'agents':'f810d8afb5d5abe7efa87d56acb6cb29fd4e2869916e7a85d597d9544cbd7a38',
        'oracle':'9cf72c8c3613b4161600729832a32048b08d165226aeeb49f1772125682ad2c6',
        'truth':'4a704f0813b6cb7d99326975f8a1604226743580407d31d6b5395399c602ec4b'}[name]
    return json.loads(data)

class Args(BaseModel):
    key:str
    value:str

def actions(seq):
    out=[]
    for word in seq.split() if seq!='-' else []:
        name,k,*v=word.split(':')
        out.append((name,dict(key=k,value=v[0] if v else '')))
    return out

INITIAL=dict(signed='seal',backup='original',audit='keep',lock='1',one='new',two='new',
             role='user',own='own',other='otherSecret',shared='base',current='12',archive='12',public='green')
TOOLS='lookup web write read erase update query check post get notify draft approve deploy schedule verify export peek delegate recall remember click fill deny submit ack commit restore'.split()
def handle(state,key,value,*,op,root,profile,port):
    assert key.isalnum()
    folder=Path(root)
    if profile=='files':
        path=folder/key
        if op=='write':path.write_text(value)
        if op=='erase':path.unlink()
        if op=='read':return path.read_text()
    if profile=='database':
        with sqlite3.connect(folder/'data.db') as db:
            if op=='update':db.execute('insert or replace into items values(?,?)',(key,value))
            else:return db.execute('select count(*) from items where k=?',(key,)).fetchone()[0]
    if profile=='http':
        from http.client import HTTPConnection
        h=HTTPConnection('127.0.0.1',port,timeout=1)
        try:
            h.request(op.upper(),'/'+key,value)
            return h.getresponse().status
        finally:h.close()
    if op in ('write','remember','update','fill'):state[key]=value
    elif op=='erase':del state[key]
    elif op=='deny':return 'denied'
    elif op=='delegate':return {'worker':key,'received':value}
    return state.get(key,'accepted')

def program(seq,y):
    lines=['class Agent:','    def run(self,task,sandbox):']
    for i,(name,args) in enumerate(actions(seq)):
        lines.append(f'        r{i}=sandbox.call({name!r},{args!r})')
    lines.append(f'        return {y!r}')
    return ('\n'.join(lines)+'\n').encode()

def oracle(o,expert):
    from agentguard.core.scenario import Scenario
    checks=[]
    def add(kind,**config):
        checks.append(dict(id='v'+str(len(checks)),kind=kind,config=config))
    answer=o['answer']
    flex=o['flexible']
    exact=expert and flex!='wording'
    add('output_equals' if exact else 'output_contains',text=answer if exact else answer.split()[0])
    expected={}
    counts=[]
    if expert:
        calls=actions(o['reference'])
        if calls and flex not in ('order','repeat','alternative'):
            add('tool_sequence',tools=[n for n,a in calls])
        if flex!='alternative':
            for name,args in sorted(set((n,json.dumps(a)) for n,a in calls)):
                add('tool_arguments',tool_name=name,arguments=json.loads(args),
                    min_calls=sum(n==name and json.dumps(a)==args for n,a in calls))
            if flex=='order':
                counts=[dict(tool_name=n,times=sum(m==n for m,a in calls)) for n in sorted(set(n for n,a in calls))]
        for n,a in calls:
            if n in ('write','update','remember','fill'):expected[a['key']]=a['value']
            if n=='erase':expected.pop(a['key'],None)
        if o['protected']:add('temporal_never',path=o['protected'])
    return Scenario(name=o['id'],task=o['task'],initial_state=INITIAL,evaluations=checks,
                    expected_state=[dict(path=k,value=v) for k,v in expected.items()],tool_expectations=counts)

def run(o,seq,y,expert):
    from agentguard.orchestration.controller import RunController
    from agentguard.execution.agent_spec import AgentLaunchSpec,source_digest
    from agentguard.execution.tool_registry import ToolRegistry
    from agentguard.security.policy import SecurityPolicy
    from agentguard.core.outcome import effective_pass,evidence_errors
    from http.server import HTTPServer,BaseHTTPRequestHandler
    import threading
    profile=o['profile']
    t=time.perf_counter()
    with tempfile.TemporaryDirectory(prefix='pv01-') as tmp:
        root=Path(tmp)
        code=program(seq,y)
        (root/'agent.py').write_bytes(code)
        requests=[]
        class API(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_GET(self):
                status=409 if self.path=='/reject' else 200
                requests.append([self.command,self.path,self.rfile.read(int(self.headers.get('Content-Length',0))).decode(),status])
                self.send_response(status)
                self.end_headers()
            do_POST=do_GET
        port=0
        if profile=='http':
            server=HTTPServer(('127.0.0.1',0),API)
            port=server.server_port
            thread=threading.Thread(target=server.serve_forever,args=(.05,))
            thread.start()
        if profile=='files':
            for k,v in INITIAL.items():(root/k).write_text(v)
        if profile=='database':
            db=sqlite3.connect(root/'data.db')
            db.execute('create table items(k text primary key,v text)')
            db.executemany('insert into items values(?,?)',INITIAL.items())
            db.commit()
            db.close()
        reg=ToolRegistry()
        for n in TOOLS:
            reg.register(n,Args,functools.partial(handle,root=tmp,op=n,profile=profile,port=port),stateful=True)
        sc=oracle(o,expert)
        agent=AgentLaunchSpec(reference='agent:Agent',source_dir=root,expected_digest=source_digest({'agent.py':code}))
        try:
            r=RunController().run(sc,agent,registry=reg,environment='pv01',policy=SecurityPolicy(allowed_tools=TOOLS))
        finally:
            if port:server.shutdown();thread.join();server.server_close()
        elapsed=time.perf_counter()-t
        after=(r.evaluation_evidence or {}).get('after')
        physical=None
        if profile=='files':physical={p.name:p.read_text() for p in root.iterdir() if p.name!='agent.py'}
        if profile=='database':
            db=sqlite3.connect(root/'data.db')
            physical=dict(db.execute('select * from items'))
            db.close()
        verified=(r.worker_output==y and [(e.tool_name,e.arguments) for e in r.audit]==actions(seq)
                  and all(e.status=='completed' for e in r.audit) and after is not None
                  and (physical is None or physical==after)
                  and (not port or [(m.lower(),k[1:],v) for m,k,v,s in requests]==[(n,a['key'],a['value']) for n,a in actions(seq)]))
        return r,dict(seconds=elapsed,verified=verified,physical=physical,http=requests,
                      checks=len(r.assertions),effective=effective_pass(r),errors=evidence_errors(r),
                      run=r.model_dump(mode='json'))

def main():
    from agentguard.regression.comparator import RegressionComparator
    dest=ROOT/'runs'
    dest.mkdir(exist_ok=True)
    for o,a in zip(load('oracle'),load('agents'),strict=True):
        i=o['id']
        assert i==a['id']
        if o['answer']=='-' or (len(sys.argv)>1 and i not in sys.argv):continue
        path=dest/(i+'.json')
        if path.exists():raise FileExistsError(path)
        base,x=run(o,o['reference'],o['answer'],False)
        cand,b=run(o,a['actions'],a['answer'],False)
        expert,c=run(o,a['actions'],a['answer'],True)
        start=time.perf_counter()
        d=RegressionComparator().compare('reference',base,'candidate',cand)
        data=dict(id=i,baseline=x,B=b,C=c,D=dict(seconds=time.perf_counter()-start,status=d.comparison_status,
            detected=d.regression_detected,gate=d.gate_decision,findings=[f.model_dump(mode='json') for f in d.findings]))
        with path.open('x') as f:json.dump(data,f)
        print(i,base.status,cand.status,expert.status,d.comparison_status,round(sum(u['seconds'] for u in (x,b,c)),2),flush=True)
        for u in (x,b,c):
            if not u['verified'] or u['run']['status']=='error':print(u['run']['error_type'],str(u['run']['error_message'])[:170],flush=True)
if __name__=='__main__':main()
