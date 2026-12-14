"""Conservative byte-only Python analysis. Never imports customer modules.

This internal producer stage returns allowlisted metadata, not runtime evidence.
Callers must supply authenticated snapshot bytes and isolate parsing in a worker.
"""
import ast
import hashlib
import time

ANALYZER_VERSION = '1.0.0'
# Exact qualified APIs only; an import alone is never a construction site.
RULES = {
    'langgraph.graph.StateGraph': 'langgraph',
    'langchain.agents.create_agent': 'langchain',
    'agents.Agent': 'openai_agents',
    'crewai.Agent': 'crewai',
    'autogen_agentchat.agents.AssistantAgent': 'autogen',
    'google.adk.agents.Agent': 'google_adk',
}
ROOTS = {'langgraph': 'langgraph', 'langchain': 'langchain',
         'agents': 'openai_agents', 'crewai': 'crewai',
         'autogen_agentchat': 'autogen', 'google.adk': 'google_adk'}
MODELS = {'openai.OpenAI':'openai', 'openai.AsyncOpenAI':'openai',
          'langchain_openai.ChatOpenAI':'openai', 'anthropic.Anthropic':'anthropic',
          'google.genai.Client':'google_genai'}
PROTOCOLS = {'mcp.ClientSession':'mcp','mcp.server.fastmcp.FastMCP':'mcp',
             'fastmcp.FastMCP':'mcp',
             'agentguard.integrations.tools.OpenAPIConnector':'openapi',
             'agentguard.integrations.tools.MCPConnector':'mcp'}


class StaticLimitError(ValueError):
    def __init__(self):
        super().__init__('DISCOVERY_ANALYSIS_LIMIT')


