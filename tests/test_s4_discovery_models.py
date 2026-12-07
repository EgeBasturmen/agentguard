"""Independent synthetic inventory expectations, never a production discoverer."""
from copy import deepcopy
import pytest

pytestmark = pytest.mark.unit


def inventory():
    return dict(schema_version=1,source_fingerprint='a'*64,manifest_digest='b'*64,
        adapters=[dict(id='agentguard.inventory',version='1.0.0')],config={},
        evidence=[dict(id='ev-main',source_fingerprint='a'*64,scope_digest='c'*64,
                       origin='declared',authority='customer_reported')],
        agents=[dict(id='agent-main',kind='definition',evidence=['ev-main'])],
        findings=[dict(id='finding-main',kind='entrypoint',subject='agent-main',
                       evidence=['ev-main'],origin='declared',verification='unverified',
                       authority='customer_reported',value={'count':1})],
        coverage=[dict(id='scope-main',area='framework',status='unsupported',reason='No analyzer in core')])


def test_canonical_roundtrip_and_order_independent_identity():
    from agentguard.discovery.models import Inventory
    raw=inventory();raw['agents'].append(dict(id='agent-other',kind='definition',evidence=['ev-main']))
    first=Inventory.model_validate(raw)
    raw['agents'].reverse()
    assert Inventory.model_validate_json(first.model_dump_json()).content_digest()==first.content_digest()
    assert Inventory.model_validate(raw).content_digest()==first.content_digest()


@pytest.mark.parametrize('value',[True,1.0,'1',2])
def test_version_is_strict_and_forward_versions_fail_closed(value):
    from agentguard.discovery.models import Inventory
    raw=inventory();raw['schema_version']=value
    with pytest.raises(ValueError):Inventory.model_validate(raw)


@pytest.mark.parametrize('change',['extra','duplicate','dangling','edge','subject','source','instance','no-evidence','nan'])
def test_invalid_inventory_relationships_fail_closed(change):
    from agentguard.discovery.models import Inventory
    raw=inventory()
    if change=='extra':raw['timestamp']='not semantic'
    elif change=='duplicate':raw['agents']*=2
    elif change=='dangling':raw['agents'][0]['evidence']=['missing']
    elif change=='edge':raw['edges']=[dict(id='edge-main',source='agent-main',target='missing',kind='handoff',evidence=['ev-main'])]
    elif change=='subject':raw['findings'][0]['subject']='missing'
    elif change=='source':raw['evidence'][0]['source_fingerprint']='d'*64
    elif change=='instance':raw['agents'][0].update(kind='instance',definition='missing')
    elif change=='no-evidence':raw['findings'][0]['evidence']=[]
    else:raw['findings'][0]['value']={'number':float('nan')}
    with pytest.raises(ValueError):Inventory.model_validate(raw)


def test_numeric_identity_is_not_coerced():
    from agentguard.discovery.models import Inventory
    hashes=[]
    for value in (1,1.0,True,'1',None):
        raw=inventory();raw['findings'][0]['value']={'value':value}
        hashes.append(Inventory.model_validate(raw).content_digest())
    assert len(set(hashes))==5


def test_provenance_dimensions_and_conflict_are_independent():
    from agentguard.discovery.models import Inventory
    raw=inventory();raw['findings'][0]['verification']='conflicting'
    checked=Inventory.model_validate(raw)
    assert checked.findings[0].origin=='declared'
    raw['findings'][0].update(evidence=[],status='unknown')
    assert Inventory.model_validate(raw).findings[0].status=='unknown'


def test_payload_depth_and_count_are_bounded():
    from agentguard.discovery.models import Inventory
    for changed in ('payload','depth','count'):
        raw=inventory()
        if changed=='payload':raw['config']={'data':'x'*262144}
        elif changed=='count':raw['findings']=[dict(raw['findings'][0],id='f'+str(i)) for i in range(1001)]
        else:
            value={}
            for _ in range(110):value={'nested':value}
            raw['config']=value
        with pytest.raises(ValueError):Inventory.model_validate(raw)


def test_request_and_revision_contracts_reject_extra_fields_and_wrong_project():
    from agentguard.discovery.models import DiscoveryRequest,DiscoveryRevision
    with pytest.raises(ValueError):DiscoveryRequest(connection='a'*32,runner_id='b'*32,request_key='c'*32,allow_execution=True)
    binding=dict(project='a'*32,connection='b'*32,connection_fingerprint='c'*64,source_fingerprint='d'*64,
        manifest_digest='e'*64,source_inspection='f'*32,runner_id='1'*32,workspace_id='2'*64,session='3'*32,
        request='4'*32,scope_digest='5'*64,adapters=[dict(id='agentguard.inventory',version='1.0.0')])
    raw=dict(schema_version=1,record_id='6'*32,project='a'*32,operation='7'*32,binding=binding,content_digest='8'*64,parts=['9'*32])
    checked=DiscoveryRevision.model_validate(raw)
    assert DiscoveryRevision.model_validate_json(checked.model_dump_json())==checked
    for version in (True,1.0,'1',2):
        with pytest.raises(ValueError):DiscoveryRevision.model_validate(dict(raw,schema_version=version))
    with pytest.raises(ValueError):DiscoveryRevision.model_validate(dict(raw,project='b'*32))
    raw['binding']['adapters']*=2
    with pytest.raises(ValueError):DiscoveryRevision.model_validate(raw)
