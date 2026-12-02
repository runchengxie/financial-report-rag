# Development, experiments and demonstration

[简体中文](guide.zh-CN.md) · [Project overview](../README.md)

## Supported workflow

The original numerical workflow executes Apple FY2024 revenue/net-income questions. [The A-share extension](a-share-models.md) adds six pinned annual reports and separate CNY profit definitions. Chinese/English question parsing is deterministic and bounded. Use an explicit fiscal year, such as `Apple FY2024 revenue growth` or `苹果2024财年营收同比增长率`. The application asks for clarification when slots are missing. Additional companies, unsupported metrics and ambiguous calendar years do not silently default. The caller controls the evidence cutoff. Microsoft questions require Microsoft reports, which the application has not loaded.

The flow is question → constrained intent → corpus validation → retrieval → read-only lookup → Decimal calculation → cited answer/refusal. The original `query.validate_plan` validates the Apple/Microsoft schema. The optional local-model extension has a separate strict validator and performs actual loopback model calls. Rules remain default. That validator checks schema and scope. Correct question interpretation still requires evaluation. There is no model-generated SQL, code, or narrative explanation.

## Setup and routine checks

Install Python 3.12 and uv. Resolve DATA_ROOT before running. It must be outside the repository. Use a dedicated environment and task data namespace for concurrent testing.

```bash
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/development"
uv sync --locked
uv run pytest
uv run ruff check .
uv run financial-report-rag demo
uv run python -m financial_report_rag.query_evaluate
uv run streamlit run financial_report_rag/ui.py
```

English is the UI default. The language selector retains a Chinese selection for the current session. It does not promise cross-browser persistence. Locale catalogs use stable semantic keys and English fallback.

## Report and database reuse

The report button reuses a catalog-matching acquisition after checking its manifest and source hash. It builds/reuses a JSON text-node index keyed by source checksum, complete metadata, parser version and chunking configuration. Facts database receipts also bind source identity and parser revision. Cached rows are revalidated against the PDF. Reuse reduces repeated downloads, indexing and database creation. Each load still verifies the evidence.

An explicit `library.load_or_acquire(refresh=True)` makes a new acquisition. It does not delete old material. Corrupt known source acquisitions fail closed. Corrupt derived artifacts can be rebuilt. There is no cleanup job or shared current/latest pointer. Local file locks currently target Unix/Linux (`fcntl`). Catalog provenance and locally recorded checksums support local source checks. They cannot authenticate the publisher. The owner must control storage access. JSON avoids executable pickle payloads but does not prevent coordinated tampering of content and its checksum.

Raw PDFs, manifests, indexes, databases and runtime artifacts stay under the configured data root. The Apple PDF catalog uses an AnnualReports mirror and records a separate SEC reference. The mirror is hosted by a third party. PDF citations count pages from one in file order. Printed page labels can differ. Publication dates are curated metadata and have not been verified live.

## Evaluation and experiment evidence

The available checks cover different evidence scopes.

1. Offline synthetic unit/UI tests establish engineering behavior.
2. `query_evaluate` measures developer-authored intent cases. Its development/holdout split is provisional. The cases lack independent financial gold labels and cannot establish general natural-language understanding.
3. The existing real-PDF smoke checks confirm two curated retrieval amounts and company/publication filtering on a particular source hash. Their coverage is limited to those checks.
4. SEC parsing remains an offline spike. The A-share extension separately records actual local-model and multilingual-embedding runs. See its linked guide.

Run the original real-report smoke against an existing acquisition.

```bash
uv run python -m financial_report_rag.evaluate /absolute/path/to/acquisition/manifest.json
```

For a future quality set, independently review complete relevant evidence passages, exact Decimal amounts, financial period, unit, publication/version and expected refusal. Keep paraphrases of the same question family/report from leaking across development and held-out evaluation. Report retrieval recall@k/MRR, numeric exactness, citation support and refusal precision/recall separately, with denominators. The initial target was roughly 60 independently reviewed end-to-end questions over a few companies and report years. The [A-share extension](a-share-models.md) now records 60 source-grounded, agent-cross-reviewed cases. Those cases remain limited by their visible profiles and repeated question families. Human-reviewed financial gold remains future work.

### SEC companyfacts spike

