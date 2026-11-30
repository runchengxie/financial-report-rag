# Project boundaries

- Build a financial-report evidence demo, not investment advice or a trading system.
- Never present synthetic fixtures as real financial disclosures or claim production customer deployments.
- Default documentation is English; maintain README.zh-CN.md with reciprocal language links.
- Keep documents, databases, outputs and runtime state under DATA_ROOT/financial-report-rag, not Git. Small explicitly synthetic test fixtures may live in tests.
- Keep credentials outside Git and never log secrets. Do not publish a public remote without explicit visibility confirmation.
- Main stack: LlamaIndex retrieval, LangGraph explicit workflow, SQLite read-only financial queries, Decimal-based allowlisted calculations. RAGFlow is an optional future retrieval backend, not a mandatory dependency.
- Queries must not execute arbitrary generated SQL or code. Preserve fiscal period, currency, units, publication date and source identity. Refuse unsupported or inconsistent evidence.
- Validation: uv run pytest; uv run ruff check .; run documented offline demo. Real-model and real-report validation must be reported separately from synthetic/offline tests.
- Coordinate file ownership between agents; integrator owns Git operations. Do not commit or push from delegated implementation tasks.
