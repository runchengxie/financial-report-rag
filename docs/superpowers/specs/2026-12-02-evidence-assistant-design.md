# Evidence assistant exploration design

This user-authorized increment advances the bounded financial-report demo toward a demonstrable solution. It preserves deterministic calculations, read-only parameterized queries, source identity and publication cutoffs. It is not a customer deployment or investment-advice product.

## Approach

Retain LlamaIndex, LangGraph and SQLite. Add an offline bilingual query planner with explicit clarification/refusal, a validated model-planner boundary, immutable report/index reuse, intent evaluation, exact-period SEC XBRL parsing and optional external-vector retrieval experiments. Compared with replacing the stack with RAGFlow, this preserves existing provenance checks and permits controlled comparisons. An unrestricted agent with generated SQL would weaken the existing boundary and is excluded.

## Deliverables and limits

- Natural-language numerical execution is restricted to the already supported Apple FY2024 statement; recognizing another company is not evidence that its data is loaded.
- English is the default UI, with a persistent in-session Chinese switch and locale catalogs. Machine identifiers remain stable.
- Developer-authored intent fixtures (not independently reviewed gold), synthetic tests, real-report smoke checks and real-model quality results are separate evidence classes.
- Report reuse verifies provenance and document hashes; derived indexes have explicit versions and safe JSON serialization. No source deletion or shared latest pointer updates.
- SEC import accepts explicit periods, filing cutoff and units, preserving accession and taxonomy identity. It is an experimental alternative source, not PDF validation.
- Retrieval experiments accept optional external vectors; no fabricated embeddings or unmeasured quality claims. Real-model downloads/calls are not necessary for offline operation.
- Playwright runs offline local UI smoke checks with isolated test data and ports; normal tests retain Streamlit AppTest coverage.
- Data, manifests, indexes and experiment outputs live outside Git. No credential changes or production changes.

## Validation

Run the complete pytest suite, ruff, offline CLI demo, versioned intent evaluation and headless browser smoke. Re-run real-report checks against an existing verified local acquisition separately. Review the combined branch against current remote main before integration. Report unexecuted real-model comparisons honestly.
