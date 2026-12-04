"""Workspace overview reuses authorities without starting work or hiding unknowns."""
import hashlib,json,pytest
from agentguard.management.store import AccessError
from scripts.sprint1_verification_support import secure_fixture_directory
from test_phase7_workflow import setup_project
from test_s3_reports import observed_job
pytestmark=pytest.mark.integration

@pytest.fixture(autouse=True)
def private_root(tmp_path):secure_fixture_directory(tmp_path)

def test_empty_overview_has_exact_record_counts_without_behavioral_success(tmp_path):
 s,o,p=setup_project(tmp_path);v=s.workspace_overview(o,p)
 assert v['schema_version']==1 and v['project']['id']==p
 assert not v['authorizes_release'] and not v['agent_invoked'] and not v['external_pilot_verified']
 for name in ['connections','scenarios','runs','suites','runners']:assert v[name]['state']=='available' and v[name]['total']==0
 assert v['runs']['recent']==[] and v['next_steps'][0]['view']=='agents'
 assert 'security_score' not in json.dumps(v)

def test_overview_review_counts_and_recent_results_come_from_existing_authorities(tmp_path):
 s,o,p,j,raw=observed_job(tmp_path);catalogue=s.scenario_catalogue(o,p);v=s.workspace_overview(o,p)
 assert v['connections']['total']==1 and v['suites']['total']==1 and v['runs']['total']==1
 assert v['scenarios']['total']==catalogue['total'];assert v['scenarios']['approved']==sum(x['status']=='approved' for x in catalogue['items'])
 assert v['scenarios']['review_required']==sum(x['status'] in {'draft','reviewed','stale'} for x in catalogue['items'])
 assert v['runs']['recent'][0]['id']==j['id'] and v['runs']['recent'][0]['gate_decision']=='ALLOW'
 assert v['runs']['recent'][0]['authorizes_release'] is False
 assert v['runners']['items'][0]['status']['local_process']=='not_reported'

def test_overview_missing_repository_is_unknown_not_zero_or_approved(tmp_path):
 s,o,p,j,raw=observed_job(tmp_path);s.scenario_repository_path(p).unlink();v=s.workspace_overview(o,p)
 assert v['scenarios']['state']=='unavailable' and v['scenarios']['total'] is None and v['scenarios']['approved'] is None
 assert not v['authorizes_release'] and all(x['view']!='run_automatically' for x in v['next_steps'])

def test_real_http_overview_get_does_not_dispatch_reconcile_or_write_business_db(tmp_path,monkeypatch):
 import threading
 from agentguard.management.http import make_server
 from agentguard.management.client import Client
 s,o,p,j,raw=observed_job(tmp_path);calls=[]
 def forbidden(*a,**k):calls.append(1);raise AssertionError('read route invoked writer')
 for name in ['_reconcile','purge_expired','claim','recover_job','approve_case','enqueue']:monkeypatch.setattr(s,name,forbidden)
 before=hashlib.sha256(s.db_path.read_bytes()).hexdigest();server=make_server(s);server.service_actions=lambda:None;thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 try:
  value=Client('http://127.0.0.1:'+str(server.server_port),o).request('/api/projects/'+p+'/workspace-overview');assert value['project']['id']==p and not value['authorizes_release']
 finally:server.shutdown();server.server_close();thread.join(timeout=5)
 assert not calls and hashlib.sha256(s.db_path.read_bytes()).hexdigest()==before

@pytest.mark.parametrize('mode',['other_project','other_tenant','revoked','expired'])
def test_overview_authorization_is_current_and_project_bound(tmp_path,mode):
 s,o,p=setup_project(tmp_path);token=o;target=p
 if mode=='other_project':
  s.add_member(o,p,'restricted','viewer');token=s.issue_key(o,p,'restricted',['project:read'])['token'];target=s.create_project(o,'Other')['id']
 elif mode=='other_tenant':token=s.create_workspace(o,'separate-reader','Other workspace')['token']
 else:
  s.add_member(o,p,'restricted','viewer');key=s.issue_key(o,p,'restricted',['project:read']);token=key['token']
  if mode=='revoked':s.revoke_key(o,p,key['key_id'])
  else:
   with s.db() as db:db.execute('UPDATE keys SET expires=? WHERE id=?',(s.clock()-1,key['key_id']))
 with pytest.raises(AccessError):s.workspace_overview(token,target)


def test_overview_viewer_cannot_infer_private_runner_inventory(tmp_path):
 from test_phase7_queue import runner
 s,o,p=setup_project(tmp_path);runner(s,o,p);s.add_member(o,p,'limited','viewer');key=s.issue_key(o,p,'limited',['project:read'])
 v=s.workspace_overview(key['token'],p);assert v['runners']['total'] is None and v['runners']['state']=='unavailable' and v['runners']['items']==[]
 assert not v['permissions']['can_manage_runners'] and not v['permissions']['can_run']


def test_overview_corrupt_repository_is_unavailable_without_success_counts(tmp_path):
 s,o,p,j,raw=observed_job(tmp_path);path=s.scenario_repository_path(p);path.write_bytes(b'invalid isolated repository')
 v=s.workspace_overview(o,p);assert v['scenarios']['state']=='unavailable' and v['scenarios']['approved'] is None
 assert v['authorizes_release'] is False


def test_overview_cannot_rehydrate_hidden_case_value_through_context_labels(tmp_path):
 secret='synthetic-private-mail@example.test';s,o,p,j,raw=observed_job(tmp_path,label=secret);s.set_data_policy(o,p,retention_days=1,redact_fields=['email'])
 v=s.workspace_overview(o,p);assert secret not in json.dumps(v)
 assert v['connections']['total']==1 and v['authorizes_release'] is False


def test_overview_http_rejects_unsupported_query_without_projection(tmp_path):
 from agentguard.management.http import dispatch
 s,o,p=setup_project(tmp_path)
 with pytest.raises(AccessError):dispatch(s,'GET','/api/projects/'+p+'/workspace-overview',o,{},dict(limit=['1']))


def test_overview_runner_authorization_is_the_authoritative_dimension_not_a_redacted_header(tmp_path):
 s,o,p,j,raw=observed_job(tmp_path);canonical=s.runners(o,p);v=s.workspace_overview(o,p)
 assert len(canonical)==1 and len(v['runners']['items'])==1
 assert v['runners']['items'][0]['status']['authorization_state']==canonical[0]['status']['authorization']