`xbrl.parse_companyfacts` consumes caller-supplied JSON, an explicit CIK, metric, duration and cutoff. It selects an unambiguous eligible 10-K USD observation and preserves taxonomy tag, accession, period and filing date. It refuses conflicting latest versions and competing revenue tags. This narrow importer excludes company-specific extension tags and 10-K/A. Generic IFRS support and PDF reconciliation remain unsupported. Companyfacts values are in base USD. The Apple PDF table uses USD millions.

```bash
uv run python scripts/experiment.py xbrl /absolute/path/companyfacts.json \
  --cik 0000320193 --metric revenue --start 2023-10-01 --end 2024-09-28 \
  --as-of 2024-11-01
```

Live Apple/Microsoft SEC requests during the exploration returned HTTP 403. No live multi-company import was validated. Respect source access policies. Do not rotate credentials to bypass a 403 or claim coverage from the failed requests.

### Retrieval comparison spike

`retrieval_experiment.compare_retrieval` compares scoped BM25 with optional caller-supplied vectors or scores and reciprocal-rank fusion. Company, fiscal-period and publication filtering occurs before candidate selection. `evaluate_queries` reports macro recall@k and truncated MRR on caller-provided relevance IDs. External inputs/labels are explicitly unverified. No embeddings are fabricated or automatically downloaded.

```bash
uv run python scripts/experiment.py retrieval \
  /absolute/path/acquisition/manifest.json /absolute/path/labels.json
```

Each labels entry supplies `query`, `company`, `as_of`, `fiscal_period`, and `relevant_ids`. Optional `external_scores` or `external_vectors` plus `query_vector` are keyed by the stable IDs from `library.load_or_index(...).nodes`. Pin the same source, chunking, model and labels for comparisons. A lexical-only run does not validate semantic retrieval. The A-share guide records a multilingual E5 and fusion comparison. Further experiments can compare bilingual term mapping + BM25 and other multilingual dense models, such as BGE-M3, before adding a reranker. Record model revision, hardware, indexing time, p50/p95 latency, memory, token usage and any API charges. No cost/latency promises are made yet.

## Headless browser checks

Install the optional group and matching Chromium. Do not borrow another repository's Playwright dependency or assume cached browser revisions match.

```bash
uv sync --locked --group browser
uv run --group browser playwright install --with-deps chromium
# Terminal 1: use a task-specific DATA_ROOT and an available port.
uv run streamlit run financial_report_rag/ui.py --server.headless true \
  --server.address 127.0.0.1 --server.port 18743
# Terminal 2: output must be outside the source checkout.
uv run --group browser python scripts/browser_smoke.py \
  --url http://127.0.0.1:18743 \
  --artifacts "$DATA_ROOT/financial-report-rag/experiments/browser-smoke"
```

The browser script checks English default, synthetic calculation, stale-result invalidation and the missing-report boundary. It saves a screenshot and trace. AppTest covers language switching and additional state/error behavior. Real-PDF download and paid model calls are deliberately excluded from offline browser smoke. An optional GitHub Actions job installs the matching headless shell and runs this script with isolated temporary data.

## Five-minute solution demonstration

1. Explain how the application retrieves and verifies financial evidence while keeping company, period and disclosure date consistent.
2. Load the existing report, ask one supported Chinese question and show the numeric answer.
3. Open citations and calculation details. Distinguish PDF page order from printed labels.
4. Move the cutoff before publication and show refusal. Ask an ambiguous/unsupported question and show clarification/refusal.
5. Show separate evaluation evidence, current coverage, deployment options and measured resource costs.

The single-user local demo has no tenant authorization, customer acceptance or production operations validation. Before a customer pilot, agree data access/retention, authentication, deployment network, audit visibility, concurrency and acceptance metrics. Add only the controls that the agreed pilot actually needs. The demo does not substantiate past customer or state-owned-enterprise delivery experience.

[Validation record](validation-2026-12-02.md)

## References

- [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
- [LangGraph workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LlamaIndex rank fusion](https://developers.llamaindex.ai/python/framework/integrations/retrievers/reciprocal_rerank_fusion/)
- [BGE-M3 model card](https://huggingface.co/BAAI/bge-m3)
- [Streamlit caching](https://docs.streamlit.io/develop/concepts/architecture/caching)
- [Playwright CI](https://playwright.dev/python/docs/ci)
