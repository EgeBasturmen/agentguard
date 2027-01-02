"""Installed workspace surfaces and optional full synthetic product acceptance."""
import argparse
import importlib.util
from importlib import resources
import json
import os
from pathlib import Path
import tempfile
import sys
import time


def verify(docker=False, browser=False):
    start = time.monotonic()
    print('AG_PROBE overview 0.00', file=sys.stderr, flush=True)
    from agentguard.management.service import ControlPlane
    from agentguard.management.http import running_server
    from agentguard.management import credentials
    assert 'prepareShell' in resources.files('agentguard.management.web').joinpath('workspace.js').read_text(encoding='utf-8')
    with tempfile.TemporaryDirectory(prefix='agentguard-workspace-wheel-') as directory:
        root=Path(directory)
        if os.name=='nt':credentials._windows_security(root,'harden')
        else:root.chmod(0o700)
        service=ControlPlane(root/'state');owner=service.bootstrap('synthetic-workspace-operator')
        project=service.create_project(owner['token'],'Installed workspace')['id']
        result=service.workspace_overview(owner['token'],project)
        assert result['connections']['total']==0 and result['scenarios']['total']==0
        assert not result['authorizes_release'] and not result['agent_invoked']
        if browser:
            from playwright.sync_api import sync_playwright,expect
            with running_server(service) as url,sync_playwright() as pw:
                app=pw.chromium.launch(headless=True)
                try:
                    page=app.new_page();page.goto(url);page.locator('#token').fill(owner['token']);page.locator('#login button').click()
                    expect(page.locator('#workspace-overview')).to_be_visible()
                    expect(page.locator('[data-overview-metric="connections"]')).to_contain_text('0')
                    assert page.evaluate('localStorage.length+sessionStorage.length')==0
                    # Reuse Chromium, never the operator context or its storage.
                    page.close()
                    print(f'AG_PROBE overview_ready {time.monotonic()-start:.2f}', file=sys.stderr, flush=True)
                    if docker:
                        path=Path(__file__).with_name('check_s3_product_ui.py')
                        spec=importlib.util.spec_from_file_location('installed_product_acceptance',path)
                        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
                        accepted=module.verify(root/'product.json', browser=app)
                        assert accepted['real_docker'] and accepted['real_cli_enrollment'] and accepted['private_canonical_regression']
                finally:app.close()
    return dict(s3_06_workspace=True,s3_06_installed_chromium=browser,s3_06_product_journey=docker and browser,live_api_calls=0,external_pilot_verified=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--docker',action='store_true');parser.add_argument('--browser',action='store_true')
    args=parser.parse_args();print(json.dumps(verify(args.docker,args.browser)))
