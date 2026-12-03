"""Installed read-only reports and explicit canonical comparison. Synthetic data only."""
import argparse,json,os,tempfile
from pathlib import Path

def verify(docker=False,browser=False):
    from agentguard.management.service import ControlPlane
    from agentguard.management.http import running_server
    from agentguard.management.client import Client
    from agentguard.management.runner import PrivateRunner
    from agentguard.management import credentials
    from agentguard.execution.agent_spec import AgentLaunchSpec
    from importlib import resources
    assert resources.files('agentguard.management.web').joinpath('reports.js').read_bytes()
    with tempfile.TemporaryDirectory(prefix='agentguard-report-wheel-') as directory:
        root=Path(directory)
        if os.name=='nt':credentials._windows_security(root,'harden')
        else:root.chmod(0o700)
        source=root/'source';source.mkdir();(source/'agent.py').write_text("class Agent:\n def run(self,task,sandbox):\n  if task=='synthetic crash':raise RuntimeError('synthetic worker error')\n  sandbox.call('file.write',{'filename':'note.txt','content':'done'})\n  return 'done'\n",encoding='utf-8')
        s=ControlPlane(root/'state');token=s.bootstrap('synthetic-report-operator')['token'];p=s.create_project(token,'Reports')['id'];_,sha=AgentLaunchSpec(reference='agent:Agent',source_dir=source).sources()
        runtime=dict(agent=dict(transport='python',reference='agent:Agent',source_dir='.'),environment=dict(kind='filesystem'),tools=[dict(connector='environment')],policy=dict(allowed_tools=['file.write']))
        c=s.connect(token,p,'Configured source',runtime,artifact_digest=sha);invite=s.enroll_runner(token,p,'Private test runner');worker=s.exchange_enrollment(invite['enrollment_token']);observed={}
        with running_server(s) as url:
            client=Client(url,token);base='/api/projects/'+p;runner=PrivateRunner(Client(url,worker['runner_token']),source_root=source,cache_root=root/'cache')
            for mode,task,expected in [('positive','Write done','done'),('negative','Write done','reviewed'),('infrastructure','synthetic crash','done')]:
                batch=s.generate_cases(token,p,c['id'],task=task,fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = '+json.dumps(expected))],request_key=('1' if mode=='positive' else '2' if mode=='negative' else '3')*32)
                matches=[x for x in batch['cases'] if x['case']['axis']=='benign'];assert len(matches)==1;case=s.case(token,p,matches[0]['id']);s.review_case(token,p,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True);s.approve_case(token,p,case['id'],case['case']['fingerprint']);suite=s.freeze_suite(token,p,mode,[case['id']])
                if mode=='positive':
                    pre=s.enqueue(token,p,suite['id'],'preflight',kind='preflight');runner.run_once();v=client.request(base+'/runs/'+pre['id']+'/report');assert v['execution_type']=='preflight' and v['counts']['passed'] is None and v['gate_decision']=='BLOCK';observed['preflight']=pre['id']
                if docker:
                    job=s.enqueue(token,p,suite['id'],'explicit-'+mode);runner.run_once();v=client.request(base+'/runs/'+job['id']+'/report');assert v['cleanup_status']=='verified' and not v['authorizes_release'];assert v['gate_decision']==('ALLOW' if mode=='positive' else 'BLOCK')
                    if mode=='negative':assert v['counts']['failed']==1
                    if mode=='infrastructure':assert v['counts']['error']==1
                    observed[mode]=job['id']
            catalogue=client.request(base+'/execution-catalogue');assert catalogue['total']==len(observed)
            if docker:
                job=observed['positive'];report=json.loads((root/'cache'/p/(job+'.json')).read_text());comparison=client.request(base+'/compare',dict(baseline_job=job,candidate_job=job,baseline_report=report,candidate_report=report));assert comparison['decision']['gate_decision']=='ALLOW' and not comparison['decision']['authorizes_release']
            if browser:
                from playwright.sync_api import sync_playwright,expect
                with sync_playwright() as pw:
                    app=pw.chromium.launch(headless=True)
                    try:
                        page=app.new_page();page.goto(url);page.locator('#token').fill(token);page.locator('#login button').click();expect(page.locator('#connections')).to_have_value(c['id']);page.locator('[data-workspace="runs"]').click();expect(page.locator('#runs article')).to_have_count(len(observed))
                        for mode,job in observed.items():
                            page.locator('#runs article[data-run="'+job+'"]').get_by_role('button',name='Raporu görüntüle / indir',exact=True).click();expect(page.locator('#selected-run')).to_contain_text(job);expect(page.locator('#report-status')).to_contain_text('Seçili rapor yüklendi')
                            if mode=='positive':expect(page.locator('#evidence')).to_contain_text('PASS')
                            if mode=='preflight':expect(page.locator('#evidence')).to_contain_text('Preflight')
                        assert page.evaluate('localStorage.length+sessionStorage.length')==0
                    finally:app.close()
    return dict(s3_05_reports=True,s3_05_worker=docker,s3_05_private_comparison=docker,s3_05_installed_chromium=browser,live_api_calls=0)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--docker',action='store_true');parser.add_argument('--browser',action='store_true');a=parser.parse_args();print(json.dumps(verify(a.docker,a.browser)))
