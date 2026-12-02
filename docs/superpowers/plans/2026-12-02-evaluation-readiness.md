# Evaluation readiness implementation plan

Goal is to make the next validation step reproducible and record the application actually running.

Spec is [the evaluation readiness design](../specs/2026-12-02-evaluation-readiness-design.md).

- [x] Resolve the existing typing diagnostics with compatible types and add a locked full-dependency CI check. Verify base imports without model libraries.
- [x] Version embedding cache identity and validate stored vector payloads. Preserve older cache files and test invalidation.
- [x] Add an offline human evaluation handoff with template, source provenance, immutable freeze and question-only export. Prepare 24 blank slots, without claiming human completion.
- [ ] Record a real local app sequence and provide bilingual reproduction/transcript material with generated artifacts outside Git.
- [ ] Run affected and full checks, independently review, integrate the current-base PR and verify Pages/release artifacts. Clean only this task after confirmed merge.
