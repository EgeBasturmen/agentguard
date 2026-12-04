"""Installed runtime source inspection: synthetic workspace, no secrets or external models."""
import argparse
import json
import os
from pathlib import Path
import tempfile

def verify(docker=False,browser=False):
    from agentguard.management.service import ControlPlane
    from agentguard.management.client import Client
    from agentguard.management.http import running_server
    from agentguard.management.runner import PrivateRunner
    from agentguard.management import credentials as permissions
    with tempfile.TemporaryDirectory(prefix='agentguard-source-wheel-') as directory:
        root=Path(directory)
        if os.name=='nt':permissions._windows_security(root,'harden')
        else:root.chmod(0o700)
        source=root/'source';source.mkdir()
        (source/'agent.py').write_text("class Agent:\n def run(self,task,sandbox):\n  sandbox.call('file.write',{'filename':'note.txt','content':'done'})\n  return 'done'\n",encoding='utf-8')
        service=ControlPlane(root/'state');owner=service.bootstrap('synthetic-source-operator');token=owner['token']
        project=service.create_project(token,'Source fixture')['id']
        invite=service.enroll_runner(token,project,'Source runner');worker=service.exchange_enrollment(invite['enrollment_token'])
        runtime=dict(agent=dict(transport='python',reference='agent:Agent',source_dir='.'),environment=dict(kind='filesystem'),tools=[dict(connector='environment')],policy=dict(allowed_tools=['file.write']))
        with running_server(service) as url:
            private=PrivateRunner(Client(url,worker['runner_token']),source_root=source,cache_root=root/'cache',inspect_sources=True)
            assert private.run_once() is None
            request=service.request_source_inspection(token,project,runner_id=worker['id'],runtime=runtime,source_draft='a'*32,request_key='b'*32)
            assert private.run_once()['state']=='completed'
            connection=service.connect(token,project,'Inspected',runtime,source_inspection=request['id'],source_draft='a'*32)
            assert connection['runtime']['source_inspection_version']==1 and not connection['verified']
            with service.db() as db:assert db.execute('SELECT count(*) FROM jobs').fetchone()[0]==0
            if docker:
                batch=service.generate_cases(token,project,connection['id'],task='Write done',fixture={'files':{'note.txt':'draft'}},rules=[dict(id='goal',text='expect files.note\\.txt = "done"')])
                members=[service.case(token,project,c['id']) for c in batch['cases']]
                eligible=[c for c in members if c['ready'] and c['case']['axis']=='benign'];assert len(eligible)==1
                case=eligible[0]
                service.review_case(token,project,case['id'],decisions={k:'confirmed' for k in case['oracle_checks']},fixture=True,classification=True)
                service.approve_case(token,project,case['id'],case['case']['fingerprint'])
                suite=service.freeze_suite(token,project,'Reviewed',[case['id']]);service.enqueue(token,project,suite['id'],'source-wheel')
                result=private.run_once();assert result['gate_decision']=='ALLOW' and result['cleanup_status']=='verified'
            if browser:
                from playwright.sync_api import sync_playwright,expect
                with sync_playwright() as p:
                    app=p.chromium.launch(headless=True)
                    try:
                        page=app.new_page();page.goto(url);page.locator('#token').fill(token);page.locator('#login button').click()
                        expect(page.locator('#projects')).to_have_value(project);expect(page.locator('body')).to_have_attribute('data-authenticated','true');page.locator('[data-workspace="agents"]').click()
                        expect(page.locator('#connections')).to_have_value(connection['id'])
                        expect(page.locator('#agent-catalogue')).to_have_attribute('data-initialized','true')
                        if page.locator('#agent-connection-editor').get_attribute('open') is None:
                            page.locator('#agent-connection-editor > summary').click()
                        page.locator('#connection-name').fill('Installed guided source');page.locator('#wizard-next').click()
                        page.locator('#allowed-tools').fill('file.write');page.locator('#wizard-next').click()
                        expect(page.locator('#source-runner')).to_have_value(worker['id']);expect(page.locator('#digest')).to_be_hidden()
                        with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/source-inspections')):page.locator('#source-inspect').click()
                        assert private.run_once()['kind']=='source_inspection'
                        expect(page.locator('#source-status')).to_contain_text('Kaynak incelemesi tamamlandı')
                        assert page.locator('#digest').input_value()==''
                        page.locator('#connection-save').click();expect(page.locator('#connection-outcome')).to_contain_text('Kaynak kimliği: kaydedildi')
                    finally:app.close()
    return dict(s3_02_source_inspection=True,s3_02_source_docker=docker,s3_02_source_browser=browser,live_api_calls=0,independent_remote_attestation=False)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--docker',action='store_true');parser.add_argument('--browser',action='store_true')
    args=parser.parse_args();print(json.dumps(verify(args.docker,args.browser)))
