"""Functional recovery must not use host scheduling as its success oracle."""
import pytest
pytestmark=pytest.mark.integration


@pytest.mark.parametrize('mode',['cancel','rollback'])
def test_functional_recovery_is_independent_of_host_cache_elapsed(tmp_path,monkeypatch,mode):
    from scripts.sprint1_verification_support import secure_fixture_directory
    import agentguard.management.delivery as delivery
    from agentguard.management.cache import EvidenceCache
    import test_s2_delivery_recovery as functional
    secure_fixture_directory(tmp_path)
    # Model a valid cache read descheduled for four host seconds. Production
    # correctly rejects this elapsed budget; a functional state-machine fixture
    # must explicitly choose its own clock, not depend on the host default.
    host=[0.0];original=EvidenceCache.delivery
    monkeypatch.setattr(delivery.deliver_pending,'__kwdefaults__',
                        dict(delivery.deliver_pending.__kwdefaults__,clock=lambda:host[0]))
    def descheduled(self,*a,**kw):
        result=original(self,*a,**kw);host[0]+=4;return result
    monkeypatch.setattr(EvidenceCache,'delivery',descheduled)
    if mode=='cancel':functional.test_real_report_recovery_preserves_effect_and_gate_contracts(tmp_path,monkeypatch,'cancel')
    else:functional.test_transaction_rollback_before_reply_is_safe_to_retry(tmp_path,monkeypatch)


def test_functional_schedule_still_honors_explicit_request_expiry(monkeypatch):
    import sys,threading
    from concurrent.futures import ThreadPoolExecutor
    from s2_transport_support import FunctionalRecovery,endpoint
    from agentguard.management.client import Client,RPCTransportError
    from test_s2_delivery_recovery import TOKEN
    control=FunctionalRecovery('explicit_deadline');control.install(monkeypatch,sys.modules[__name__])
    entered=threading.Event()
    with endpoint('timeout',entered) as (url,received),ThreadPoolExecutor(1) as pool:
        future=pool.submit(Client(url,TOKEN).request,'/api/runner/finish',{},timeout=.5)
        timer=control.timers.get(timeout=5)
        assert entered.wait(5)
        control.expire(timer)
        with pytest.raises(RPCTransportError):future.result(5)
        assert len(received)==1 and control.rpc[0]['code']=='RPC_TRANSPORT_UNVERIFIED'


def test_functional_schedule_is_scoped_and_redacts_error(monkeypatch):
    import types,json
    import agentguard.management.delivery as delivery
    import agentguard.management.client as client
    import agentguard.management.rpc_deadline as rpc
    from s2_transport_support import FunctionalRecovery
    original=delivery.deliver_pending;request=client.Client.request
    clock=client.time;rpc_clock=rpc.time;threads=rpc.threading
    consumer=types.SimpleNamespace(deliver_pending=original)
    control=FunctionalRecovery('redaction')
    with monkeypatch.context() as scope:
        control.install(scope,consumer)
        def failure():raise ValueError('SECRET_PRIVATE_EVIDENCE')
        with pytest.raises(AssertionError) as caught:control.checked(failure)
        assert 'SECRET_PRIVATE_EVIDENCE' not in str(caught.value)
        assert json.loads(str(caught.value))['error']['exception_class']=='ValueError'
    assert delivery.deliver_pending is original and client.Client.request is request
    assert client.time is clock and rpc.time is rpc_clock and rpc.threading is threads
