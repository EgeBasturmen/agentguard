# S4-03: Static tools and potential capabilities

This document specifies the implemented static profile. Acceptance measurements
are recorded separately in the local report; no CI closure, customer pilot or
general framework accuracy is asserted here.

## Architecture and security

The S4-02 private runner reads registered, hash-verified snapshot bytes only.
`tool_python` is a second deterministic pass over the already bounded ASTs,
inside the existing worker. It shares the five-second analysis deadline,
100,000-node/100-depth, 1000-finding, 256 KiB result and OS memory limits.
Windows Job Object/POSIX RLIMIT_AS setup remains before parser input; failure
is closed. Source limits remain 128 files, 1 MiB/file and 8 MiB total.
Registered contract parsing also runs inside that same bounded worker; optional
internal worker metadata is size-checked before process launch. No external API
or database protocol migration is required. No customer import, decorator/factory execution, dependency installation,
endpoint probing, tool invocation or model call occurs.

Existing canonical Capability, Finding and Evidence records are reused. No
migration or new queue protocol is needed. Static adapter 1.0.0 remains compatible;
tool rules carry their own 1.0.0 identity. Old producers can omit tool findings;
absence means unknown coverage. Definitions, registration and call-site findings
are separate. A decorated definition or FunctionTool wrapper alone is not agent
registration. Repeated call sites share a definition digest; different definitions
remain distinct. All static capabilities are potential. Runtime allowed_tools are
separately projected as declared_permission, never as enforced permission.

Static facts carry safe path/content digests, symbol identities, line ranges and
rule/version. The existing sealed revision binds project, connection, source,
manifest, runner, workspace, session, request and scope. No raw source, symbol or
parameter names, literals, SQL arguments, paths, endpoints, prompts, defaults or
descriptions are added to discovery output. Hashes are not encryption or a DLP
guarantee. Runner reports and HMAC are not independent remote attestation.
The final-read-to-finish distributed source race remains; execution pins still
protect subsequent behavioral execution. Existing lifecycle, cancellation,
revocation, replay, atomic claim/finish and immutable revision checks are reused.

## Supported syntax profiles

| Profile | Explicit patterns |
| --- | --- |
| Generic | ToolRegistry.register handler argument; simple assignment/import aliases; sync/async functions; primitive parameter type/required metadata |
| LangChain | langchain.tools.tool / langchain_core.tools.tool; create_agent(tools=[...]); StructuredTool.from_function wrapper |
| LangGraph | ToolNode([...]); no full graph/handoff analysis |
| OpenAI Agents | agents.function_tool; Agent(tools=[...]); no beta namespace claim |
| CrewAI | crewai.tools.tool; Agent(tools=[...]); no arbitrary BaseTool subclass analysis |
| AutoGen | AssistantAgent(tools=[...]); FunctionTool; legacy autogen.register_function |
| Google ADK | Agent/LlmAgent(tools=[...]); FunctionTool |

Patterns, not every SDK version, are supported. No SDK is installed/imported and
no native framework execution adapter is added. Imports/function names alone do
not establish registration. Local package collisions, shadowing, reflection,
arbitrary factories, relative imports, closures and control-flow aliases remain
unresolved. Cross-module references cover unambiguous, undecorated top-level
definitions within explicit includes. No complete call graph/dataflow is claimed.

The versioned API allowlist covers pathlib read/write/delete/move; os/shutil
delete/move; sqlite3 execute/executemany with literal leading SELECT, INSERT,
CREATE, UPDATE or DELETE; requests/httpx verbs; sockets; smtplib; Discord webhook;
Selenium Chrome; subprocess/os.system/explicit builtins execution; legacy Stripe
Refund/PaymentIntent signals; Firebase admin identity changes; LangGraph memory
and interrupt; BM25 retrieval; Chroma query/add/delete; OpenAI model/embedding
calls. These are potential API operations, not successful actions, vulnerabilities,
policy violations or severity scores. Unknown SQL/receivers remain unresolved;
HTTP methods never prove actual effects or read-only behavior.

## Offline contracts and product

