# Development, experiments and demonstration

[简体中文](guide.zh-CN.md) · [Project overview](../README.md)

The Python package lives in `src/financial_report_rag/`. Tests remain in `tests/`, operational helpers in `scripts/`, and the Astro website in `site/`. Run `uv sync --locked` before importing the package or starting the UI. Editable installation resolves imports from `src/`, while the distribution keeps the import name `financial_report_rag` and CLI `financial-report-rag`. The wheel includes both locale catalogs. CI installs the built wheel and checks imports and the CLI from outside the checkout.

## Supported workflow

The original numerical workflow executes Apple FY2024 revenue/net-income questions. [The A-share extension](a-share-models.md) adds six pinned annual reports and separate CNY profit definitions. Chinese/English question parsing is deterministic and bounded. Use an explicit fiscal year, such as `Apple FY2024 revenue growth` or `苹果2024财年营收同比增长率`. The application asks for clarification when slots are missing. Additional companies, unsupported metrics and ambiguous calendar years trigger clarification or refusal. The caller controls the evidence cutoff. Microsoft questions require a separately loaded Microsoft corpus. The current application corpus covers the sources listed above.

The flow is question → constrained intent → corpus validation → retrieval → read-only lookup → Decimal calculation → cited answer/refusal. The original `query.validate_plan` validates the Apple/Microsoft schema. The optional local-model extension has a separate strict validator and performs actual loopback model calls. Rules remain default. That validator checks schema and scope. Correct question interpretation still requires evaluation. SQL, calculations and answer formatting follow application-owned deterministic paths.

## Setup and routine checks

Install Python 3.12 and uv. Resolve DATA_ROOT before running. It must be outside the repository. Use a dedicated environment and task data namespace for concurrent testing.

```bash
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/development"
uv sync --locked
uv run pytest
uv run ruff check .
uv run financial-report-rag demo
uv run python -m financial_report_rag.query_evaluate
uv run streamlit run src/financial_report_rag/ui.py
```

English is the UI default. The language selector retains a Chinese selection for the current session. Selection persistence is scoped to that session. Locale catalogs use stable semantic keys and English fallback.

## Report and database reuse

The report button reuses a catalog-matching acquisition after checking its manifest and source hash. It builds/reuses a JSON text-node index keyed by source checksum, complete metadata, parser version and chunking configuration. Facts database receipts also bind source identity and parser revision. Cached rows are revalidated against the PDF. Reuse reduces repeated downloads, indexing and database creation. Each load still verifies the evidence.

An explicit `library.load_or_acquire(refresh=True)` makes a new acquisition. Existing acquisitions are retained. Corrupt known source acquisitions fail closed. Corrupt derived artifacts can be rebuilt. Acquisitions use distinct retained paths, with cleanup managed explicitly by the owner. Local file locks currently target Unix/Linux (`fcntl`). Catalog provenance and locally recorded checksums support local source checks. Publisher authentication requires an independent trust mechanism. The owner must control storage access. JSON stores inert data. Detecting coordinated content/checksum replacement requires a separately trusted integrity record.

Raw PDFs, manifests, indexes, databases and runtime artifacts stay under the configured data root. The Apple PDF catalog uses an AnnualReports mirror and records a separate SEC reference. The mirror is hosted by a third party. PDF citations count pages from one in file order. Printed page labels can differ. Publication dates use offline entries curated in the fixed source configuration.

## Evaluation and experiment evidence

The available checks cover different evidence scopes.

1. Offline synthetic unit/UI tests establish engineering behavior.
2. `query_evaluate` measures developer-authored intent cases. Its development/holdout split is provisional. The evidence stage is developer-authored intent regression. Independent financial gold and broader language evaluation require separate datasets.
3. The existing real-PDF smoke checks confirm two curated retrieval amounts and company/publication filtering on a particular source hash. Their coverage is limited to those checks.
4. SEC parsing remains an offline spike. The A-share extension separately records actual local-model and multilingual-embedding runs. See its linked guide.

Run the original real-report smoke against an existing acquisition.

```bash
uv run python -m financial_report_rag.evaluate /absolute/path/to/acquisition/manifest.json
```

For a future quality set, independently review complete relevant evidence passages, exact Decimal amounts, financial period, unit, publication/version and expected refusal. Keep paraphrases of the same question family/report from leaking across development and held-out evaluation. Report retrieval recall@k/MRR, numeric exactness, citation support and refusal precision/recall separately, with denominators. The initial target was roughly 60 independently reviewed end-to-end questions over a few companies and report years. The [A-share extension](a-share-models.md) now records 60 source-grounded, agent-cross-reviewed cases. Those cases remain limited by their visible profiles and repeated question families. Independent human financial labeling is the next evidence stage.

