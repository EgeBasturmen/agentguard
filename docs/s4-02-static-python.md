# S4-02: Static Python discovery (local acceptance complete; CI pending)

This document describes the static producer and its deliberately limited scope.
The supported profile passed local acceptance; commit/CI verification is pending.
This is not technical closure before successful CI. S4-01 remains the
accepted baseline at `a8a680b7048e8489638ec9a462746f95bf3fc5fc`.

## Byte-only analysis boundary

`discovery.static_python.analyze_files` takes explicit source bytes. It never
opens a source pathname, imports a customer module, evaluates an expression,
installs a dependency or probes an endpoint. Only allowlisted classifications,
line ranges, versioned rule identifiers and digested symbol/module names leave
this stage. Literal values, comments, prompts and raw symbol names are omitted.
Digests are not encryption and this is not a general DLP guarantee.

The caller must obtain bytes through the existing authenticated source snapshot.
`build_inventory` checks the unchanged canonical source digest before producing
an existing-schema inventory. Evidence is static/customer-reported; structural
validation is not runtime verification. Only the registered entrypoint is
represented as an agent definition. Other classes/functions remain generic
definition findings. No runtime instance, execution, cleanup or release proof
is created.

Construction means a syntactically identified qualified call site, not successful
runtime object creation. Module-level import aliases and simple assignment aliases
are interpreted in source order. Local shadowing invalidates aliases. Deferred,
conditional, wildcard, nested-scope and dynamic call resolution remains unknown.
An explicitly included cross-module definition can supply the registered
entrypoint through a direct absolute import/alias. Modules absent from the
registered manifest are never searched. Relative imports, arbitrary re-exports,
general factory resolution and complete call graphs remain unresolved. A narrow
sync factory with no parameters/decorators and exactly one constructor-return
statement can be resolved through a direct local alias. The imported constructor
binding is rechecked at the call site. Parameterized, conditional and multi-step
factories remain unknown. Local modules
named like framework packages suppress external SDK classification. No framework
dependency is installed to determine its version.

Module and symbol identities, definitions, decorators and module-level calls
are represented as static metadata. Provider constructors for OpenAI,
langchain-openai, Anthropic and Google GenAI have narrow configuration markers;
model literals are represented only by their presence, not their values.
`mcp.ClientSession`, `mcp.server.fastmcp.FastMCP` and `fastmcp.FastMCP` are source
protocol signals, not discovered live MCP contracts. OpenAPI contract discovery
is still the existing explicit integration; this analyzer does not probe endpoints.
The existing `agentguard.integrations.tools.OpenAPIConnector` and `MCPConnector`
constructor names are also protocol signals. Endpoint values are never exported.

## Initial versioned rule profile

Rule revision `1.0.0` matches these exact qualified names only:

| Family | Qualified call |
| --- | --- |
| LangGraph | `langgraph.graph.StateGraph` |
| LangChain | `langchain.agents.create_agent` |
| OpenAI Agents SDK | `agents.Agent` |
| CrewAI | `crewai.Agent` |
| AutoGen agentchat | `autogen_agentchat.agents.AssistantAgent` |
| Google ADK | `google.adk.agents.Agent` |

Imports are separate dependency signals. These are narrow source patterns,
not general framework compatibility or native execution adapter support.
Installed API versions and runtime usage remain unverified.

Reference material consulted on 8–9 December 2026:

