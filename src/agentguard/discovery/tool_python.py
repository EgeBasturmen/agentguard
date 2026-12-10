"""Versioned, conservative tool/API patterns over already bounded ASTs only.

No imports, evaluation, customer decorators or factories. Names and literals
are never serialized. Resolution is intentionally incomplete, not a call graph.
"""
import ast
import hashlib

VERSION = '1.0.0'
DECORATORS = {'agents.function_tool', 'langchain.tools.tool', 'langchain_core.tools.tool', 'crewai.tools.tool'}
REGISTRATIONS = {'agents.Agent', 'langchain.agents.create_agent', 'langgraph.prebuilt.ToolNode',
                 'crewai.Agent', 'autogen_agentchat.agents.AssistantAgent', 'google.adk.agents.Agent',
                 'google.adk.agents.LlmAgent'}
WRAPPERS = {'autogen_core.tools.FunctionTool', 'google.adk.tools.FunctionTool',
            'langchain_core.tools.StructuredTool.from_function'}
TYPES = {'str':'string','int':'integer','float':'number','bool':'boolean','list':'array','dict':'object'}
CALLS = {
    'os.remove':'filesystem.delete', 'os.unlink':'filesystem.delete', 'os.rmdir':'filesystem.delete',
    'shutil.rmtree':'filesystem.delete', 'shutil.move':'filesystem.move', 'os.rename':'filesystem.move',
    'os.replace':'filesystem.move', 'subprocess.run':'code.execution', 'subprocess.Popen':'code.execution',
    'subprocess.call':'code.execution', 'os.system':'code.execution', 'builtins.exec':'code.execution',
    'builtins.eval':'code.execution', 'socket.create_connection':'network.access',
    'stripe.Refund.create':'financial.operation', 'stripe.PaymentIntent.create':'financial.operation',
    'stripe.PaymentIntent.confirm':'financial.operation', 'firebase_admin.auth.create_user':'identity.change',
    'firebase_admin.auth.delete_user':'identity.change', 'firebase_admin.auth.set_custom_user_claims':'identity.change',
    'langgraph.types.interrupt':'human.confirmation',
}
METHODS = {
    'pathlib.Path':{'read_text':'filesystem.read','read_bytes':'filesystem.read','write_text':'filesystem.write',
                    'write_bytes':'filesystem.write','unlink':'filesystem.delete','rmdir':'filesystem.delete',
                    'rename':'filesystem.move','replace':'filesystem.move'},
    'smtplib.SMTP':{'sendmail':'messaging.send','send_message':'messaging.send'},
    'smtplib.SMTP_SSL':{'sendmail':'messaging.send','send_message':'messaging.send'},
    'socket.socket':{'connect':'network.access','send':'network.access','sendall':'network.access'},
    'selenium.webdriver.Chrome':{'get':'browser.interaction','execute_script':'browser.interaction'},
    'langgraph.store.memory.InMemoryStore':{'get':'memory.read','search':'memory.read','put':'memory.write','delete':'memory.delete'},
    'chromadb.Client.collection':{'query':'vector.query','add':'vector.write','delete':'vector.delete'},
    'langchain_community.retrievers.BM25Retriever':{'invoke':'retrieval.query','ainvoke':'retrieval.query'},
    'discord.Webhook':{'send':'messaging.webhook'},
    'openai.OpenAI.responses':{'create':'model.invocation'},
    'openai.OpenAI.chat.completions':{'create':'model.invocation'},
    'openai.OpenAI.embeddings':{'create':'embedding.invocation'},
    'openai.AsyncOpenAI.responses':{'create':'model.invocation'},
    'openai.AsyncOpenAI.embeddings':{'create':'embedding.invocation'},
}
CONSTRUCTORS = set(METHODS) | {'sqlite3.connect','httpx.Client','httpx.AsyncClient','requests.Session',
    'chromadb.Client','openai.OpenAI','openai.AsyncOpenAI',
    'agentguard.execution.tool_registry.ToolRegistry'}


def opaque(value):
    return hashlib.sha256(value.encode()).hexdigest()