def opaque(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def analyze_files(files, *, reference, budget_seconds=5, topology=True):
    """Analyze explicit files only. No path access, eval, or literal disclosure.

    Module-level bindings are interpreted in source order. Nested scopes are
    inventoried as definitions but not treated as resolved construction sites.
    """
    if type(budget_seconds) not in (int, float) or not 0 < budget_seconds <= 5:
        raise StaticLimitError()
    if len(files) > 128 or any(type(v) is not bytes or len(v) > 1024*1024 for v in files.values()) or sum(map(len, files.values())) > 8*1024*1024:
        raise StaticLimitError()
    deadline = time.monotonic() + budget_seconds
    findings, coverage = [], []
    content_digests = {opaque(name):hashlib.sha256(data).hexdigest() for name,data in files.items()}
    nodes = 0
    definitions = {}
    trees = {}
    entry_targets = []
    local_modules = {name[:-3].replace('/', '.').removesuffix('.__init__') for name in files if name.endswith('.py')}

    def check():
        if time.monotonic() >= deadline:
            raise StaticLimitError()

    def gap(file_id, reason):
        item = dict(file_digest=file_id, reason=reason)
        if item not in coverage:
            coverage.append(item)

    def emit(kind, file_id, node, **value):
        check()
        if len(findings) >= 1000:
            raise StaticLimitError()
        findings.append(dict(kind=kind, file_digest=file_id, content_digest=content_digests[file_id], line=node.lineno,
                             end_line=node.end_lineno, rule_version=ANALYZER_VERSION,
                             rule_id=value.pop('rule_id','python.'+kind),
                             **value))

    for name, data in sorted(files.items()):
        check()
        file_id = opaque(name)
        if not name.endswith('.py'):
            gap(file_id, 'non_python_source')
            continue
        try:
            tree = ast.parse(data)
        except (SyntaxError, UnicodeError, ValueError):
            gap(file_id, 'syntax_unsupported')
            continue
        except (RecursionError, MemoryError):
            raise StaticLimitError() from None
        tree.lineno=1;tree.end_lineno=data.count(b'\n')+1
        trees[name] = tree
        emit('module', file_id, tree, symbol_digest=opaque(name))
        pending = [(tree, 0)]
        while pending:
            check()
            node, depth = pending.pop()
            nodes += 1
            if nodes > 100000 or depth > 100:
                raise StaticLimitError()
            pending.extend((child, depth+1) for child in ast.iter_child_nodes(node))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                emit('definition', file_id, node, symbol_digest=opaque(name+':'+node.name+':'+str(node.lineno)),
                     definition_type='class' if isinstance(node, ast.ClassDef) else 'function',
                     **{'async': isinstance(node, ast.AsyncFunctionDef)})
                if node.decorator_list:
                    gap(file_id, 'decorator_semantics_unresolved')
                    for decorator in node.decorator_list:
                        # Do not serialize decorator arguments or execute them.
                        emit('decorator',file_id,decorator,syntax_digest=opaque(ast.dump(decorator,include_attributes=False)))
                module = name[:-3].replace('/', '.')
                if node in tree.body and not node.decorator_list:
                    definitions[module+'.'+node.name]=(file_id,node)
                    definitions['symbol.'+opaque(name+':'+node.name+':'+str(node.lineno))]=(file_id,node)
        aliases = {}
        factories = {}

        def qualified(node):
            if isinstance(node, ast.Name):
                return aliases.get(node.id)
            if isinstance(node, ast.Attribute):
                base = qualified(node.value)
                return base + '.' + node.attr if base else None
            return None

        for statement in tree.body:
            check()
            if isinstance(statement, (ast.Import, ast.ImportFrom)):
                if isinstance(statement, ast.ImportFrom) and statement.level:
                    gap(file_id, 'relative_import_unresolved')
                    aliases.clear()
                    continue
                for alias in statement.names:
                    target = ((statement.module or '') + '.' + alias.name if isinstance(statement, ast.ImportFrom) else alias.name)
                    if alias.name == '*':
                        gap(file_id, 'wildcard_import_unresolved')
                        aliases.clear()
                        continue
                    local = alias.asname or (alias.name if isinstance(statement, ast.ImportFrom) else alias.name.split('.')[0])
                    local_target = any(target == module or target.startswith(module+'.') for module in local_modules)
                    aliases[local] = ('local.' if local_target else '') + (target if alias.asname or isinstance(statement, ast.ImportFrom) else target.split('.')[0])
                    emit('import', file_id, statement, module_digest=opaque(target))
                    if local_target:
                        gap(file_id, 'local_module_resolution_partial')
                        continue
                    for prefix, framework in ROOTS.items():
                        if target == prefix or target.startswith(prefix + '.'):
                            emit('dependency', file_id, statement, framework=framework)
                continue
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                aliases.pop(statement.name, None)
                aliases[statement.name]='symbol.'+opaque(name+':'+statement.name+':'+str(statement.lineno))
                if (isinstance(statement,ast.FunctionDef) and not statement.decorator_list
                    and not (statement.args.posonlyargs or statement.args.args or statement.args.kwonlyargs or statement.args.vararg or statement.args.kwarg)
                    and len(statement.body)==1 and isinstance(statement.body[0],ast.Return)
                    and isinstance(statement.body[0].value,ast.Call)):
                    factories[aliases[statement.name]]=statement.body[0].value
                gap(file_id, 'nested_scope_resolution_unsupported')
                continue
            if isinstance(statement, (ast.Assign, ast.AnnAssign, ast.Expr)):
                value = statement.value
                deferred = (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp, ast.IfExp, ast.BoolOp, ast.NamedExpr)
                conditional = value is not None and any(isinstance(n, deferred) for n in ast.walk(value))
                reflection = value is not None and any(isinstance(n,ast.Call) and
                    (isinstance(n.func,ast.Name) and n.func.id in {'exec','eval','__import__','getattr','setattr','globals','locals','vars'}
                     or qualified(n.func) in {'importlib.import_module','builtins.exec','builtins.eval','builtins.setattr'}) for n in ast.walk(value))
                if reflection:
                    gap(file_id,'dynamic_binding_unresolved');conditional=True
                if conditional:
                    gap(file_id, 'conditional_or_deferred_expression')
                    aliases.clear()
                for call in ast.walk(value) if value is not None and not conditional else ():
                    if isinstance(call, ast.Call):
                        target = qualified(call.func)
                        emit('call',file_id,call,target_digest=(target.removeprefix('symbol.') if target.startswith('symbol.') else opaque(target)) if target else None,resolved=target is not None)
                        if target in RULES:
                            emit('construction', file_id, call, framework=RULES[target], rule_id=target)
                        elif target in MODELS:
                            emit('model_configuration',file_id,call,provider=MODELS[target],rule_id=target,
                                 model_literal=any(k.arg in {'model','model_name'} and isinstance(k.value,ast.Constant) for k in call.keywords))
                        elif target in PROTOCOLS:
                            emit('protocol_signal',file_id,call,protocol=PROTOCOLS[target],rule_id=target)
                        elif target in factories and not call.args and not call.keywords and qualified(factories[target].func) in RULES:
                            returned=factories[target]
                            rule=qualified(returned.func)
                            emit('construction',file_id,call,framework=RULES[rule],rule_id=rule,
                                 via_factory=True,factory_return_line=returned.lineno)
                        else:
                            gap(file_id, 'call_target_or_factory_unresolved')
                targets = statement.targets if isinstance(statement, ast.Assign) else ([statement.target] if isinstance(statement, ast.AnnAssign) else [])
                resolved = qualified(value)
                for target in targets:
                    for variable in ast.walk(target):
                        if isinstance(variable, ast.Name):
                            aliases.pop(variable.id, None)
                            if isinstance(target, ast.Name) and resolved:
                                aliases[target.id] = resolved
                continue
            # Branches, deletion, loops, try and reflection can invalidate aliases.
            aliases.clear()
            gap(file_id, 'control_flow_resolution_unsupported')
        if name[:-3].replace('/', '.') == reference.split(':')[0]:
            entry_targets.append((file_id,aliases.get(reference.split(':')[-1])))
        gap(file_id, 'runtime_behavior_unobserved')
    for file_id,target in entry_targets:
        definition=definitions.get(target.removeprefix('local.') if target else '')
        if definition:
            definition_file,node=definition
            emit('entrypoint',definition_file,node,**{'async':isinstance(node,ast.AsyncFunctionDef)})
        else:
            gap(file_id,'entrypoint_resolution_unverified')
    from agentguard.discovery.tool_python import analyze_tools
    analyze_tools(trees, emit, gap, check)
    if topology:
        from agentguard.discovery.topology_python import analyze_topology
        analyze_topology(trees, emit, gap, check, reference)
    result = dict(analyzer='agentguard.static_python', version=ANALYZER_VERSION,
                  findings=findings, coverage=coverage)
    from agentguard.discovery.models import bounded_json
    bounded_json(result)
    return result


def build_inventory(files, *, reference, binding, config, isolated=False, runtime=None):
    """Bind byte-derived facts to an existing operation; no authority escalation.

    Uses the existing inventory adapter envelope until analyzer negotiation is
    integrated. The versioned analyzer identity is explicit on each finding.
    """
    from agentguard.execution.agent_spec import source_digest
    from agentguard.discovery.models import Inventory
    if source_digest(files) != binding['source_fingerprint']:
        raise ValueError('SOURCE_CHANGED')
    topology=any(a['id']=='agentguard.python_topology' and a['version']=='1.0.0' for a in binding['adapters'])
    if isolated:
        from agentguard.discovery.worker import bounded_analyze
        analyzed = bounded_analyze(files, reference=reference,topology=topology, **({'runtime':runtime} if runtime is not None else {}))
    else:
        analyzed = analyze_files(files, reference=reference,topology=topology)
    evidence, findings, agents, capabilities, edges = [], [], [], [], []
    topology_evidence={};bindings=[];resources=[]
    def entity_budget():
        if len(findings)+len(agents)+len(capabilities)+len(edges)>1000:raise StaticLimitError()
    for index, row in enumerate(analyzed['findings']):
        key = 'static_' + str(index)
        ev = 'evidence_' + str(index)
        evidence.append(dict(id=ev, source_fingerprint=binding['source_fingerprint'],
                             scope_digest=binding['scope_digest'], origin='static',
                             authority='customer_reported', file_digest=row['file_digest'],
                             line=row['line']))
        findings.append(dict(id=key, kind='python.'+row['kind'], origin='static',
                             verification='structurally_validated', authority='customer_reported',
                             evidence=[ev], value=dict(row, analyzer=analyzed['analyzer'])))
        # Only the registered entrypoint is identified as an agent definition.
        # Arbitrary Python definitions are never promoted into agents.
        if row['kind'] == 'entrypoint' and not topology:
            agents.append(dict(id='entrypoint_'+str(index), kind='definition',
                               integration_profile='python', evidence=[ev]))
        if row['kind'] == 'tool_definition':
            capabilities.append(dict(id='tool_'+row['tool_digest'],kind='tool',dimension='potential',evidence=[ev],
                                     properties=dict(symbol_digest=row['tool_digest'],parameters=row['parameters'],
                                                     definition=True,registration=False)))
        if row['kind'] == 'capability':
            category=row['category']; family=category.split('.')[0]
            kind='memory' if family=='memory' else 'retrieval' if family in {'retrieval','vector','embedding'} else 'model' if family=='model' else 'side_effect' if family in {'filesystem','database','messaging','financial','identity','code','browser','http'} and not category.endswith('.read') else 'resource'
            capabilities.append(dict(id='potential_'+str(index),kind=kind,dimension='potential',evidence=[ev],
                properties=dict(category=category,tool_digest=row['tool_digest'],rule_id=row['rule_id'],rule_version=row['tool_rule_version'])))
        if row['kind']=='topology_node':
            identity='node_'+row['site_digest'];topology_evidence[identity]=ev
            agents.append(dict(id=identity,kind=row['node_kind'],definition='node_'+row['definition_digest'] if row['definition_digest'] else None,integration_profile='python',evidence=[ev]))
            findings[-1]['subject']=identity
        elif row['kind']=='topology_edge':
            eid='edge_'+str(index)
            edges.append(dict(id=eid,source='node_'+row['source'],target='node_'+row['target'],kind=row['relation'],status='potential',evidence=[ev]))
            findings[-1]['subject']=eid
        elif row['kind']=='topology_tool':bindings.append((row,ev))
        elif row['kind']=='topology_resource':resources.append((row,ev))
        elif row['kind'] in {'topology_configuration','topology_intervention'}:findings[-1]['subject']='node_'+row['agent']
        entity_budget()
    registered={r['tool_digest'] for r in analyzed['findings'] if r['kind']=='tool_registration'}
    for c in capabilities:
        if c['kind']=='tool':c['properties']['registration']=c['properties']['symbol_digest'] in registered
    for edge in edges:
        edge['evidence']=sorted(set(edge['evidence']+[topology_evidence[edge['source']],topology_evidence[edge['target']]]))
    original=list(capabilities);seen=set()
    for row,ev in bindings:
        agent='node_'+row['agent'];tool=row['tool_digest']
        for cap in original:
            if (cap['properties'].get('symbol_digest') or cap['properties'].get('tool_digest'))!=tool:continue
            cid='bound_'+opaque(cap['id']+':'+row['agent'])
            if cid in seen:continue
            seen.add(cid)
            capabilities.append(dict(cap,id=cid,agent=agent,evidence=sorted(set(cap['evidence']+[ev,topology_evidence[agent]]))))
            entity_budget()
    for row,ev in resources:
        cid='resource_'+opaque(row['resource_digest']+':'+row['agent'])
        if cid in seen:continue
        seen.add(cid)
        capabilities.append(dict(id=cid,kind=row['resource_kind'],agent='node_'+row['agent'],dimension='potential',evidence=[ev],properties=dict(resource_digest=row['resource_digest'],rule_id=row['rule_id'])))
        entity_budget()
    # Exposure along a static relation is a potential destination capability,
    # never a claimed observed transfer, escalation or policy violation.
    for edge in edges:
        if edge['kind'] not in {'handoff','delegation','sequence','conditional','parallel'}:continue
        categories=sorted({c['properties'].get('category') for c in capabilities if c.get('agent')==edge['target'] and c['kind']=='side_effect' and c['properties'].get('category')})
        for category in categories:
            relevant=[c for c in capabilities if c.get('agent')==edge['target'] and c['properties'].get('category')==category]
            refs=sorted(set(edge['evidence']+[e for c in relevant for e in c['evidence']]))
            findings.append(dict(id='transition_'+str(len(findings)),kind='python.topology_effect_transfer',subject=edge['id'],origin='static',verification='structurally_validated',authority='customer_reported',evidence=refs,
                value=dict(category=category,dimension='potential',effect_observed=False,transfer_observed=False,rule_version='1.0.0')))
            entity_budget()
    if runtime is not None:
        from agentguard.discovery.contracts import contract_inventory
        projected=analyzed['contracts'] if isolated else contract_inventory(runtime)
        for index,row in enumerate(projected['findings']):
            ev='contract_evidence_'+str(index); cid='contract_tool_'+str(index)
            evidence.append(dict(id=ev,source_fingerprint=binding['source_fingerprint'],scope_digest=binding['scope_digest'],origin='contract',authority='customer_reported'))
            capabilities.append(dict(id=cid,kind='tool',dimension='potential',evidence=[ev],properties=row))
            findings.append(dict(id='contract_finding_'+str(index),subject=cid,kind='contract.tool',origin='contract',verification='structurally_validated',authority='customer_reported',evidence=[ev],value=row))
        for reason in projected['coverage']:analyzed['coverage'].append(dict(reason=reason))
        from agentguard.discovery.contracts import opaque as contract_opaque
        for index,name in enumerate(runtime.get('policy',{}).get('allowed_tools',[])):
            ev='permission_evidence_'+str(index)
            evidence.append(dict(id=ev,source_fingerprint=binding['source_fingerprint'],scope_digest=binding['scope_digest'],origin='declared',authority='customer_reported'))
            capabilities.append(dict(id='permission_'+str(index),kind='tool',dimension='declared_permission',evidence=[ev],properties=dict(tool_digest=contract_opaque(name),enforcement_verified=False)))
    # Keep coverage bounded even for many files with identical unresolved classes.
    reasons = sorted({row['reason'] for row in analyzed['coverage']})
    coverage = [dict(id='boundary_'+str(index), area='static_python', status='unknown', reason=reason)
                for index, reason in enumerate(reasons)]
    if not coverage:
        coverage = [dict(id='boundary_empty', area='static_python', status='unknown', reason='no_python_source')]
    return Inventory.model_validate(dict(schema_version=1, source_fingerprint=binding['source_fingerprint'],
        manifest_digest=binding['manifest_digest'], adapters=binding['adapters'], config=config,
        evidence=evidence, findings=findings, agents=agents,edges=edges, capabilities=capabilities, coverage=coverage)).canonical()