### SEC companyfacts spike

`xbrl.parse_companyfacts` consumes caller-supplied JSON, an explicit CIK, metric, duration and cutoff. It selects an unambiguous eligible 10-K USD observation and preserves taxonomy tag, accession, period and filing date. It refuses conflicting latest versions and competing revenue tags. This narrow importer excludes company-specific extension tags and 10-K/A. Generic IFRS support and PDF reconciliation are separate extensions. Companyfacts values are in base USD. The Apple PDF table uses USD millions.

```bash
uv run python scripts/experiment.py xbrl /absolute/path/companyfacts.json \
  --cik 0000320193 --metric revenue --start 2023-10-01 --end 2024-09-28 \
  --as-of 2024-11-01
```

Live Apple/Microsoft SEC requests during the exploration returned HTTP 403. Live multi-company import validation remains a follow-up task. Respect source access policies. Do not rotate credentials to bypass a 403 or claim coverage from the failed requests.

### Retrieval comparison spike

`retrieval_experiment.compare_retrieval` compares scoped BM25 with optional caller-supplied vectors or scores and reciprocal-rank fusion. Company, fiscal-period and publication filtering occurs before candidate selection. `evaluate_queries` reports macro recall@k and truncated MRR on caller-provided relevance IDs. External input and label provenance is recorded as caller-supplied, with independent verification assigned to the experiment owner. Embedding experiments require explicitly supplied model files or caller-provided vectors.

```bash
uv run python scripts/experiment.py retrieval \
  /absolute/path/acquisition/manifest.json /absolute/path/labels.json
```

Each labels entry supplies `query`, `company`, `as_of`, `fiscal_period`, and `relevant_ids`. Optional `external_scores` or `external_vectors` plus `query_vector` are keyed by the stable IDs from `library.load_or_index(...).nodes`. Pin the same source, chunking, model and labels for comparisons. A lexical-only run measures lexical retrieval. Semantic retrieval requires a model-backed comparison. The A-share guide records a multilingual E5 and fusion comparison. Further experiments can compare bilingual term mapping + BM25 and other multilingual dense models, such as BGE-M3, before adding a reranker. Record model revision, hardware, indexing time, p50/p95 latency, memory, token usage and any API charges. Cost and latency conclusions require measurements under the intended workload.

## Headless browser checks

Install the optional group and matching Chromium. Use this repository’s locked Playwright dependency and verify the matching browser revision.

```bash
uv sync --locked --group browser
uv run --group browser playwright install --with-deps chromium
# Terminal 1: use a task-specific DATA_ROOT and an available port.
uv run streamlit run src/financial_report_rag/ui.py --server.headless true \
  --server.address 127.0.0.1 --server.port 18743
# Terminal 2: output must be outside the source checkout.
uv run --group browser python scripts/browser_smoke.py \
  --url http://127.0.0.1:18743 \
  --artifacts "$DATA_ROOT/financial-report-rag/experiments/browser-smoke"
```

The browser script checks English default, synthetic calculation, stale-result invalidation and the missing-report boundary. It saves a screenshot and trace. AppTest covers language switching and additional state/error behavior. Offline browser smoke uses synthetic data and local application behavior. Real-PDF acquisition and model calls belong to separate experiments. An optional GitHub Actions job installs the matching headless shell and runs this script with isolated temporary data.

## Five-minute solution demonstration

1. Explain how the application retrieves and verifies financial evidence while keeping company, period and disclosure date consistent.
2. Load the existing report, ask one supported Chinese question and show the numeric answer.
3. Open citations and calculation details. Distinguish PDF page order from printed labels.
4. Move the cutoff before publication and show refusal. Ask an ambiguous/unsupported question and show clarification/refusal.
5. Show separate evaluation evidence, current coverage, deployment options and measured resource costs.

The current validation stage is a single-user local demonstration. Tenant authorization, customer acceptance and production operations require pilot-specific validation. Before a customer pilot, agree data access/retention, authentication, deployment network, audit visibility, concurrency and acceptance metrics. Add only the controls that the agreed pilot actually needs. Record pilot outcomes separately from this demonstration.

[Validation record](validation-2026-12-02.md)

## References

- [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
- [LangGraph workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LlamaIndex rank fusion](https://developers.llamaindex.ai/python/framework/integrations/retrievers/reciprocal_rerank_fusion/)
- [BGE-M3 model card](https://huggingface.co/BAAI/bge-m3)
- [Streamlit caching](https://docs.streamlit.io/develop/concepts/architecture/caching)
- [Playwright CI](https://playwright.dev/python/docs/ci)