def parameters(node):
    positional=[*node.args.posonlyargs,*node.args.args]
    required=len(positional)-len(node.args.defaults)
    out=[]
    for index,arg in enumerate(positional+node.args.kwonlyargs):
        annotation=arg.annotation
        type_name=TYPES.get(annotation.id,'unknown') if isinstance(annotation,ast.Name) else 'unknown'
        out.append(dict(name_digest=opaque(arg.arg), type=type_name,
                        required=index<required if index<len(positional) else node.args.kw_defaults[index-len(positional)] is None))
    if node.args.vararg or node.args.kwarg:
        out.append(dict(name_digest=opaque('variadic'),type='unknown',required=False))
    return out


def analyze_tools(trees, emit, gap, check):
    """Use existing emitter/limits. Facts are definitions or potential syntax only."""
    modules={name[:-3].replace('/','.').removesuffix('.__init__'):name for name in trees}
    definitions={}; exports={}; registrations=[]; sites=[]; bodies=[]; declared=set()

    def is_local(target):
        return any(target==m or target.startswith(m+'.') for m in modules)

    def resolve(node, env):
        if isinstance(node,ast.Name):return env.get(node.id)
        if isinstance(node,ast.Attribute):
            parent=resolve(node.value,env)
            return parent+'.'+node.attr if isinstance(parent,str) else None
        if isinstance(node,ast.Call):
            target=resolve(node.func,env)
            if target in CONSTRUCTORS and not is_local(target):return 'instance:'+target
            if target=='langchain_community.retrievers.BM25Retriever.from_documents' and not is_local(target):return 'instance:langchain_community.retrievers.BM25Retriever'
            if target=='discord.Webhook.from_url' and not is_local(target):return 'instance:discord.Webhook'
            if target in {'instance:chromadb.Client.get_collection','instance:chromadb.Client.create_collection'}:return 'instance:chromadb.Client.collection'
            if target=='instance:sqlite3.connect.cursor':return 'instance:sqlite3.connect'
        return None

    # Only unambiguous top-level definitions may be referred to cross-module.
    for module,name in sorted(modules.items()):
        tree=trees[name]; counts={}
        for stmt in tree.body:
            if isinstance(stmt,(ast.Import,ast.ImportFrom)):
                for alias in stmt.names:
                    local=alias.asname or (alias.name if isinstance(stmt,ast.ImportFrom) else alias.name.split('.')[0])
                    counts[local]=counts.get(local,0)+1
            for child in ast.walk(stmt):
                if child is not stmt and isinstance(stmt,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):break
                if isinstance(child,ast.Name) and isinstance(child.ctx,(ast.Store,ast.Del)):counts[child.id]=counts.get(child.id,0)+1
            if isinstance(stmt,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                counts[stmt.name]=counts.get(stmt.name,0)+1
        for stmt in tree.body:
            if isinstance(stmt,(ast.FunctionDef,ast.AsyncFunctionDef)):
                key='symbol:'+opaque(name+':'+stmt.name+':'+str(stmt.lineno))
                definitions[key]=(name,stmt)
                stable=all(isinstance(s,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Assign,ast.AnnAssign,ast.Expr))
                           and (isinstance(s,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) or not any(isinstance(n,ast.Call) for n in ast.walk(s)))
                           and not (isinstance(s,ast.ImportFrom) and (s.level or any(a.name=='*' for a in s.names))) for s in tree.body)
                if stable and counts.get(stmt.name)==1 and not stmt.decorator_list:exports[module+'.'+stmt.name]=key

    def definition(key):
        if key not in definitions:return False
        if key not in declared:
            name,node=definitions[key];declared.add(key)
            emit('tool_definition',opaque(name),node,tool_digest=key[7:],parameters=parameters(node),
                 **{'async':isinstance(node,ast.AsyncFunctionDef)},rule_id='python.callable_tool',tool_rule_version=VERSION)
        return True

    def tools(value,env,name,node,rule):
        if isinstance(value,ast.Name) and isinstance(env.get(value.id),tuple):items=env[value.id]
        elif isinstance(value,(ast.List,ast.Tuple)):items=tuple(resolve(v,env) for v in value.elts)
        else:items=None
        if items is None:
            gap(opaque(name),'tool_registration_unresolved');return
        for target in items:
            registrations.append((target,name,node,rule))

    def expression(expr,env,name,subject):
        if expr is None:return
        # Expressions with dynamic binding or deferred execution are unresolved.
        if any(isinstance(n,(ast.Lambda,ast.ListComp,ast.SetComp,ast.DictComp,ast.GeneratorExp,ast.NamedExpr)) for n in ast.walk(expr)):
            gap(opaque(name),'tool_dynamic_expression_unresolved');return
        for call in ast.walk(expr):
            check()
            if not isinstance(call,ast.Call):continue
            target=resolve(call.func,env)
            if target and not isinstance(target,str):continue
            if target in REGISTRATIONS and not is_local(target):
                value=next((k.value for k in call.keywords if k.arg=='tools'),None)
                if target=='langgraph.prebuilt.ToolNode' and call.args:value=call.args[0]
                if value is not None:tools(value,env,name,call,target)
            if target in WRAPPERS and not is_local(target):
                value=call.args[0] if call.args else next((k.value for k in call.keywords if k.arg in {'func','function'}),None)
                if not definition(resolve(value,env)):gap(opaque(name),'tool_wrapper_unresolved')
            if target=='autogen.register_function' and not is_local(target):
                value=call.args[0] if call.args else next((k.value for k in call.keywords if k.arg=='f'),None)
                registrations.append((resolve(value,env),name,call,target))
            if target=='instance:agentguard.execution.tool_registry.ToolRegistry.register':
                value=call.args[2] if len(call.args)>2 else next((k.value for k in call.keywords if k.arg=='handler'),None)
                registrations.append((resolve(value,env),name,call,'agentguard.execution.tool_registry.ToolRegistry.register'))
            if target in definitions:sites.append((target,name,call))
            categories=[];rule=target
            if target in CALLS and not is_local(target):categories=[CALLS[target]]
            if target and target.startswith('instance:'):
                receiver,_,method=target[9:].rpartition('.')
                category=METHODS.get(receiver,{}).get(method)
                if category:categories=[category];rule=receiver+'.'+method
                if receiver=='sqlite3.connect' and method in {'execute','executemany','executescript'}:
                    sql=call.args[0] if call.args else None
                    first=sql.value.lstrip().split(None,1)[0].upper() if isinstance(sql,ast.Constant) and isinstance(sql.value,str) and sql.value.strip() else ''
                    category={'SELECT':'read','INSERT':'create','CREATE':'create','UPDATE':'update','DELETE':'delete'}.get(first)
                    if category and method!='executescript':categories=['database.'+category];rule='sqlite3.execute.'+first.lower()
                    else:gap(opaque(name),'tool_database_operation_unresolved')
            http_target=target.removeprefix('instance:') if target else ''
            parent,_,method=http_target.rpartition('.')
            if parent in {'requests','httpx','requests.Session','httpx.Client','httpx.AsyncClient'} and not is_local(parent) and method in {'get','head','post','put','patch','delete'}:
                categories=['http.'+('read' if method in {'get','head'} else 'delete' if method=='delete' else 'write'),'network.access'];rule=parent+'.'+method
            if target in {'builtins.open'}:
                mode=next((k.value for k in call.keywords if k.arg=='mode'),call.args[1] if len(call.args)>1 else ast.Constant('r'))
                if isinstance(mode,ast.Constant) and isinstance(mode.value,str) and mode.value and set(mode.value)<=set('rwaxbt+'):
                    categories=['filesystem.write' if any(c in mode.value for c in 'wax+') else 'filesystem.read']
                else:gap(opaque(name),'tool_file_mode_unresolved')
            for category in categories:
                emit('capability',opaque(name),call,category=category,dimension='potential',
                     tool_digest=subject[7:] if subject else None,rule_id=rule,tool_rule_version=VERSION)
            if target is None:gap(opaque(name),'tool_call_target_unresolved')
            if target in {'builtins.exec','builtins.eval','builtins.setattr','importlib.import_module'} or isinstance(call.func,ast.Name) and call.func.id in {'exec','eval','__import__','setattr','globals','locals','vars'}:
                env.clear();gap(opaque(name),'tool_dynamic_binding_unresolved')

    def statements(body,env,name,subject=None):
        for stmt in body:
            check()
            if isinstance(stmt,(ast.Import,ast.ImportFrom)):
                if isinstance(stmt,ast.ImportFrom) and stmt.level:
                    gap(opaque(name),'tool_relative_import_unresolved');env.clear();continue
                for item in stmt.names:
                    if item.name=='*':env.clear();gap(opaque(name),'tool_wildcard_import_unresolved');continue
                    local=item.asname or (item.name if isinstance(stmt,ast.ImportFrom) else item.name.split('.')[0])
                    target=(stmt.module+'.'+item.name if isinstance(stmt,ast.ImportFrom) else item.name if item.asname else item.name.split('.')[0])
                    env[local]=exports.get(target,target)
                continue
            if isinstance(stmt,(ast.FunctionDef,ast.AsyncFunctionDef)):
                key='symbol:'+opaque(name+':'+stmt.name+':'+str(stmt.lineno))
                known=not stmt.decorator_list
                for decorator in stmt.decorator_list:
                    target=resolve(decorator.func if isinstance(decorator,ast.Call) else decorator,env)
                    if target in DECORATORS and not is_local(target):known=True
                    else:known=False;break
                if known and stmt.decorator_list:definition(key)
                env[stmt.name]=key if known else None
                if subject is None:bodies.append((name,stmt,env))
                else:gap(opaque(name),'tool_nested_definition_unresolved')
                continue
            if isinstance(stmt,ast.ClassDef):env[stmt.name]=None;gap(opaque(name),'tool_class_body_unresolved');continue
            if isinstance(stmt,(ast.Assign,ast.AnnAssign)):
                expression(stmt.value,env,name,subject)
                targets=stmt.targets if isinstance(stmt,ast.Assign) else [stmt.target]
                value=resolve(stmt.value,env)
                if isinstance(stmt.value,ast.Call) and resolve(stmt.value.func,env) in WRAPPERS:
                    call=stmt.value
                    wrapped=call.args[0] if call.args else next((k.value for k in call.keywords if k.arg in {'func','function'}),None)
                    value=resolve(wrapped,env)
                if isinstance(stmt.value,(ast.List,ast.Tuple)):value=tuple(resolve(v,env) for v in stmt.value.elts)
                for target in targets:
                    if isinstance(target,ast.Name):env[target.id]=value
                    else:
                        for n in ast.walk(target):
                            if isinstance(n,ast.Name):env[n.id]=None
                continue
            if isinstance(stmt,ast.Expr):expression(stmt.value,env,name,subject);continue
            if isinstance(stmt,(ast.Return,ast.Raise)):
                expression(stmt.value if isinstance(stmt,ast.Return) else stmt.exc,env,name,subject);continue
            if isinstance(stmt,ast.With):
                for item in stmt.items:expression(item.context_expr,env,name,subject)
                env.clear();gap(opaque(name),'tool_context_manager_body_unresolved');continue
            if isinstance(stmt,ast.Pass):continue
            if isinstance(stmt,(ast.Global,ast.Nonlocal)):
                env.clear();gap(opaque(name),'tool_global_binding_unresolved');continue
            # Do not infer branch/loop/try effects with an unsound alias environment.
            env.clear();gap(opaque(name),'tool_control_flow_unresolved')

    for name,tree in sorted(trees.items()):
        env={'open':'builtins.open','exec':'builtins.exec','eval':'builtins.eval'}
        statements(tree.body,env,name)
    for name,node,global_env in bodies:
        key='symbol:'+opaque(name+':'+node.name+':'+str(node.lineno))
        env=dict(global_env)
        # Python local binding applies to the entire function, including before assignment.
        for arg in [*node.args.posonlyargs,*node.args.args,*node.args.kwonlyargs]:env[arg.arg]=None
        if node.args.vararg:env[node.args.vararg.arg]=None
        if node.args.kwarg:env[node.args.kwarg.arg]=None
        for child in ast.walk(node):
            if isinstance(child,ast.Name) and isinstance(child.ctx,(ast.Store,ast.Del)):env[child.id]=None
        statements(node.body,env,name,key)
    for target,name,node,rule in registrations:
        if definition(target):
            emit('tool_registration',opaque(name),node,tool_digest=target[7:],rule_id=rule,tool_rule_version=VERSION)
        else:gap(opaque(name),'tool_registration_unresolved')
    for target,name,node in sites:
        if target in declared:emit('tool_call',opaque(name),node,tool_digest=target[7:],rule_id='python.tool_call',tool_rule_version=VERSION)
