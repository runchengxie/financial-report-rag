# Project boundaries

- Build a financial-report evidence demo, not investment advice or a trading system.
- Never present synthetic fixtures as real financial disclosures or claim production customer deployments.
- Default documentation is English; maintain README.zh-CN.md with reciprocal language links.
- Keep documents, databases, outputs and runtime state under DATA_ROOT/financial-report-rag, not Git. Small explicitly synthetic test fixtures may live in tests.
- Keep credentials outside Git and never log secrets. Do not publish a public remote without explicit visibility confirmation.
- The Apple workflow uses LlamaIndex retrieval, LangGraph, read-only SQLite queries and allowlisted Decimal calculations. A-share answers use pinned report profiles and Decimal directly. RAGFlow is an optional future retrieval backend, not a mandatory dependency.
- Queries must not execute arbitrary generated SQL or code. Preserve fiscal period, currency, units, publication date and source identity. Refuse unsupported or inconsistent evidence.
- Validation: `uv run pytest`, `uv run ruff check .`, `uv run financial-report-rag demo` and `uv run python -m financial_report_rag.query_evaluate --partition all`. Run `uv run --locked --group models ty check src/financial_report_rag` for the full package type gate. For site changes run `npm ci --prefix site`, Astro check, Node tests, build, artifact validation and Playwright browser checks as documented in `docs/site.md`. Real-model and real-report validation must be reported separately from synthetic/offline tests.
- Coordinate file ownership between agents; integrator owns Git operations. Do not commit or push from delegated implementation tasks.
