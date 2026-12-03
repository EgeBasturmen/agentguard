"""Safe installed-wheel probe diagnostics preserve refusal without leaking private RPCs."""
import json,pytest
from scripts import phase7_wheel_probe as probe
from agentguard.management.client import Client,RPCTransportError
pytestmark=pytest.mark.unit
SECRET='private-fixture-value-not-for-output'

def receipt():return dict(id='job',project='project',state='completed',gate_decision='BLOCK',cleanup_status='not_required',authorizes_release=False,delivery_accepted=True,private_value=SECRET)
def expected():return dict(id='job',project='project')

def test_complete_bound_preflight_remains_nonbehavioral():
 value=receipt();assert probe.require_preflight(value,expected(),[]) is value

@pytest.mark.parametrize('change',['state','gate','identity','missing','malformed'])
def test_preflight_refusal_remains_failed_and_diagnostic_is_private(change):
 value=receipt()
 if change=='state':value['state']='error'
 if change=='gate':value['gate_decision']='ALLOW'
 if change=='identity':value['id']='different-job'
 if change=='missing':value=None
 if change=='malformed':value['state']={'private':SECRET}
 with pytest.raises(RuntimeError) as error:probe.require_preflight(value,expected(),[dict(stage='heartbeat',outcome='error',code='RPC_TRANSPORT_UNVERIFIED')])
 message=str(error.value);assert SECRET not in message and 'different-job' not in message
 data=json.loads(message);assert data['code']=='PREFLIGHT_RECEIPT_UNVERIFIED' and not data['verified'];assert data['rpc'][-1]['stage']=='heartbeat'

def test_client_trace_omits_private_request_and_response(monkeypatch):
 calls=[]
 def request(self,path,body=None,**kw):calls.append(1);return dict(cancel=False,lease=SECRET,report={'private':SECRET})
 monkeypatch.setattr(Client,'request',request);client=probe.ProbeClient('http://127.0.0.1:8766');result=client.request('/api/runner/heartbeat',{'lease':SECRET})
 assert result['lease']==SECRET and len(calls)==1
 assert SECRET not in json.dumps(client.probe_events) and client.probe_events==[dict(stage='heartbeat',outcome='response_received',cancel=False)]

def test_failed_rpc_is_reported_once_without_retry_or_exception_message(monkeypatch):
 calls=[]
 def request(self,path,body=None,**kw):calls.append(1);raise RPCTransportError()
 monkeypatch.setattr(Client,'request',request);client=probe.ProbeClient('http://127.0.0.1:8766')
 with pytest.raises(RPCTransportError):client.request('/api/runner/heartbeat',{'lease':SECRET})
 assert len(calls)==1 and client.probe_events==[dict(stage='heartbeat',outcome='error',exception_class='RPCTransportError',code='RPC_TRANSPORT_UNVERIFIED',classified_status=502)]
 assert SECRET not in json.dumps(client.probe_events)

def test_unknown_exception_text_never_enters_probe_diagnostics(monkeypatch):
 def request(self,path,body=None,**kw):raise ValueError(SECRET)
 monkeypatch.setattr(Client,'request',request);client=probe.ProbeClient('http://127.0.0.1:8766')
 with pytest.raises(ValueError):client.request('/api/runner/claim',{})
 assert client.probe_events==[dict(stage='claim',outcome='error',exception_class='unexpected')]
 assert SECRET not in json.dumps(client.probe_events)
