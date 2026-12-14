"""Versioned, byte-AST topology. References are potential static relations only.

No source evaluation/imports, graph execution, name/literal disclosure or runtime
instance fabrication. Unresolved bindings never become guessed graph edges.
"""
import ast
import math
from dataclasses import dataclass
from hashlib import sha256

VERSION='1.0.0'
AGENTS={'agents.Agent':'openai_agents','crewai.Agent':'crewai',
 'google.adk.agents.Agent':'google_adk','google.adk.agents.LlmAgent':'google_adk',
 'autogen_agentchat.agents.AssistantAgent':'autogen','langchain.agents.create_agent':'langchain'}
GROUPS={'google.adk.agents.SequentialAgent':('google_adk','sequence'),
 'google.adk.agents.ParallelAgent':('google_adk','parallel'),
 'autogen_agentchat.teams.RoundRobinGroupChat':('autogen','sequence'),
 'autogen_agentchat.teams.SelectorGroupChat':('autogen','routing'),
 'autogen_agentchat.teams.Swarm':('autogen','routing'),
 'crewai.Crew':('crewai','crew'),
 'langchain_core.runnables.RunnableSequence':('langchain','sequence'),
 'langchain_core.runnables.RunnableParallel':('langchain','parallel')}
GROUPS['agentguard.sdk.TeamPlan']=('generic','sequence')
RESOURCES={'autogen_core.memory.ListMemory':'memory',
 'langgraph.checkpoint.memory.InMemorySaver':'memory','langgraph.checkpoint.memory.MemorySaver':'memory',
 'langgraph.store.memory.InMemoryStore':'memory',
 'langchain_core.chat_history.InMemoryChatMessageHistory':'memory',
 'langchain_openai.ChatOpenAI':'model','openai.OpenAI':'model','openai.AsyncOpenAI':'model',
 'autogen_ext.models.openai.OpenAIChatCompletionClient':'model',
 'langchain_community.retrievers.BM25Retriever':'retrieval'}
RESOURCE_FIELDS={'autogen_agentchat.agents.AssistantAgent':{'memory','model_client'},
 'autogen_agentchat.teams.SelectorGroupChat':{'model_client'},
 'langchain.agents.create_agent':{'checkpointer','store'}}
MODEL_FIELDS={'agents.Agent':{'model'},'langchain.agents.create_agent':{'model'},
 'crewai.Agent':{'llm'},'google.adk.agents.Agent':{'model'},'google.adk.agents.LlmAgent':{'model'}}
FRAMEWORKS={**AGENTS,**{api:value[0] for api,value in GROUPS.items()},'langgraph.graph.StateGraph':'langgraph','langchain_core.runnables.RunnableLambda':'langchain'}

def opaque(value):return sha256(value.encode()).hexdigest()

@dataclass(frozen=True)
class Ref:
    kind:str
    identity:str
    api:str=''

