# Financial Report RAG

[简体中文](README.zh-CN.md)

An evidence-first financial-report demo combining document retrieval, structured financial queries and deterministic calculations. It is a learning/portfolio project, not an investment advisory service or a production customer deployment.

## Initial scope

The first milestone is an offline, reproducible demonstration with **explicitly synthetic company disclosures**. Its purpose is to test provenance and calculation boundaries before introducing real reports or model-generated plans.

- LlamaIndex: document nodes and retrieval.
- LangGraph: explicit orchestration of retrieval, database lookup, calculation and answer/refusal.
- SQLite: parameterized financial lookups, not model-generated SQL.
- Decimal: allowlisted calculations, not arbitrary code execution.

No API key should be needed for the offline milestone. Offline retrieval does not establish semantic-search quality, and synthetic tests do not establish real financial accuracy.

## Run the offline scaffold

Requires Python 3.12 and uv. Choose an external data directory before running:

```bash
export DATA_ROOT=/absolute/path/to/data
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/bootstrap"
uv sync --python 3.12 --locked
uv run financial-report-rag demo
uv run pytest
uv run ruff check .
```

The demo reports fictional Orbit Widgets revenue changing from USD 100 million in FY2023 to USD 125 million in FY2024: **25.00%**. To exercise publication-cutoff refusal:

```bash
uv run financial-report-rag growth --company "Orbit Widgets" --year 2024 --as-of 2025-02-28
```

This intentionally exits with code 2: the synthetic FY2024 report is published on March 1, 2025.

**The synthetic command is a scaffold, not a full RAG assistant.** It uses LlamaIndex keyword matching over preselected synthetic reports and LangGraph orchestration with template answers. Separate real PDF retrieval and Chinese UI are described below. There is no arbitrary natural-language understanding or LLM generation. Synthetic filenames are not real disclosure citations.

## Data boundary

Keep runtime data and generated artifacts under `DATA_ROOT/financial-report-rag`. Do not commit real disclosures, databases, API credentials, licensed research or private company data. Public accessibility does not itself authorize redistribution. Future real-report inputs need a source URL, publication date, checksum and license/usage assessment.

## Public report retrieval and Chinese interface

Results are presented as metric cards with explicit fiscal periods, Chinese currency units and calculation explanations. Source excerpts and technical JSON are available in collapsed details rather than replacing the answer. Synthetic results remain prominently labeled. Changing query inputs hides outdated results until rerun; financial figures are not model-generated investment conclusions.

```bash
uv run streamlit run financial_report_rag/ui.py
```

The Chinese interface has separate synthetic calculations, real-report evidence and optional RAGFlow tabs. Downloading the pinned Apple FY2024 report requires network access. It is sourced from an **AnnualReports third-party mirror**, not the issuer host; the manifest also records the SEC provenance URL, manually curated publication date, checksum and usage limitation. Raw PDFs stay outside Git. Search currently uses English lexical BM25 scoring through LlamaIndex, not semantic embeddings; use English queries for this English report. Citations use one-based **PDF page numbers**, not printed page labels. Real-report search is extractive. A separate narrow parser now reads consolidated revenue and net income from the pinned Apple statement on PDF page 32 into an external SQLite database. LangGraph links retrieved statement evidence to read-only facts and Decimal growth calculations. Comparative years use the FY2024 report publication cutoff, not their original-year publication dates. This is not a general financial-statement parser.

To reproduce four real-document retrieval/scope smoke checks after downloading through the UI:

```bash
uv run python -m financial_report_rag.evaluate /absolute/path/to/acquisition/manifest.json
```

GitHub Actions runs offline tests and lint on PRs; real-report smoke needs a separately acquired PDF and is not part of CI.

Actual smoke: 246 text chunks; answer-free net-sales and net-income queries each retrieved the expected statement amounts on PDF page 32 within top 10. These two manual checks are **not a quality benchmark**. Source SHA256: `ec74758cd767465362c641cf2fd5d8fedd477aed2bf7f62117e67610435dcb88`.

RAGFlow REST configuration uses `RAGFLOW_BASE_URL`, `RAGFLOW_API_KEY`, `RAGFLOW_DATASET_ID` in the server environment. Never commit credentials. This adapter is **mock-tested only**; no real RAGFlow service or comparative evaluation has been run. It is an alternate retrieval interface, not a verified substitute with equivalent time/permission filtering.

## Roadmap (some initial steps implemented)

1. Offline synthetic end-to-end pipeline and boundary tests.
2. Public-report ingestion with page-level provenance and manually verified financial facts.
3. A versioned evaluation set covering retrieval, numerical accuracy, citation support and refusal.
4. Optional RAGFlow retrieval adapter is mock-tested; live backend and like-for-like evaluation remain pending. RAGFlow is not a mandatory dependency.
5. Chinese interface is implemented; optional model integration remains pending.

## What this does not prove

This project does not demonstrate production RAG deployment, customer acceptance, regulatory compliance, autonomous multi-agent delivery or investment performance. Financial periods, publication cutoffs, currency, units and consolidation scope must be checked independently when adding real data.