Only the bound connection's registered runtime metadata is projected. Existing
OpenAPIConnector.discover(document) locally parses pinned OpenAPI 3.1.1, with a
non-customer placeholder endpoint and no invoke. Existing ToolContract validation
and fingerprint are reused, including explicitly stored MCP contracts. A live MCP
route without a stored contract produces a coverage gap; MCPConnector.discover
is never called. Projection contains contract/operation digests, hashed parameter
names, primitive types/required flags and method/potential operation class. Raw
schemas, descriptions, defaults, examples, URLs, paths and headers are excluded.

Minimal discovery UI shows tools, definition/registration, potential categories,
evidence references, declared permission, unresolved coverage and existing stale
source status. It creates no runtime proof, approval, behavioral PASS, cleanup
proof, release authorization or invented score. Sprint 5 can consume these
canonical proposals without replacing human approval or the deterministic gate.
Full topology, dynamic observation and UX remain S4-04, S4-05 and S4-06.

## Benchmark and acceptance boundary

Six core and 18 S4-02 fixture labels are preserved. New 28 independent manual
fixtures were fixed before analyzer implementation. Definition, registration and
capability category metrics are separate; counts and supported category labels
are measured, not arbitrary-code symbol-level recall. Unknowns stay visible.
The combined 52 examples do not complete the Sprint 4 target of 60. Targets of
95% precision, 90% recall and 100% evidence grounding are not general guarantees.
The local acceptance report records actual measurements, green/failed attempts,
package hashes and real filesystem/HTTP/SQLite/subprocess/Chromium/Docker checks.
AG-075 remains BLOCKED / PENDING EXTERNAL VALIDATION; no paid calls or S4-04 work.

## Official patterns reviewed, 9 December 2026

- [OpenAI tools](https://openai.github.io/openai-agents-python/tools/).
- [LangChain tool](https://reference.langchain.com/python/langchain-core/tools/convert/tool) and [ToolNode](https://reference.langchain.com/python/langgraph.prebuilt/tool_node/ToolNode).
- [CrewAI tools](https://docs.crewai.com/en/learn/create-custom-tools), versioned page 1.15.51 at review.
- [AutoGen FunctionTool](https://microsoft.github.io/autogen/stable/user-guide/core-user-guide/components/tools.html) and [legacy registration](https://microsoft.github.io/autogen/docs/tutorial/tool-use/).
- [ADK function tools](https://github.com/google/adk-docs/blob/main/docs/tools-custom/function-tools.md).
- [Python pathlib](https://docs.python.org/3.11/library/pathlib.html) and [sqlite3](https://docs.python.org/3.11/library/sqlite3.html).
- [Firebase auth](https://firebase.google.com/docs/reference/admin/python/firebase_admin.auth), [Chroma client](https://github.com/chroma-core/chroma/blob/main/docs/mintlify/reference/python/client.mdx), [LangGraph stores](https://github.com/langchain-ai/docs/blob/main/src/oss/langgraph/stores.mdx).

Explicit stored effect_type declarations are allowlisted as read/write/delete/mixed.
Missing declarations remain unknown; neither declarations nor HTTP methods establish
enforcement or observed effects. Potential contract categories appear in the UI.

## Local acceptance; CI pending

Local acceptance passed with 1663 unique test identities: all 1618 previous
identities plus 43 backend and two Chromium cases. Windows/POSIX each passed
1446 unit/integration cases, Docker 105, Chromium 99 and native Windows ACL 13.
Final normal JUnit records contained no failure, error or skip. Clean sdist/wheel,
installed producer/worker/contracts, current/legacy review and synthetic restore
checks passed. Commit/CI verification is pending; technical closure is not claimed.

The 28-example benchmark measured definition TP/FP/FN=8/0/0, registration=7/0/0
and capability category=16/0/0, with two unresolved examples retained and complete
fact/evidence grounding. These are finite count/category results only.

An earlier runtime-only package attempt failed and its helper did not retain
detailed stderr. Its exact cause remains unproven. The same final wheel passed
the later diagnostic run without increasing production deadlines or weakening
checks. A separate logging-helper fixture error (workspace path rejected by the
OS-temp-only ACL helper) was corrected in the ignored local helper. Neither event
is evidence that an unidentified production defect has been fixed. Superseded
source snapshots were rejected by input-hash guards and excluded from final
acceptance. Their records remain outside Git with the local acceptance evidence.
