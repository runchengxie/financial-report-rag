# Session memory and agent review results

[简体中文](agent-experiments-2026-12-03.zh-CN.md) · [Run the experiments](agent-collaboration.md)

Persistent conversation intent and bounded model collaboration are implemented and tested. The deterministic engine remains the default. On the measured six-question development sample, LangChain review matched the baseline while adding substantial latency. The optional AutoGen configuration completed only part of the sample. These results support retaining the rules engine as the default. Additional benefits from multiple agents require further measurement.

## Conversation memory

The 24 developer/Agent-authored conversations contain 48 turns. Context and action expectations passed 48/48 each. The 36 resolved turns agreed with the explicit canonical engine's numeric/citation projection, including two cutoff refusals. 34 turns returned source-backed answers. Other cases check reset, user/session/market isolation, ambiguous profit and unsafe suffixes. These checks measure engineering contracts and engine agreement. Independent financial accuracy requires separate evaluation. Identity authentication and cross-process serialization remain the caller's responsibility. Reset does not erase historical checkpoints.

## Real-report and local-model comparison

Both model paths use separate worker/verifier contexts, one read-only evidence tool per role, structured final claim shapes and a deterministic publication guard. The verifier reads source-backed evidence separately. A consensus cannot override the engine. This experiment reviews evidence after deterministic intent parsing. Accuracy of the older experimental intent planner requires a separate evaluation.

| Configuration | Correct numeric answers | Citation metadata checks | p50 seconds | p95 seconds | Attempted model calls | Reported tokens |
| --- | --- | --- | --- | --- | --- | --- |
| Rules baseline for LangChain run | 6/6 | 6/6 | 0.346 | 0.454 | 0 | 0 |
| LangChain structured review | 6/6 | 6/6 | 36.683 | 41.362 | 24 | 24862 |
| Rules baseline for AutoGen run | 6/6 | 6/6 | 0.304 | 0.495 | 0 | 0 |
| AutoGen structured review | 3/6 | 3/6 | 38.886 | 43.701 | 24 | 18813 reported, incomplete |

AutoGen refused its three other cases and returned no numerical answers for them. Its reported token sum is a lower bound because interrupted calls lack usage. The configurations differ in prompts and timeout scope (LangChain 30 seconds per request, AutoGen 30 seconds per role). A causal comparison of framework quality requires matched conditions. Latency describes these runs with host resources shared by other task validation. A controlled hardware benchmark requires separate measurements.

Initial unstructured LangChain and AutoGen configurations returned 0/6 supported answers. Those working-tree diagnostic records remain in `langchain-six` and `autogen-six`. These are diagnostic records from unfrozen code with accounting that was subsequently improved. The final measurements use the frozen revisions below. AutoGen's fixed `6311e84` freeform run also returned 0/6, retained as `autogen-final-six`. Adding structured shapes and requiring evidence first was a development iteration on the visible sample. The final result is a development measurement. Unseen-test performance requires a separate assessment. Failed configurations remain available.

## Engineering validation

The final backend passed 507 tests, Ruff, full-model type checks with and without optional AutoGen installed, all 67 provisional intent cases and the synthetic CLI demonstration. Installed-wheel imports were checked outside the source tree. Framework unit tests use real framework message/tool machinery with scripted synthetic peers. Real-model evidence is the separate table above.

At the earlier backend delivery, the PoC document was included by the static site. An initial CI artifact check caught a newly added repository-only relative link. It was changed to an explicit GitHub link. Local site checks then passed Astro diagnostics, 18 Node tests, build, the exact 16-page publication boundary and six desktop/mobile browser checks. That backend delivery did not request or perform Pages publication. The later recorded-replay release and its expanded route scope are documented in the [site guide](https://github.com/runchengxie/financial-report-rag/blob/main/docs/site.md).

The related [Orchestrator handoff PR #11](https://github.com/runchengxie/quant-task-orchestrator/pull/11) is merged at `47e39c4b4300cacc6c21083caf02cefb54d9e352`. It passed 185 tests with eight opt-in integration skips, and main CI passed. Its independent synthetic demonstration covers recovery, worker handoff, restart and generation-fenced acceptance. The two repositories provide independent components. Production Runtime integration requires separate implementation and validation.

## Reproduction record

- Memory and LangChain measured revision is `45e77efdc18cd8978c7f60ce45838d140fb203b4`.
- Final AutoGen measured revision is `7f959d54a959150cb5f9229fd39c4e0871a3e9b7`.
- Framework versions are LangChain 1.5.2, LangGraph 1.2.24, SQLite checkpointer 3.1.3, AutoGen 0.7.5, Python 3.12.16.
- Qwen2.5-0.5B-Instruct GGUF Q4_K_M, official artifact revision `9217f5db79a29953eb74d5343926648285ec7e67`. SHA256 rechecked as `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.
- llama.cpp b12921, CPU, two threads, 8192 context, loopback only. Requested model alias differs from the server's file-path identity. Monetary cost requires separate accounting based on the actual model identity and pricing.
- Input label file SHA256 is `258a3a64fd3188e651c0d73d47a113d9f23934dbbec80e6afd2811ce42f497f7`.
- Selected six-case SHA256 is `9ac783d78e71e224ca5bd7cc1d6f3c8791b0553255692b4cea9df2c779ef4601`.
- Private artifacts remain under `DATA_ROOT/financial-report-rag/experiments/20261203-agent-memory/`. `memory-24/report.json`, `langchain-final-six/results.json`, `autogen-structured-six/results.json` and per-case `responses-*.json` retain actual outputs. Runtime state/raw transcripts are not committed.

Case IDs are `600519-2023-{value,growth}-{revenue,attributable_net_income,adjusted_attributable_net_income}`. They cover one company and one report only. Source dates, units and hashes remain those of the pinned corpus. Agents authored and cross-reviewed these six development-visible labels. Independent human gold still requires authorship and review. Monetary cost, broad generalization and customer adoption were not measured.
