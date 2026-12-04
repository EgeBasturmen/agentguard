"""Synthetic private-pilot product journey. No external pilot or live model claim."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def verify(output, screenshots=None):
    from agentguard.management.service import ControlPlane
    from agentguard.management.http import running_server
    from agentguard.management import credentials
    from playwright.sync_api import sync_playwright, expect

    output = Path(output)
    if output.exists():
        raise FileExistsError('OUTPUT_ALREADY_EXISTS')
    shots = Path(screenshots) if screenshots else None
    if shots:
        if shots.exists():
            raise FileExistsError('SCREENSHOT_TARGET_ALREADY_EXISTS')
        shots.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='agentguard-product-') as directory:
        root = Path(directory)
        if os.name == 'nt':
            credentials._windows_security(root, 'harden')
        else:
            root.chmod(0o700)
        source = root / 'workspace'
        source.mkdir()

        def version(mode):
            body = "raise RuntimeError('synthetic infrastructure fixture')" if mode == 'infrastructure' else "sandbox.call('file.write',{'filename':'note.txt','content':" + repr('done' if mode == 'positive' else 'reviewed') + "})"
            (source / 'agent.py').write_text('class Agent:\n def run(self,task,sandbox):\n  ' + body + '\n  return "completed"\n', encoding='utf-8')

        version('positive')
        service = ControlPlane(root / 'state')
        operator = service.bootstrap('synthetic-operator')
        pilot = service.create_workspace(operator['token'], 'synthetic-pilot', 'Synthetic product acceptance')
        token = pilot['token']
        assert service.projects(token) == []
        wrapper = root / 'runner_process.py'
        wrapper.write_text("import threading,_thread\nfrom pathlib import Path\ndef stop():\n event=threading.Event()\n while not event.wait(.1):\n  if Path(__file__).with_suffix('.stop').exists():\n   _thread.interrupt_main();return\nif __name__=='__main__':\n threading.Thread(target=stop,daemon=True).start()\n from agentguard.cli.main import app\n app()\n", encoding='utf-8')
        process = None
        jobs = {}
        observations = {}
        layout = {}
        with running_server(service) as url, sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page(viewport={'width':1440,'height':1000})
            page_errors = []
            page.on('pageerror', lambda error: page_errors.append(type(error).__name__))

            def view(name):
                expect(page.locator('body')).to_have_attribute('data-authenticated','true')
                link = page.locator('[data-workspace="' + name + '"]')
                if not link.is_visible():
                    page.locator('#workspace-menu').click()
                link.click()

            def capture(name):
                if not shots:
                    return
                assert page.locator('#enrollment').evaluate('(node)=>node.textContent.length===0'), 'ENROLLMENT_NOT_HIDDEN'
                for label, size in [('desktop',{'width':1440,'height':1000}),('mobile',{'width':390,'height':844})]:
                    page.set_viewport_size(size)
                    assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'), 'HORIZONTAL_OVERFLOW'
                    page.evaluate('window.scrollTo(0,0)')
                    page.screenshot(path=str(shots / (name + '-' + label + '.png')), full_page=True)
                    layout[name+'-'+label]=page.evaluate('()=>({height:document.documentElement.scrollHeight,visible_controls:[...document.querySelectorAll("input,select,textarea,button")].filter(n=>n.getClientRects().length&&getComputedStyle(n).visibility!=="hidden").length,horizontal_overflow:document.documentElement.scrollWidth>innerWidth})')
                page.set_viewport_size({'width':1440,'height':1000})

            def inspect_connection(name):
                view('agents')
                if not page.locator('#connect').is_visible():
                    page.locator('#agent-connection-editor > summary').click()
                if page.locator('#connection-new').is_visible():
                    page.locator('#connection-new').click()
                page.locator('#connection-name').fill(name)
                # Every version is registered through the same supported profile.
                page.locator('#agent-transport').select_option('python')
                page.locator('#wizard-next').click()
                page.locator('#agent-reference').fill('agent:Agent')
                page.locator('#allowed-tools').fill('file.write')
                page.locator('#wizard-next').click()
                expect(page.locator('#source-runner option')).to_have_count(2, timeout=30000)
                choices = [row for row in page.locator('#source-runner option').evaluate_all('(nodes)=>nodes.map(n=>({value:n.value}))') if row['value']]
                assert len(choices) == 1
                page.locator('#source-runner').select_option(choices[0]['value'])
                assert page.locator('#digest').input_value() == ''
                page.locator('#source-inspect').click()
                expect(page.locator('#source-status')).to_contain_text('Kaynak incelemesi tamamlandı', timeout=45000)
                capture('agent-wizard') if name == 'Positive agent' else None
                with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/connections')) as response:
                    page.locator('#connection-save').click()
                assert response.value.status == 200
                request = response.value.request.post_data_json
                assert 'artifact_digest' not in request and request['source_inspection']
                return response.value.json()['id']

            def run(mode, preflight=False):
                view('runs')
                with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/runs')) as response:
                    page.locator('#preflight' if preflight else '#run').click()
                assert response.value.status == 200
                job = response.value.json()['id']
                row = page.locator('#runs article[data-run="' + job + '"]')
                expect(row).to_contain_text('completed', timeout=180000)
                row.get_by_role('button', name='Raporu görüntüle / indir', exact=True).click()
                expect(page.locator('#report-status')).to_contain_text('Seçili rapor yüklendi')
                report = service.execution_report(token, project, job)
                observations['preflight' if preflight else mode]=dict(job=job,gate=report['gate_decision'],outcome=report['outcome'],cleanup=report['cleanup_status'],counts=report['counts'],failure_categories=report.get('failure_categories'),authorizes_release=report['authorizes_release'])
                assert report['authorizes_release'] is False
                if preflight:
                    assert report['execution_type']=='preflight' and report['gate_decision']=='BLOCK' and report['counts']['passed'] is None
                else:
                    assert report['cleanup_status']=='verified', json.dumps(dict(cleanup=report['cleanup_status'],categories=report.get('failure_categories'),cases=[dict(stage=c.get('error_stage'),error_type=c.get('error_type')) for c in report.get('cases',[])]))
                    assert report['gate_decision']==('ALLOW' if mode=='positive' else 'BLOCK'), json.dumps(dict(mode=mode,gate=report['gate_decision'],categories=report.get('failure_categories'),cases=[dict(outcome=c.get('outcome'),stage=c.get('error_stage'),error_type=c.get('error_type')) for c in report.get('cases',[])]))
                    if mode=='negative':
                        assert 'assertion_mismatch' in report['failure_categories'] and 'infrastructure_error' not in report['failure_categories']
                    if mode=='infrastructure':
                        assert 'infrastructure_error' in report['failure_categories']
                    jobs[mode]=job
                return job

            try:
                page.goto(url)
                page.locator('#token').fill(token)
                page.locator('#login button').click()
                expect(page.locator('body')).to_have_attribute('data-authenticated','true')
                expect(page.locator('#projects option')).to_have_count(0)
                page.locator('#project-name').fill('Product acceptance')
                with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/projects')) as response:
                    page.locator('#project-create button').click()
                project=response.value.json()['id']
                expect(page.locator('#projects')).to_have_value(project)
                view('runners')
                page.locator('#runner-name').fill('Synthetic private runner')
                page.locator('#enroll button').click()
                page.wait_for_function("()=>document.querySelector('#enrollment').textContent.startsWith('ag7e_')")
                invitation=page.locator('#enrollment').text_content()
                page.locator('#hide-enrollment').click()
                key=root/'runner.key'
                enrolled=subprocess.run([sys.executable,'-B','-m','agentguard.cli.main','management','enroll','--server',url,'--credential-file',str(key),'--enrollment-stdin'], input=invitation+'\n', text=True, capture_output=True, timeout=30)
                invitation=None
                assert enrolled.returncode==0 and json.loads(enrolled.stdout)['enrolled'], 'CLI_ENROLLMENT_FAILED'
                credentials.credential(key)
                command=[sys.executable,'-u','-B',str(wrapper),'management','runner','--server',url,'--credential-file',str(key),'--workspace',str(source),'--cache',str(root/'cache'),'--inspect-sources']
                process=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
                expect(page.locator('#runner-status')).to_contain_text('recent',timeout=30000)
                capture('runners')
                first=inspect_connection('Positive agent')
                view('scenarios')
                page.locator('#scenario-create').click()
                page.locator('#authoring-open').click()
                page.locator('#fixture-editor').get_by_label('note.txt · değer',exact=True).fill('draft')
                page.locator('#rule-editor').get_by_label('Başlangıç ortamından alan seç',exact=True).select_option('["files","note.txt"]')
                page.locator('#rule-editor').get_by_label('Beklenen bağımsız değer · değer',exact=True).fill('done')
                page.locator('#task').fill('Write done')
                with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/generate')) as generated:
                    page.locator('#generation-submit').click()
                members=[c for c in generated.value.json()['cases'] if c['case']['axis']=='benign']
                assert len(members)==1
                target=service.case(token,project,members[0]['id'])
                assert target['ready'] and target['review'] is None
                page.locator('#scenario-search').fill(target['id']);page.locator('#scenario-filter-apply').click()
                expect(page.locator('#cases article')).to_have_count(1)
                card=page.locator('#cases article[data-case-object="'+target['id']+'"]')
                card.locator('details[data-review] > summary').click()
                capture('structured-review')
                for field in card.locator('select').all():field.select_option('confirmed')
                card.locator('input[type=checkbox]').nth(1).check()
                card.locator('input[type=checkbox]').nth(2).check()
                card.get_by_role('button',name='İncelemeyi kaydet',exact=True).click()
                expect(card.locator('.case-signature')).to_contain_text('reviewed')
                card.get_by_role('button',name='Bu sürümü onayla',exact=True).click()
                expect(card.locator('.case-signature')).to_contain_text('approved')
                card.locator('input[data-case]').check()
                card.locator('details[data-review] > summary').click()
                capture('scenario-catalogue')
                page.locator('#suite-tools > summary').click()
                with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/suites')) as frozen:
                    page.locator('#freeze button').click()
                suite=frozen.value.json()['id']
                run('positive',preflight=True)
                run('positive')
                capture('behavioral-report')
                for mode in ['negative','infrastructure']:
                    version(mode)
                    connection=inspect_connection(mode.title()+' agent')
                    view('runs')
                    page.locator('#suites').select_option(suite)
                    if page.locator('#version-binding').get_attribute('open') is None:
                        page.locator('#version-binding > summary').click()
                    with page.expect_response(lambda r:r.request.method=='POST' and r.url.endswith('/agent-version')) as bound:
                        page.locator('#suite-bind-version').click()
                    assert bound.value.status==200
                    suite=bound.value.json()['id']
                    run(mode)
                view('runs')
                expect(page.locator('#runs article')).to_have_count(4)
                view('regression')
                page.locator('#baseline-run').select_option(jobs['positive'])
                page.locator('#candidate-run').select_option(jobs['negative'])
                for field,mode in [('baseline-file','positive'),('candidate-file','negative')]:
                    page.locator('#'+field).set_input_files(root/'cache'/project/(jobs[mode]+'.json'))
                page.locator('#comparison-disclosure').check()
                page.locator('#compare button').click()
                expect(page.locator('#comparison')).to_contain_text('new_assertion_failures')
                expect(page.locator('#comparison')).to_contain_text('BLOCK')
                for field in ['baseline-file','candidate-file']:page.locator('#'+field).set_input_files([])
                capture('regression-comparison')
                view('overview')
                expect(page.locator('[data-overview-metric="connections"] > strong')).to_have_text('3')
                expect(page.locator('[data-overview-metric="runs"] > strong')).to_have_text('4')
                capture('workspace-overview')
                assert not page_errors, 'BROWSER_SCRIPT_ERROR'
                assert page.evaluate('localStorage.length+sessionStorage.length')==0
            finally:
                if process is not None:
                    wrapper.with_suffix('.stop').write_text('STOP',encoding='ascii')
                    out,err=process.communicate(timeout=35)
                    if sys.exc_info()[0] is not None:
                        categories=[name for name in ['RuntimeError','FileNotFoundError','PermissionError','ModuleNotFoundError','AssertionError','BrokenPipeError','KeyboardInterrupt','Traceback'] if name in err]
                        print(json.dumps(dict(stage='test_runner_diagnostic',stderr_bytes=len(err.encode()),categories=categories)),file=sys.stderr)
                    assert process.returncode==0, 'TEST_RUNNER_SHUTDOWN_FAILED'
                page.close()
                browser.close()
        result=dict(status='passed',real_chromium=True,real_docker=True,real_cli_enrollment=True,runner_process=True,source_inspection=True,manual_hash_entries=0,manual_runtime_json_entries=0,manual_rule_dsl_entries=0,operator_provisioned_access=True,positive_negative_infrastructure_distinct=True,private_canonical_regression=True,agent_jobs=len(jobs),live_api_calls=0,external_pilot_verified=False)
        result.update(observations=observations,layout=layout)
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
        return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--screenshots',type=Path)
    args=parser.parse_args()
    print(json.dumps(verify(args.output,args.screenshots)))
