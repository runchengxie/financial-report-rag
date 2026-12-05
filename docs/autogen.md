# AutoGen comparison

[简体中文](autogen.zh-CN.md)

The optional `autogen` dependency group provides an AutoGen AgentChat comparison adapter. AutoGen is archived. Use this for learning and comparison, with LangGraph remaining the primary runtime. See the [official repository](https://github.com/microsoft/autogen).

`AutoGenReviewer(model_client, timeout=30).review(question, read_evidence, proposal=None)` returns `{"claim": ..., "events": ...}`. Give the collaboration coordinator separate worker and verifier instances. Every invocation creates a fresh `AssistantAgent` context, calls the zero-argument `read_financial_evidence` tool once and allows one model reflection. Verification adds a `supported` or `rejected` verdict to the five evidence claim fields. Malformed output and unauthorized tool requests fail closed. The coordinator verifies evidence and decides whether a correction is allowed.

Supply an AutoGen-compatible model client configured outside the repository. Never place API keys in prompts or fixtures. Returned events contain role, framework, token usage and tool execution metadata, without raw tool payloads or model text. The synchronous adapter requires a caller without a running asyncio event loop. Its timeout bounds asynchronous model operations. The trusted evidence callback must itself return promptly.

Tests use AutoGen's real `ReplayChatCompletionClient` with scripted synthetic messages and function calls. They check framework orchestration and failure boundaries. Real-model and real-report validation require separate runs.

Both comparison adapters request the same strict JSON claim shape. The worker returns five fields, and verification adds a verdict. AutoGen uses `AssistantAgent.output_content_type` with strict Pydantic models and rejects extra fields and boolean years. The injected client must support structured output. The schema constrains output shape. The coordinator separately validates the evidence values in every claim. Results apply to each configuration with its own prompts and tool behavior. A controlled causal framework comparison requires matched conditions. Optional audit callbacks capture raw model responses before AssistantAgent message validation. Callers must retain those records outside Git.

The recording proxy runs after the underlying model client returns and before AssistantAgent validates its final message. A provider client may validate structured output inside its own call, so those failures can lack raw text and usage. The audit marks unknown usage as incomplete. Complete records of these failures require support from the provider client.