- [LangGraph StateGraph](https://reference.langchain.com/python/langgraph/graph/state/StateGraph)
- [LangChain create_agent](https://reference.langchain.com/python/langchain/agents/factory/create_agent)
- [OpenAI Agents SDK quickstart](https://openai.github.io/openai-agents-python/quickstart/)
- [Google ADK Python agent guide](https://github.com/google/adk-python/blob/main/docs/guides/agents/llm_agent/index.md)
- [CrewAI agent guide](https://docs.crewai.com/v1.15.51/en/concepts/agents)
- [AutoGen AgentChat agents](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/tutorial/agents.html)

## Resource and publication limits

The in-process internal stage enforces explicit input file/byte limits, 100,000
AST nodes, depth 100, 1,000 findings, a monotonic traversal deadline and the
existing 256 KiB canonical result bound. Exceeding limits raises a fixed safe
error rather than returning truncated success. Syntax failures produce an
explicit coverage gap without exception text or source excerpts.

The producer invokes a separate trusted interpreter with `-I`, a scrubbed
environment and no customer imports. Before accepting parser input the worker
installs a 512 MiB process bound: POSIX `RLIMIT_AS`, or Windows Job Object process
memory limit. Failure to install the bound fails closed. A five-second parent
deadline terminates and reaps the child. This limits the initial `ast.parse`
allocation as well as subsequent traversal; traversal checks alone would not.
This is resource containment, not a general sandbox against a compromised Python
interpreter. JSON output is bounded to 256 KiB; failures return fixed categories.

The producer uses the existing authenticated snapshot reader before and after
analysis. Workspace identity, scope digest, canonical source digest, manifest,
config and adapter binding must agree. Only the exact registered files are read.
The second read detects finite observed drift; changes after that read cannot be
excluded by metadata/HMAC or independently attested by the controller.

`agentguard.static_python@1.0.0` is negotiated separately from the old synthetic
inventory profile. No schema migration is required. Static claims include only
the already registered runtime; the existing claim/finish transactions, lease,
session, cancellation, expiry, authorization and immutable receipt checks remain.
The static profile also rejects runtime-instance nodes at the controller even
when a customer runner supplies otherwise valid bindings and evidence references.
Unsupported relative rebinding, named expressions and known reflection invalidate
the resolver's alias knowledge instead of retaining a stale SDK classification.
Analysis never holds the controller database lock. Old runners do not receive
this producer profile. New runners encountering an old server's missing endpoint
retain the existing manual/source-inspection integration path.

Runner enablement requires both explicit grants:

```text
agentguard management runner --server http://127.0.0.1:8765 --credential-file <private-runner-key-file> --workspace <authorized-workspace> --cache <separate-private-runner-cache> --inspect-sources --discover-sources
```

The arguments are placeholders, not secret values. Existing enrollment/private
credential procedures remain unchanged. The browser uses the selected registered
Python connection and its bound runner, not an arbitrary path. Repeated clicks
for the same browser intent reuse the request key. This is not distributed
exactly-once execution; list inspection remains necessary after response loss.
The minimal UI shows operation state, findings, source revision and coverage;
neither completion nor a current metadata binding means behavioral PASS.

The analyzer's output remains customer-reported metadata. A customer-controlled
runner can fabricate such metadata; HMAC authenticates the controller record,
not the physical analysis or a remote runtime instance.

## Independent finite benchmark

`tests/fixtures/s4_static_python_benchmark.json` contains 18 manually labelled
qualified-construction examples across six framework families. Expected labels
are independent of analyzer output and include a factory challenge originally
missed by the initial analyzer. Supporting that narrow factory did not change
any expected boolean label or remove any example.
`tests/test_s4_static_benchmark.py` measures the existing stratified scorer.

| Framework | TP | FP | FN | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
| LangGraph | 1 | 0 | 0 | 100% | 100% |
| LangChain | 1 | 0 | 0 | 100% | 100% |
| OpenAI Agents SDK | 2 | 0 | 0 | 100% | 100% |
| CrewAI | 1 | 0 | 0 | 100% | 100% |
| AutoGen | 1 | 0 | 0 | 100% | 100% |
| Google ADK | 1 | 0 | 0 | 100% | 100% |
| Total | 7 | 0 | 0 | 100% | 100% |

All 18 examples remain in the denominator; five have explicit unresolved call
targets, including negative controls. Unknown call targets are counted from
actual analyzer coverage, not from fixture annotations. All emitted benchmark
facts have file/line grounding (100% in this finite set); this is not independent
proof of correct interpretation. The precision/recall targets are met only for
this finite qualified-construction set. These small examples do not establish
general framework accuracy. The six
S4-01 core fixtures remain unchanged. Sprint 4's overall 60-fixture target and
general precision/recall acceptance remain outstanding.

## Local acceptance and remaining scope

General factories/reflection, runtime-dependent configuration, full tool and
side-effect inventories, multi-agent topology and dynamic discovery remain out
of this static profile. Local acceptance preserved all 1572 previous test identities
and verified 43 new backend and three new Chromium identities (1618 unique total).
Windows/POSIX each passed 1403 unit/integration tests, Docker passed 105, Chromium
passed 97 and native Windows ACL passed 13; final normal records had no failure,
error or skip. Current/legacy review and clean installed-package checks passed.
The installed-package probe now also exercises the real static producer, runner,
HTTP claim/finish and immutable revision, not only standalone worker parsing.

Historical excluded attempts remain recorded: missing browser-cache executable,
an uncreated browser fixture directory, a legacy review loading assertion and a
Docker replay test that hit an enforced tool deadline. Final full repeats passed
without weakening assertions or increasing production deadlines. The exact causes
of the legacy loading and Docker deadline incidents are not conclusively established.
The 18 manual benchmark labels remain unchanged; the general 60-fixture target is
not complete. GitHub Python 3.10–3.14 matrix acceptance is pending. AG-075 remains pending
external validation. No real customer pilot or paid LLM/API call is part of this
work. Commit/push and CI are authorized for this package only; their results must
be verified before proposing technical closure. S4-03 has not started.
