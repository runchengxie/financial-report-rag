# Evidence Assistant Implementation Plan

**Goal:** Deliver reviewable offline improvements plus executable experimental interfaces for financial-report question answering.

**Architecture:** Bounded query plans feed existing verified financial workflow. Acquisition/index reuse is separate from session state. Experimental XBRL and external-vector retrieval remain separate from proven Apple PDF answers.

**Tech Stack:** Python 3.12, LlamaIndex, LangGraph, SQLite, Streamlit, pytest, Playwright.

**Spec:** ../specs/2026-12-02-evidence-assistant-design.md

## Tasks

- [x] Query planner: test ambiguous/company/year/unsupported inputs; implement deterministic bilingual plans and strict model-output boundary; run grouped intent evaluation.
- [x] Library: test reuse, checksum/provenance corruption and cache invalidation; implement safe persistent derived indexes without source replacement.
- [x] Experiments: test period/cutoff/accession/tag conflicts; implement scoped XBRL parsing and filtered rank fusion with explicit external-vector provenance.
- [x] Integration: add bilingual locale catalogs and natural-language workflow; keep unsupported corpus separate from successful plan parsing; test result invalidation and hidden errors.
- [x] Browser: add optional Python Playwright smoke script and documented CI installation; run real Chromium headless assertions.
- [x] Documentation: align English/Chinese scope, reproduction commands, experiment boundaries, deployment/cost measurement and five-minute demo.
- [x] Verification/review: full tests, lint, synthetic demo, intent evaluation, local real-PDF smoke and browser smoke; inspect complete diff; open and merge private-repository PR after current combined checks pass; verify main and clean only task artifacts.

## Review focus

Ambiguous dates/metrics must not silently default. Report cache cannot override source identity. Multi-company support in an importer must not be presented as UI corpus support. Model output cannot select arbitrary SQL/code. Browser assertions must wait for completed reruns and must not use a production database.

## Completion record

[PR #4](https://github.com/runchengxie/financial-report-rag/pull/4) merged at `367be4f4a0bbda4818c22bf668128ce7a67ee126`. The task branch and worktree were removed after integration. This record updates the checklist while retaining the original plan.
