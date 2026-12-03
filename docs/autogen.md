# AutoGen comparison

[简体中文](autogen.zh-CN.md)

The optional `autogen` dependency group provides an AutoGen AgentChat comparison adapter. AutoGen is archived; use this for learning and comparison, with LangGraph remaining the primary runtime. See the [official repository](https://github.com/microsoft/autogen).

`AutoGenReviewer(model_client, timeout=30).review(question, read_evidence, proposal=None)` returns `{"claim": ..., "events": ...}`. Give the collaboration coordinator separate worker and verifier instances. Every invocation creates a fresh `AssistantAgent` context, calls the zero-argument `read_financial_evidence` tool once and allows one model reflection. Verification adds a `supported` or `rejected` verdict to the five evidence claim fields. Malformed output and unauthorized tool requests fail closed. The coordinator verifies evidence and decides whether a correction is allowed.

Supply an AutoGen-compatible model client configured outside the repository. Never place API keys in prompts or fixtures. Returned events contain role, framework, token usage and tool execution metadata, without raw tool payloads or model text. The synchronous adapter requires a caller without a running asyncio event loop. Its timeout bounds asynchronous model operations; the trusted evidence callback must itself return promptly.

Tests use AutoGen's real `ReplayChatCompletionClient` with scripted synthetic messages and function calls. They check framework orchestration and failure boundaries; they are not real-model or real-report validation.

Both comparison adapters request the same strict JSON claim shape: five fields for the worker, with a verdict added for verification. AutoGen uses `AssistantAgent.output_content_type` with strict Pydantic models and rejects extra fields and boolean years. The injected client must support structured output. The schema constrains shape, not evidence values; the coordinator still validates every claim. Different framework prompts and tool behavior mean this is not a controlled causal comparison of frameworks. Optional audit callbacks capture raw model responses before AssistantAgent message validation; callers must retain those records outside Git.

The recording proxy runs after the underlying model client returns and before AssistantAgent validates its final message. A provider client may validate structured output inside its own call, so those failures can lack raw text and usage. Unknown usage remains marked incomplete; the audit does not guarantee capture of every failed provider response.
