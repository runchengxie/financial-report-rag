# Bounded agent review experiments

[简体中文](agent-collaboration.zh-CN.md) · [Memory](memory.md) · [AutoGen comparison](autogen.md)

The default financial engine remains stateless and deterministic. Optional model
review uses actual LangChain model/tool calls and a LangGraph worker/verifier
workflow. This is an engineering experiment on the existing fixed corpus, not a
customer deployment or a claim that multiple agents improve financial accuracy.

## Execute a review

```python
from financial_report_rag.agent_workflow import (
    LangChainReviewer, local_chat_model, run_collaboration,
)

worker = LangChainReviewer(local_chat_model(
    base_url='http://127.0.0.1:18769', model='local-tool-capable-model'))
verifier = LangChainReviewer(local_chat_model(
    base_url='http://127.0.0.1:18769', model='local-tool-capable-model'))
result = run_collaboration('贵州茅台2024财年营业收入', as_of='2025-06-01',
                           worker=worker, verifier=verifier)
```

Prepare the pinned reports first and point `CNINFO_CORPUS_ROOT` at the acquired
corpus. No report is downloaded implicitly by this path. The local model factory
uses numeric loopback, a non-secret placeholder key, no ambient proxy, 30-second
request timeouts, no provider retries and at most 384 output tokens per call.
It does not read credentials or expose an arbitrary remote endpoint.

Each role receives a fresh message context. The worker must invoke the sole
zero-argument read-only evidence tool once. The verifier receives the proposal
as untrusted data and reads the evidence independently. A final structured claim
must match the source-backed amount, metric, fiscal year, unit and evidence hash.
Source bytes and cutoff are revalidated on every tool read and before returning.
The returned number always comes from the deterministic engine, never model arithmetic.
The verifier is a separate context, not an independent human reviewer or necessarily
a different model; correlated errors remain possible.

There are at most two role pairs and two model calls per role (eight calls total).
Malformed calls/claims and source changes refuse; a verifier disagreement permits
one new proposal attempt. Exhaustion returns `agent_verification_failed` without
an answer. `reported_token_stop` is an observed-usage threshold checked after a
role, not a prepaid hard token cap: it can overshoot and provider usage can be
missing. `usage_complete` makes missing accounting visible. Trusted custom models
and evidence callbacks must enforce their own timeout; the loopback factory bounds
model requests. Source I/O is synchronous, without a whole-workflow wall-clock deadline.

## Reproduce comparisons

```sh
uv sync --locked --group models --group autogen
uv run python -m financial_report_rag.agent_evaluate /external/source-gold.json \
  --framework langchain --model local-tool-capable-model \
  --output-dir "$DATA_ROOT/financial-report-rag/experiments/my-agent-comparison" \
  --source-revision EXACT_GIT_COMMIT
```

Use `uv run --group autogen python -m financial_report_rag.agent_evaluate`
with `--framework autogen` for the isolated archived-framework comparison. Both
variants run the same selected cases and current deterministic baseline; `--limit`
selects the first N case IDs and records them. Output directories must be new,
absolute and outside the checkout. The result preserves case/input hashes, source
revision, per-case failures, exact numeric and citation-metadata checks, p50/p95
latency, model calls, reported tokens and missing-usage indicators. Optional audit
callbacks save raw model responses beside the private results; public answers and
audit event summaries contain no raw model transcript or local source paths.
No measured improvement or monetary cost is inferred from token counts. A label
set available during development is not an independent benchmark.

For conversation evaluation:

```sh
uv run python -m financial_report_rag.memory_evaluate \
  --output-dir "$DATA_ROOT/financial-report-rag/experiments/my-memory-comparison" \
  --source-revision EXACT_GIT_COMMIT
```

This uses 24 developer/Agent-authored two-turn conversations. It compares declared
slot/action expectations, stateless behavior and the explicit canonical engine's
numeric/citation projection. Agreement with that engine is not independent accuracy.
Reset clears active context, not historical checkpoints; see the retention and
single-writer restrictions in the memory guide. Runtime databases stay outside Git.
