# Financial-report evidence demo

[简体中文](README.zh-CN.md) · [Live showcase](https://runchengxie.github.io/financial-report-rag/)

This demo answers supported financial-report questions with source citations and Decimal calculations. It uses LlamaIndex retrieval, LangGraph workflows and read-only SQLite queries. Its scope is learning and portfolio demonstration of financial evidence workflows. Customer deployment and investment decisions require their own validation and professional review.

The English-default interface supports Chinese and English questions about Apple FY2024 and six pinned A-share annual reports. A-share coverage includes 贵州茅台, 美的集团 and 宁德时代 for FY2023/FY2024. Answers cover revenue and supported profit definitions, including YoY growth. Missing or unsupported evidence leads to clarification or refusal.

Rules and BM25 remain the defaults. The experimental local planner performed poorly on the recorded long questions. The [A-share experiment guide](docs/a-share-models.md) preserves the 60-case agent-reviewed results and CPU model/vector measurements. SEC live-import attempts ended with HTTP 403 responses. Validation currently covers the offline parser.

The live showcase replays recorded outcomes in the browser. Use the local application to run questions against supported reports. The site was first published at `f22d50a` after PR #6 merged. Reviewed local-application media from `c2f4d9f` is available in [demo-20261202](https://github.com/runchengxie/financial-report-rag/releases/tag/demo-20261202). Check [Actions](https://github.com/runchengxie/financial-report-rag/actions) for the current deployment status. Pages updates use the manually authorized publication workflow.

## Start

Install Python 3.12 and uv. Set DATA_ROOT to an external data directory, then run the offline demo or Streamlit interface.

```bash
export DATA_ROOT=/absolute/path/to/data
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/development"
uv sync --locked
uv run financial-report-rag demo
uv run streamlit run src/financial_report_rag/ui.py
```

The fictional example grows from USD 100 million in FY2023 to USD 125 million in FY2024, a 25.00% increase. Real-report acquisition needs network access on the first load. Later loads verify and reuse the stored report, index and financial database.

Read the [development and demonstration guide](docs/guide.md) for checks, data contracts and evidence limits. The Apple PDF comes from an AnnualReports mirror, with curated publication metadata and one-based PDF page citations. English report retrieval is lexical, and question parsing supports bounded wording. RAGFlow has an optional REST adapter tested with mocks. Live RAGFlow service validation is a separate next step.

The [maintenance record](docs/maintenance-2026-12-02.md) documents the initial plain-language audit and its check scope.

See [site setup and publication](docs/site.md) for static builds, browser checks and the manual Pages workflow.

See [evaluation readiness and recording](docs/evaluation-readiness.md) for the type gate, cache migration and independent human handoff.

See [PoC briefing and acceptance](docs/poc.md) for the ten-minute demonstration, discovery worksheet and planned experiments.

Optional [session memory](docs/memory.md), [bounded LangChain/LangGraph agent review](docs/agent-collaboration.md) and an [AutoGen comparison](docs/autogen.md) extend the local library and evaluation commands. The deterministic engine remains the default; implementation tests and local-model measurements are reported separately. The static website replays curated memory and agent-review records; live execution remains in the local library and application.

[Measured outcomes and limitations](docs/agent-experiments-2026-12-03.md).

Generate a [source-backed annual comparison brief](docs/annual-brief.md) with evidence labels, original-versus-comparative tie-outs, per-metric readiness and localized HTML/JSON output. The website replays verified Maotai, cutoff and CATL mismatch records.
