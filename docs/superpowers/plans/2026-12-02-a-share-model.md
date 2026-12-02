# A-share and real-model implementation plan

**Goal:** Extend the demo with verified Chinese reports and measurable optional local model/retrieval capabilities.

**Spec:** ../specs/2026-12-02-a-share-model-design.md

- [x] Acquire and pin a small CNINFO corpus; test metadata completeness, company/year/publication/revision filtering and safe immutable downloads.
- [x] Build fact-level CNY provenance and bounded A-share query execution; verify metrics against original pages and refuse ambiguity.
- [x] Add local-only structured model planning and CPU ONNX E5 embedding adapters with input/output/transport boundary tests.
- [x] Create source-grounded development/held-out financial labels independently of parser output; run numerical/refusal/retrieval metrics and record real model outcomes.
- [x] Integrate bilingual UI selection and reproducible experiment commands; retain offline-only CI and headless smoke.
- [ ] Run all checks, independent review, current-base PR CI and merge; verify main and clean only this task's branch/worktree.

## Review focus

Never equate announcement year with report year, quarterly cumulative with standalone-quarter values, net income with attributable profit, corpus recognition with loaded data, or source-grounded agent review with independent human gold. Model transport is loopback-only and no planner output can change the caller's cutoff or choose arbitrary code/SQL.

Review fixes: complete trailing clauses replace word-bag acceptance; local-model plans cannot revive rule-unsupported constraints. Both findings have observed failing regressions and passing fixes. Financial evaluation also rejects refusals that carry an answer payload.
