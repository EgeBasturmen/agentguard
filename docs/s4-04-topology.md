# Static topology discovery (S4-04)

Local acceptance evidence is recorded separately. Technical closure requires
explicit acceptance; GitHub CI has not been run for this change.
This is bounded static source interpretation, not framework execution support,
runtime observation, security certification, cleanup proof or release authority.

## Compatibility and operation

The existing immutable inventory, source snapshot, discovery operation, HMAC and
authorization lifecycle are reused. No database migration, source digest or
runtime fingerprint change is needed. The optional versioned companion adapter
`agentguard.python_topology:1.0.0` requires `agentguard.static_python:1.0.0`.
An operator explicitly enables `--inspect-sources --discover-sources
--discover-topology` on an upgraded private runner. Default static-only producers
retain their previous wire shape; absent topology means unavailable coverage,
not an empty or complete graph. An old server can reject unsupported negotiation;
upgrade it or retain the existing static/manual integration path.

Analysis occurs on hash-verified registered snapshot bytes in the existing
bounded worker. It never imports source, invokes tools/decorators/factories,
installs dependencies, probes endpoints or calls models. Existing OS memory,
parser deadline, AST, source and output limits remain enforced. Projection has
an additional aggregate 1000-entity bound to prevent relationship amplification.

## Meaning and provenance

Definition and construction are different canonical node kinds. Repeated
construction sites share a definition but have separate content-derived IDs.
An IntegrationPlan TeamStep is a configured member site, not a runtime instance.
Edges describe potential directed relationships, not observed communication,
guaranteed ordering, enforced access or actual side effects. Shared-memory
identity is distinct from sequence/delegation and never implies effect transfer.
Agent-bound tool capabilities are potential references; declared permissions
are not reassigned to every agent. Intervention flags are declarations, not
verified human approval enforcement.

Every projected entity retains evidence, hashed file identity, numeric source
location, analyzer/rule version and source/manifest binding. Raw symbol names,
paths, prompts, model strings and endpoint literals are not exported. Hashing
is not encryption or general DLP; customer-reported metadata is not independent
remote attestation. Static absence never establishes absence of capability.

## Documented limited profiles

| Family | API reference profile | Static relationships |
|---|---|---|
| Generic | AgentGuard TeamPlan / TeamStep | Explicit literal plan references and declared sequential steps |
| LangGraph | [1.0.0 StateGraph](https://raw.githubusercontent.com/langchain-ai/langgraph/1.0.0/libs/langgraph/langgraph/graph/state.py) | Explicit nodes, direct edges and literal conditional path maps; compile memory binding |
| LangChain | [core 1.0.0 runnables](https://raw.githubusercontent.com/langchain-ai/langchain/langchain-core%3D%3D1.0.0/libs/core/langchain_core/runnables/base.py) | Runnable sequence/parallel and explicit pipe composition; limited create_agent configuration |
| OpenAI Agents SDK | [v0.6.0 Agent](https://raw.githubusercontent.com/openai/openai-agents-python/v0.6.0/src/agents/agent.py), [v0.10.0 tool approval](https://raw.githubusercontent.com/openai/openai-agents-python/v0.10.0/src/agents/tool.py) | Handoff, agent-as-tool delegation, explicit enablement and declared tool approval |
| CrewAI | [1.15.52 process](https://docs.crewai.com/v1.15.52/en/concepts/processes) | Crew membership, explicit manager, sequential task-agent order and human-input flags |
| AutoGen | [0.4.0 teams](https://microsoft.github.io/autogen/0.4.0/user-guide/agentchat-user-guide/selector-group-chat.html), [0.4.9 memory](https://microsoft.github.io/autogen/0.4.9/user-guide/agentchat-user-guide/memory.html) | Team membership, declared RoundRobin adjacency and exact ListMemory identity; selector routing remains unresolved |
| Google ADK | [v1.18.0 sequential](https://raw.githubusercontent.com/google/adk-python/v1.18.0/src/google/adk/agents/sequential_agent.py) | Explicit sub-agent delegation and sequential/parallel membership |

These references define narrow recognized source patterns, not compatibility
with every release or validation that a constructor would run successfully.
Dynamic/reflection imports, ambiguous local modules, mutation/alias escape,
unresolved routing and complex factories remain coverage gaps. Only same-module,
argument-free, undecorated single-return literal-reference factories are resolved;
their source is interpreted, never called. No general call graph/dataflow claim.

## Benchmark and acceptance

The previous 52 fixture labels remain unchanged. The 33 new synthetic examples
have explicit authored site coordinates and directed source/target/type edge
tuples, including negatives and unresolved cases. They are not an independent
customer pilot or independent human confirmation. Expected labels are not
generated from analyzer output. Record per-family node and edge TP/FP/FN, unknown
cases and grounding from final source before declaring local acceptance.
The measured scoped construction-node totals are TP=66, FP=0, FN=0; directed
edge totals are TP=33, FP=0, FN=0, with evidence grounding 100%. Eleven fixtures
retain topology coverage gaps (including the pure-factory partial-scope notice).
The combined 85 examples satisfy only the Sprint 4 fixture-count target; measured
scope accuracy is not a general framework guarantee. Generic negative-only
benchmark precision/recall is undefined; separate TeamPlan regression is not a
substitute for a representative generic benchmark.

## Future consumers and boundaries

Sprint 5 can consume versioned nodes, edges, bindings, evidence and coverage gaps
for risk/scenario proposals, fixture/oracle proposals and critic review. Static,
declared, AI-proposed, human-confirmed and runtime-observed facts must remain
distinct. No AI orchestration, scoring or automatic approval is implemented.
S4-05 dynamic observation and S4-06 comprehensive graph UX remain separate work.
AG-075 remains BLOCKED / PENDING EXTERNAL VALIDATION.
