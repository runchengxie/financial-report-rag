# A-share extension validation — 2026-12-02

[简体中文](validation-a-share-2026-12-02.zh-CN.md) · [Scope and reproduction](a-share-models.md)

Application/test source: `405e0d4`. Local default-dependency validation: **306 pytest tests passed**, Ruff passed, synthetic demo passed, original 67-case intent suite passed, wheel build passed. Offline Chromium and separate real-CNINFO browser smoke passed. No production deployment or paid model API was used.

Live discovery resolved the CNINFO issuer identity and distinguished full/summary/English variants. A real adapter acquisition matched the pinned PDF checksum. Six source hashes were independently verified. One agent authored labels from source pages; another visually reviewed all six rendered tables without reading parser outputs. This is agent cross-review, not human gold or a blind holdout.

Final source-grounded rules evaluation: 60/60 expected actions, 36/36 amounts/growth, 36/36 source-hash/page/cutoff citation metadata checks; 12/12 expected refusals and 12/12 expected clarifications. The labelled-slot engine separately passed 36 numeric and 6 cutoff cases. Repeated report/metric questions and narrow source profiles limit generalization claims.

Frozen Qwen2.5-0.5B local model: 18/60 action matches, 0/36 numeric answers on original long questions (clarification/refusal rather than incorrect financial numbers); 12 additional short questions answered with rule-consistent slots and verified evidence. Prompt module SHA256: `fe9ee8ec93b17fa7eace7291efef597027e7240d2310678cef961bda57434a09`. Rules remain default, and model confirmation cannot revive rule-unsupported constraints.

Actual quantized multilingual E5 comparison over 218 chunks from the first 20 pages of each PDF and 18 original value questions: BM25 recall@5/MRR `1.000/0.907`, dense `0.611/0.226`, fusion `0.944/0.556`. Cold passage/query embedding was 47.734 seconds in this run; this is not a latency distribution or full-document benchmark. BM25 remains default.

Independent code review found two important issues: trailing clauses could lose their meaning, and model-ready plans could bypass rule-unsupported constraints. Five reproductions were observed failing, then passed after complete-clause validation and confirmation-only model execution. An additional evaluator regression ensures a refusal carrying an answer is not scored as correct. The full suite passed after these fixes.

Dataset SHA256: `258a3a64fd3188e651c0d73d47a113d9f23934dbbec80e6afd2811ce42f497f7`. Detailed receipts, label review, model/vector results and browser screenshots/traces live under `DATA_ROOT/financial-report-rag/experiments/20261202-a-share/`; they are not committed or declared publicly redistributable.
