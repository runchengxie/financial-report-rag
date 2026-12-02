# A-share extension validation 2026-12-02

[简体中文](validation-a-share-2026-12-02.zh-CN.md) · [Scope and reproduction](a-share-models.md)

This record covers application and test source `405e0d4`. The default-dependency environment passed 306 pytest tests. Ruff, the synthetic demo, the original 67-case intent suite and the wheel build also passed. Offline Chromium and separate real-CNINFO browser smoke passed. Execution used local runtimes and validation environments in a single-user demonstration.

Live discovery resolved the CNINFO issuer identity and distinguished full/summary/English variants. A real adapter acquisition matched the pinned PDF checksum. Six source hashes were independently verified. One agent authored labels from source pages. Another visually reviewed all six rendered tables without reading parser outputs. Agents cross-reviewed these labels. Human labeling remains at the preparation stage, and the holdout was visible during development.

The final source-grounded rules evaluation matched 60/60 expected actions and passed 36/36 amounts/growth checks. Source-hash/page/cutoff citation metadata passed 36/36 checks. The rules matched 12/12 expected refusals and 12/12 expected clarifications. The labelled-slot engine separately passed 36 numeric and 6 cutoff cases. Repeated report/metric questions and narrow source profiles limit generalization claims.

The frozen Qwen2.5-0.5B local model matched 18/60 actions and returned 0/36 numeric answers on the original long questions. It requested clarification or refused those numerical questions. Twelve additional short questions received answers with rule-consistent slots and verified evidence. The prompt module had SHA256 `fe9ee8ec93b17fa7eace7291efef597027e7240d2310678cef961bda57434a09`. Rules remain default. Model execution requires a rule-supported intent and preserves rule rejection.

The quantized multilingual E5 comparison used 218 chunks from the first 20 pages of each PDF and 18 original value questions. BM25 recall@5/MRR was `1.000/0.907`, dense `0.611/0.226`, fusion `0.944/0.556`. Cold passage/query embedding was 47.734 seconds in this run. Timing describes this single run on the sampled pages. Latency distributions and full-document performance require separate measurements. BM25 remains default.

Independent code review found two important issues. Trailing clauses could lose their meaning, and model-ready plans could bypass rule-unsupported constraints. Five reproductions were observed failing, then passed after complete-clause validation and confirmation-only model execution. An additional evaluator regression marks a refusal carrying an answer as a failed refusal. The full suite passed after these fixes.

The dataset had SHA256 `258a3a64fd3188e651c0d73d47a113d9f23934dbbec80e6afd2811ce42f497f7`. Detailed receipts, label review, model/vector results and browser screenshots/traces live under `DATA_ROOT/financial-report-rag/experiments/20261202-a-share/`. They remain in external storage. Public redistribution requires source-specific permission review.