def analyze_topology(trees,emit,gap,check,reference):
    candidates={}
    for name in trees:candidates.setdefault(name[:-3].replace('/','.').removesuffix('.__init__'),[]).append(name)
    modules={module:names[0] for module,names in candidates.items() if len(names)==1}
    definitions={};node_refs={};exports={};processing=set();completed=set();graph_nodes={};pending_edges=[]
    shared={};emitted_edges=set();task_agents={};edge_records=[];invalid_refs=set();approval_defs=set();plan_defs={};poisoned=set();uncertain_modules=set()
    def site(name,node):return opaque(name+':'+str(node.lineno)+':'+str(node.col_offset))
    def local(api):return any(api==m or api.startswith(m+'.') for m in candidates)
    def unknown(name,reason):gap(opaque(name),'topology_'+reason)
    for names in candidates.values():
        if len(names)>1:
            for name in names:unknown(name,'ambiguous_local_module')
    def fact(kind,name,node,**value):emit('topology_'+kind,opaque(name),node,topology_rule_version=VERSION,**value)
    def define(name,node,api,local_ref=None):
        identity=local_ref.identity if local_ref else opaque('api:'+api)
        if identity not in node_refs:
            fact('node',name,node,node_kind='definition',site_digest=identity,
                 definition_digest=None,role='callable' if local_ref else 'external_type',
                 framework=FRAMEWORKS.get(api,'generic'),rule_id=api or 'python.registered_callable')
            node_refs[identity]=Ref('definition',identity,api)
        return identity
    def construct(name,node,api,role='agent',definition=None):
        identity=site(name,node)
        if identity not in node_refs:
            d=define(name,node,api,definition)
            fact('node',name,node,node_kind='construction',site_digest=identity,definition_digest=d,
                 column=node.col_offset,role=role,framework=FRAMEWORKS.get(api,'generic'),rule_id=api or 'python.registered_constructor')
            node_refs[identity]=Ref('site',identity,api)
        return node_refs[identity]
    def edge(name,node,source,target,kind):
        if not isinstance(source,Ref) or not isinstance(target,Ref) or source.kind!='site' or target.kind!='site':
            unknown(name,'relationship_unresolved');return
        key=(source.identity,target.identity,kind)
        if key in emitted_edges:return
        emitted_edges.add(key)
        edge_records.append((name,node,source,target,kind))
    def escape(env,name):
        # Unknown calls may mutate passed/shared list and object aliases. Do not
        # reuse an earlier registration snapshot after such a call.
        uncertain_modules.add(name)
        for key,item in list(env.items()):
            if isinstance(item,tuple):env[key]=None
            elif isinstance(item,Ref) and item.kind not in {'definition'}:
                invalid_refs.add(item.identity);env[key]=None
        unknown(name,'mutable_binding_escaped')
    def qualified(node,env):
        if isinstance(node,ast.Name):
            result=env.get(node.id)
            if isinstance(result,Ref) and result.identity in invalid_refs:return None
            if isinstance(result,str) and any(result==p or result.startswith(p+'.') for p in poisoned):return None
            return result
        if isinstance(node,ast.Attribute):
            parent=qualified(node.value,env)
            if isinstance(parent,str):
                result=parent+'.'+node.attr
                if any(result==p or result.startswith(p+'.') for p in poisoned):return None
                resolved=exports.get(result,result)
                return None if isinstance(resolved,Ref) and resolved.identity in invalid_refs else resolved
            if isinstance(parent,Ref):return (parent,node.attr)
        return None
    def collection(node,env,name):
        if isinstance(node,(ast.List,ast.Tuple)):return tuple(value(x,env,name) for x in node.elts)
        if isinstance(node,ast.Name) and isinstance(env.get(node.id),tuple):return env[node.id]
        if isinstance(node,ast.Call):
            result=value(node,env,name)
            if isinstance(result,tuple) and all(isinstance(x,Ref) or isinstance(x,tuple) and len(x)==2 and isinstance(x[0],Ref) for x in result):return result
        return None
    def keyword(node,name):return next((k.value for k in node.keywords if k.arg==name),None)
    def mapping(node):
        if not isinstance(node,ast.Dict) or any(not isinstance(k,ast.Constant) or type(k.value) not in (str,int,float,bool,type(None)) for k in node.keys):return None
        keys=[k.value for k in node.keys]
        if any(type(k) is float and not math.isfinite(k) for k in keys) or len(set(keys))!=len(keys):return None
        return dict(zip(keys,node.values))
    def configured_definition(node,env):
        fields=mapping(node)
        if fields is None:return None
        agent=mapping(fields.get('agent'));ref=agent.get('reference') if agent else None
        if not isinstance(ref,ast.Constant) or type(ref.value) is not str or ':' not in ref.value:return None
        module,symbol=ref.value.split(':',1)
        item=exports.get(module+'.'+symbol)
        if item is None and module in modules:
            for d,(file,definition) in definitions.items():
                if file==modules[module] and definition.name==symbol:
                    candidate=env.get(symbol)
                    if isinstance(candidate,Ref) and candidate.identity==d:item=candidate
        return item if isinstance(item,Ref) and item.kind=='definition' else None
    def relation_list(name,node,env,source,items,kind):
        if items is None:unknown(name,'relationship_unresolved');return
        for item in items:
            if isinstance(item,tuple) and len(item)==2 and isinstance(item[0],Ref) and item[0].kind=='site':edge(name,node,source,item[0],item[1])
            else:edge(name,node,source,item,kind)
    def bind_resource(name,node,agent,key,resource):
        items=resource if isinstance(resource,tuple) else (resource,)
        for ref in items:
            if not isinstance(ref,Ref) or ref.kind not in {'memory','model','retrieval'}:
                unknown(name,'resource_binding_unresolved');continue
            fact('resource',name,node,agent=agent.identity,resource_digest=ref.identity,resource_kind=ref.kind,rule_id=ref.api)
            if ref.kind=='memory':shared.setdefault(ref.identity,[]).append((agent,name,node))
    def value(node,env,name):
        check()
        if node is None:return None
        if isinstance(node,(ast.List,ast.Tuple)):return collection(node,env,name)
        if isinstance(node,(ast.Name,ast.Attribute)):return qualified(node,env)
        if isinstance(node,ast.BinOp) and isinstance(node.op,ast.BitOr):
            left=value(node.left,env,name);right=value(node.right,env,name)
            if all(isinstance(x,Ref) and x.kind=='site' for x in (left,right)):
                edge(name,node,left,right,'sequence');return right
            unknown(name,'composition_unresolved');return None
        if not isinstance(node,ast.Call):return None
        target=qualified(node.func,env)
        if isinstance(node.func,ast.Name) and node.func.id in {'exec','eval','__import__','getattr','setattr','globals','locals','vars'} or target in {'importlib.import_module','builtins.exec','builtins.eval','builtins.setattr'}:
            env.clear();unknown(name,'dynamic_binding_unresolved');return None
        if isinstance(target,tuple):
            owner,method=target
            if owner.kind=='site' and method=='as_tool' and owner.api=='agents.Agent':
                enabled=keyword(node,'is_enabled')
                if enabled is None and len(node.args)>3:enabled=node.args[3]
                if isinstance(enabled,ast.Constant) and enabled.value is False:
                    unknown(name,'declared_disabled_delegation');return None
                if enabled is not None and not (isinstance(enabled,ast.Constant) and enabled.value is True):
                    unknown(name,'dynamic_delegation_enablement');return None
                return (owner,'delegation')
            if owner.api=='langgraph.graph.StateGraph' and owner.kind=='site':
                if method=='add_node' and len(node.args)>=2:
                    label=node.args[0];action=value(node.args[1],env,name)
                    if isinstance(label,ast.Constant) and type(label.value) is str and isinstance(action,Ref) and action.kind in {'definition','site'}:
                        if action.kind=='definition':
                            file,definition=definitions[action.identity];define(file,definition,'',action)
                            action=construct(name,node,'',role='workflow_node',definition=action)
                        labels=graph_nodes.setdefault(owner.identity,{})
                        if label.value in labels:labels[label.value]=None;unknown(name,'duplicate_graph_label')
                        else:labels[label.value]=action
                    else:unknown(name,'graph_node_unresolved')
                elif method in {'add_edge','add_conditional_edges'}:
                    pending_edges.append((owner,name,node,method,dict(env)))
                elif method=='compile':
                    for key in ('checkpointer','store'):
                        expression=keyword(node,key)
                        if expression is not None:bind_resource(name,node,owner,key,value(expression,env,name))
                    return None  # Compiled runtime type is not the mutable builder.
                else:escape(env,name);unknown(name,'graph_operation_unresolved')
                return owner
            escape(env,name);unknown(name,'method_relationship_unresolved');return None
        if not isinstance(target,str):
            if isinstance(target,Ref) and target.kind=='definition' and target.identity in definitions:
                file,definition=definitions[target.identity]
                if (file==name and isinstance(definition,ast.FunctionDef) and not definition.decorator_list
                    and not getattr(definition,'type_params',[])
                    and not (definition.args.posonlyargs or definition.args.args or definition.args.kwonlyargs or definition.args.vararg or definition.args.kwarg)
                    and not node.args and not node.keywords and len(definition.body)==1 and isinstance(definition.body[0],ast.Return)):
                    expression=definition.body[0].value
                    if isinstance(expression,(ast.Name,ast.List,ast.Tuple)) and not any(isinstance(n,ast.Call) for n in ast.walk(expression)):
                        items=collection(expression,env,name)
                        if items is not None and all(isinstance(x,Ref) and x.kind=='site' for x in items):
                            # Pure local return syntax, not a Python function call.
                            # Other factories/closures remain outside this profile.
                            unknown(name,'pure_local_factory_scope_partial')
                            return items
                if isinstance(definition,ast.ClassDef) and file[:-3].replace('/','.')+':'+definition.name==reference:
                    return construct(name,node,'',definition=target)
            escape(env,name);unknown(name,'call_target_unresolved');return None
        if local(target):unknown(name,'local_call_unresolved');escape(env,name);return None
        if target in RESOURCES:return Ref(RESOURCES[target],site(name,node),target)
        if target in {'agentguard.sdk.IntegrationPlan','agentguard.sdk.IntegrationPlan.model_validate'}:
            fields=ast.Dict(keys=[ast.Constant(k.arg) for k in node.keywords if k.arg is not None],values=[k.value for k in node.keywords if k.arg is not None]) if target.endswith('IntegrationPlan') else (node.args[0] if node.args else None)
            if any(k.arg is None for k in node.keywords):unknown(name,'configured_agent_unresolved');return None
            definition=configured_definition(fields,env)
            if definition is None:unknown(name,'configured_agent_unresolved');return None
            identity=site(name,node);plan_defs[identity]=definition;return Ref('plan',identity,target)
        if target=='agentguard.sdk.TeamStep':
            plan=value(keyword(node,'plan'),env,name)
            definition=plan_defs.get(plan.identity) if isinstance(plan,Ref) and plan.kind=='plan' else None
            if definition is None:unknown(name,'configured_member_unresolved');return None
            file,statement=definitions[definition.identity];define(file,statement,'',definition)
            return construct(name,node,target,role='configured_member',definition=definition)
        if target=='crewai.Task':
            agent=value(keyword(node,'agent'),env,name);identity=site(name,node)
            if isinstance(agent,Ref) and agent.kind=='site':task_agents[identity]=agent
            else:unknown(name,'task_agent_unresolved')
            human=keyword(node,'human_input')
            if isinstance(human,ast.Constant) and human.value is True and identity in task_agents:
                fact('intervention',name,node,agent=agent.identity,category='human_confirmation_declared',rule_id='crewai.Task.human_input')
            return Ref('task',identity,target)
        if target=='agents.handoff':
            enabled=keyword(node,'is_enabled')
            if isinstance(enabled,ast.Constant) and enabled.value is False:
                unknown(name,'handoff_declared_disabled');return None
            destination=value(node.args[0] if node.args else keyword(node,'agent'),env,name)
            return (destination,'conditional' if enabled is not None and not (isinstance(enabled,ast.Constant) and enabled.value is True) else 'handoff')
        if target=='langgraph.graph.StateGraph':
            graph=construct(name,node,target,role='workflow')
            if node.args or keyword(node,'state_schema') is not None:
                fact('configuration',name,node,agent=graph.identity,category='state_schema_declared',rule_id=target)
            return graph
        if target in {'langchain_core.runnables.RunnableLambda'}:
            item=value(node.args[0] if node.args else None,env,name)
            if isinstance(item,Ref) and item.kind=='definition':
                file,definition=definitions[item.identity];define(file,definition,'',item)
                return construct(name,node,target,role='workflow_node',definition=item)
            unknown(name,'callable_wrapper_unresolved');return None
        if target in AGENTS or target in GROUPS:
            result=construct(name,node,target,role='agent' if target in AGENTS else 'workflow')
            if target=='agents.Agent':
                expr=keyword(node,'handoffs')
                if expr is not None:relation_list(name,node,env,result,collection(expr,env,name),'handoff')
            expr=keyword(node,'tools')
            if expr is not None and target in AGENTS:
                tools=collection(expr,env,name)
                if tools is None:unknown(name,'tool_binding_unresolved')
                else:
                    for tool in tools:
                        if isinstance(tool,tuple):relation_list(name,node,env,result,(tool,),'delegation')
                        elif isinstance(tool,Ref) and tool.kind=='definition':
                            file,definition=definitions[tool.identity]
                            tool_digest=opaque(file+':'+definition.name+':'+str(definition.lineno))
                            fact('tool',name,node,agent=result.identity,tool_digest=tool_digest,rule_id=target)
                            if tool.identity in approval_defs:fact('intervention',name,node,agent=result.identity,category='human_confirmation_declared',rule_id='agents.function_tool.needs_approval')
                        else:unknown(name,'tool_binding_unresolved')
            for key in sorted(RESOURCE_FIELDS.get(target,set())):
                expression=keyword(node,key)
                if expression is not None:bind_resource(name,node,result,key,value(expression,env,name))
            for key in sorted(MODEL_FIELDS.get(target,set())):
                expression=keyword(node,key)
                if expression is not None:
                    ref=value(expression,env,name)
                    if isinstance(ref,Ref) and ref.kind=='model':bind_resource(name,node,result,key,ref)
                    elif isinstance(expression,ast.Constant):fact('configuration',name,node,agent=result.identity,category='model_configuration',literal_present=True,rule_id=target)
                    else:unknown(name,'model_configuration_unresolved')
            child=keyword(node,'sub_agents')
            mode=GROUPS.get(target,('',None))[1]
            if mode in {'sequence','parallel','routing'}:
                child=child or keyword(node,'participants') or keyword(node,'steps') or (node.args[0] if node.args else None)
                if target.endswith('RunnableSequence') and len(node.args)>1:items=tuple(value(x,env,name) for x in node.args)
                elif target.endswith('RunnableParallel') and child is None:items=tuple(value(k.value,env,name) for k in node.keywords)
                else:items=collection(child,env,name)
                relation_list(name,node,env,result,items,'parallel' if mode=='parallel' else 'membership')
                if items is not None and mode=='sequence':
                    for left,right in zip(items,items[1:]):edge(name,node,left,right,'sequence')
                if mode=='routing':unknown(name,'runtime_routing_unresolved')
            elif child is not None:relation_list(name,node,env,result,collection(child,env,name),'delegation')
            if mode=='crew':
                members=collection(keyword(node,'agents'),env,name)
                relation_list(name,node,env,result,members,'membership')
                process=qualified(keyword(node,'process'),env);manager=value(keyword(node,'manager_agent'),env,name)
                if process=='crewai.Process.hierarchical':
                    if isinstance(manager,Ref) and members is not None:
                        for member in members:edge(name,node,manager,member,'delegation')
                    else:unknown(name,'implicit_manager_unresolved')
                tasks=keyword(node,'tasks')
                if tasks is not None:
                    items=collection(tasks,env,name)
                    ordered=[task_agents.get(t.identity) if isinstance(t,Ref) and t.kind=='task' else None for t in items] if items is not None else None
                    if process=='crewai.Process.sequential' and ordered is not None:
                        for left,right in zip(ordered,ordered[1:]):edge(name,node,left,right,'sequence')
                    else:unknown(name,'crew_task_order_unresolved')
            return result
        # Unknown calls are not constructors. Keep uncertainty visible without
        # inventing a source-defined agent from its name.
        escape(env,name);unknown(name,'call_target_unresolved');return None

    def process(module):
        if module in completed:return
        if module in processing:return
        processing.add(module);name=modules[module];tree=trees[name];env={};counts={};stable=True
        for stmt in tree.body:
            if isinstance(stmt,(ast.Import,ast.ImportFrom)):
                for alias in stmt.names:
                    key=alias.asname or (alias.name if isinstance(stmt,ast.ImportFrom) else alias.name.split('.')[0]);counts[key]=counts.get(key,0)+1
            elif isinstance(stmt,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):counts[stmt.name]=counts.get(stmt.name,0)+1
            else:
                for n in ast.walk(stmt):
                    if isinstance(n,ast.Name) and isinstance(n.ctx,(ast.Store,ast.Del)):counts[n.id]=counts.get(n.id,0)+1
                if not isinstance(stmt,(ast.Assign,ast.AnnAssign,ast.Expr,ast.Pass)):stable=False
                if any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in {'exec','eval','setattr','globals','locals','vars','__import__'} for n in ast.walk(stmt)):stable=False
                if any(isinstance(n,ast.Attribute) and isinstance(n.ctx,(ast.Store,ast.Del)) for n in ast.walk(stmt)):stable=False
        for stmt in tree.body:
            check()
            if isinstance(stmt,(ast.Import,ast.ImportFrom)):
                if isinstance(stmt,ast.ImportFrom) and (stmt.level or any(a.name=='*' for a in stmt.names)):
                    env.clear();stable=False;unknown(name,'import_unresolved');continue
                for alias in stmt.names:
                    key=alias.asname or (alias.name if isinstance(stmt,ast.ImportFrom) else alias.name.split('.')[0])
                    api=(stmt.module+'.'+alias.name if isinstance(stmt,ast.ImportFrom) else alias.name if alias.asname else alias.name.split('.')[0])
                    dependency=stmt.module if isinstance(stmt,ast.ImportFrom) else alias.name
                    for parent in (dependency,api):
                        if parent in modules and parent not in processing:process(parent)
                    env[key]=exports.get(api,api)
                continue
            if isinstance(stmt,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                ref=Ref('definition',site(name,stmt));definitions[ref.identity]=(name,stmt)
                from agentguard.discovery.tool_python import DECORATORS
                targets=[qualified(d.func if isinstance(d,ast.Call) else d,env) for d in stmt.decorator_list]
                known=all(isinstance(t,str) and t in DECORATORS and not local(t) for t in targets)
                env[stmt.name]=ref if known else None
                if known:
                    for decorator,target in zip(stmt.decorator_list,targets):
                        flag=keyword(decorator,'needs_approval') if isinstance(decorator,ast.Call) else None
                        if target=='agents.function_tool' and isinstance(flag,ast.Constant) and flag.value is True:approval_defs.add(ref.identity)
                if module+':'+stmt.name==reference:define(name,stmt,'',ref)
                continue
            if isinstance(stmt,(ast.Assign,ast.AnnAssign)):
                targets=stmt.targets if isinstance(stmt,ast.Assign) else [stmt.target]
                if any(not isinstance(t,ast.Name) for t in targets):
                    for t in targets:
                        ref=qualified(t,env)
                        if isinstance(ref,str):poisoned.add(ref)
                        elif isinstance(ref,tuple) and isinstance(ref[0],Ref):invalid_refs.add(ref[0].identity)
                    env.clear();unknown(name,'attribute_or_destructuring_binding_unresolved');continue
                item=value(stmt.value,env,name)
                for t in targets:env[t.id]=item
            elif isinstance(stmt,ast.Expr):value(stmt.value,env,name)
            elif not isinstance(stmt,ast.Pass):env.clear();unknown(name,'control_flow_unresolved')
        if stable and name not in uncertain_modules:
            for key,item in env.items():
                if counts.get(key)==1 and isinstance(item,(Ref,tuple)):exports[module+'.'+key]=item
        processing.remove(module);completed.add(module)
    for module in sorted(modules):process(module)
    for owner,name,node,method,env in pending_edges:
        if owner.identity in invalid_refs:unknown(name,'mutated_graph_unresolved');continue
        labels=graph_nodes.get(owner.identity,{})
        def label(expr):return labels.get(expr.value) if isinstance(expr,ast.Constant) and type(expr.value) is str else None
        source=label(node.args[0]) if node.args else None
        if method=='add_edge' and len(node.args)>=2:edge(name,node,source,label(node.args[1]),'sequence')
        elif method=='add_conditional_edges':
            route_map=node.args[2] if len(node.args)>2 else keyword(node,'path_map')
            entries=mapping(route_map)
            destinations=list(entries.values()) if entries is not None else route_map.elts if isinstance(route_map,(ast.List,ast.Tuple)) else None
            if destinations is None:unknown(name,'conditional_routing_unresolved')
            else:
                for destination in destinations:edge(name,node,source,label(destination),'conditional')
        else:unknown(name,'graph_edge_unresolved')
    for users in shared.values():
        unique={a.identity:(a,name,node) for a,name,node in users}
        members=[unique[k] for k in sorted(unique)]
        for i,(left,name,node) in enumerate(members):
            for right,_,_ in members[i+1:]:check();edge(name,node,left,right,'shared_state')
    for name,node,source,target,kind in edge_records:
        check()
        if name in uncertain_modules or source.identity in invalid_refs or target.identity in invalid_refs:
            unknown(name,'mutated_relationship_unresolved');continue
        fact('edge',name,node,source=source.identity,target=target.identity,relation=kind,
             symmetric=kind=='shared_state',rule_id='topology.'+kind)
