"""Runner-owned static discovery over registered snapshot bytes only."""
from agentguard.core.manifest import digest
from agentguard.discovery.models import Binding
from agentguard.discovery.static_python import build_inventory
from agentguard.execution.source_inspection import read_python_snapshot, workspace_identity
from agentguard.management.objects import safe_runtime


def inspect_claim(workspace, claim):
    binding = Binding.model_validate(claim['binding']).model_dump(mode='json')
    if binding['adapters'] not in ([dict(id='agentguard.static_python', version='1.0.0')],
        [dict(id='agentguard.python_topology',version='1.0.0'),dict(id='agentguard.static_python',version='1.0.0')]):
        raise ValueError('DISCOVERY_ADAPTER_UNSUPPORTED')
    if workspace_identity(workspace) != binding['workspace_id']:
        raise ValueError('SOURCE_CHANGED')
    if digest(dict(runtime=claim['runtime'],manifest=binding['manifest_digest'],config=claim['config'],adapters=binding['adapters'])) != binding['scope_digest']:
        raise ValueError('DISCOVERY_SCOPE_CHANGED')
    runtime = safe_runtime(claim['runtime'], allow_live_models=True)
    if runtime.agent.transport != 'python':
        raise ValueError('DISCOVERY_PROFILE_UNSUPPORTED')
    agent = runtime.agent
    files, observed = read_python_snapshot(workspace, agent.reference, agent.source_dir, agent.include_files)
    if observed != binding['source_fingerprint']:
        raise ValueError('SOURCE_CHANGED')
    import hashlib
    manifest = dict(schema_version=1, file_count=len(files), total_bytes=sum(map(len,files.values())),
                    files=[dict(path_digest=hashlib.sha256(n.encode()).hexdigest(),
                                content_digest=hashlib.sha256(b).hexdigest(), bytes=len(b)) for n,b in files.items()])
    if digest(manifest) != binding['manifest_digest']:
        raise ValueError('SOURCE_CHANGED')
    inventory = build_inventory(files, reference=agent.reference, binding=binding, config=claim['config'], isolated=True, runtime=claim['runtime'])
    # Revalidate after analysis. This is a finite check, not a filesystem snapshot
    # or a guarantee against changes after this final check.
    again, observed = read_python_snapshot(workspace, agent.reference, agent.source_dir, agent.include_files)
    if observed != binding['source_fingerprint'] or again != files or workspace_identity(workspace) != binding['workspace_id']:
        raise ValueError('SOURCE_CHANGED')
    return dict(binding=binding, inventory=inventory)
