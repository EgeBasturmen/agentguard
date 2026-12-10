"""Allowlisted projection of already registered contracts. No remote discovery."""
import hashlib
from agentguard.integrations.tools import ToolContract, OpenAPIConnector
from agentguard.integrations.http import Endpoint
from agentguard.discovery.models import bounded_json


def opaque(value):return hashlib.sha256(value.encode()).hexdigest()


def contract_inventory(runtime):
    result=[];coverage=[]
    for config in runtime.get('tools',[]):
        contracts=[];methods={}
        if config.get('contract') is not None:
            contract=ToolContract.model_validate(config['contract']);contract.fingerprint()
            contracts=[contract]
        elif config.get('connector')=='openapi' and config.get('document') is not None:
            # discover(document) only parses the pinned document. Never invoke or
            # construct a user endpoint; no DNS or request_json is used here.
            connector=OpenAPIConnector(Endpoint('https://metadata.invalid'))
            contracts=connector.discover(config['document'])
            methods={name:op.method.upper() for name,op in connector.operations.items()}
        elif config.get('connector')=='mcp':coverage.append('registered_mcp_contract_missing_no_remote_discovery')
        elif config.get('connector')!='environment':coverage.append('registered_contract_unavailable')
        for contract in contracts:
            schema=contract.input_schema
            parameters=[dict(name_digest=opaque(name),type=value.get('type') if value.get('type') in {'string','integer','number','boolean','object','array','null'} else 'unknown',required=name in schema.get('required',[])) for name,value in sorted(schema.get('properties',{}).items()) if isinstance(value,dict)]
            row=dict(tool_digest=opaque(contract.name),contract_digest=contract.fingerprint(),
                     origin='contract',definition=False,registration=True,parameters=parameters,
                     permission='declared_only',version='1.0.0',
                     potential_operation=contract.effect_type if contract.effect_type in {'read','write','delete','mixed'} else 'unknown')
            if row['potential_operation']!='unknown':row['category']='contract.'+row['potential_operation']
            if contract.name in methods:
                method=methods[contract.name];operation='read' if method=='GET' else 'delete' if method=='DELETE' else 'write'
                row.update(http_method=method,potential_operation=operation,category='http.'+operation)
            # Descriptions, field names, URLs, defaults, examples and raw schema
            # are deliberately absent. Hashes are not encryption or a DLP guarantee.
            result.append(row)
    value=dict(findings=result,coverage=sorted(set(coverage)))
    bounded_json(value)
    return value
