# Financial-report evidence demo

[简体中文](README.zh-CN.md) · [Static showcase setup and review](docs/site.md)

A bounded, traceable financial-report demo combining LlamaIndex retrieval, LangGraph workflows, read-only SQLite queries and Decimal calculations. It is a learning/portfolio project, not investment advice or a production customer deployment.

## Current scope

- Bilingual UI with English default, Chinese switch, metric cards and expandable evidence.
- Offline synthetic workflow, clearly separated from real disclosures.
- Bounded Chinese/English question parsing for revenue/net income and YoY growth; numerical execution covers Apple FY2024 plus six pinned A-share annual reports. Rules remain default; optional local-model plans cannot override supported scope or generate SQL/code.
- Real Apple report BM25 retrieval, one-based PDF page citations and a narrow verified statement parser. The PDF comes from an AnnualReports mirror, not an issuer server; publication dates are curated, not live-verified.
- Hash/provenance-checked report reuse, versioned JSON indexes and validated financial database reuse.
- Developer-authored intent evaluation, unit/UI tests and optional Playwright headless smoke.
- A-share source acquisition, explicit CNY units/restatement columns, and 60 source-grounded agent-cross-reviewed cases. Real CPU model/vector experiments are recorded: BM25 remains default; the small local planner is experimental and weak on long questions. SEC live import remains unvalidated after 403 responses.

## Start

Requires Python 3.12 and uv. Set DATA_ROOT to an external data directory first:

```bash
export DATA_ROOT=/absolute/path/to/data
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/development"
uv sync --locked
uv run financial-report-rag demo
uv run streamlit run financial_report_rag/ui.py
```

The synthetic example grows from USD 100 million in FY2023 to USD 125 million in FY2024: **25.00%**. It is fictional. The first real-report acquisition requires network access; subsequent verified loads reuse the stored report. English report retrieval remains lexical; the bounded question planner is not a general translator or semantic search engine.

Start with [A-share sources and measured local-model results](docs/a-share-models.md).

See the [development, experiment and demonstration guide](docs/guide.md) for validation, browser tests, data contracts, experimental APIs, evidence limitations and the next quality milestones. RAGFlow remains an optional mocked REST adapter, not a validated service or a main-flow dependency.
