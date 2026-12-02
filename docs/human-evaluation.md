# Independent human evaluation handoff

[中文](human-evaluation.zh-CN.md)

Human authorship and review are still required. Preparing a template produces no evaluation results. Software cannot verify human identity or independence. The markers record declarations by the label custodian.

An independent author should write 20 to 30 questions from source reports without consulting existing project labels, generated answers or model outputs. A different independent reviewer checks every question, expected action, value and citation against the reports. Use local participant identifiers for author and reviewer. No contact details are needed. Both people must be independent of system development and must avoid consulting its outputs during labeling.

The default template contains 24 blank rows. Its suggested quota is four rows each for value, growth, period or currency or unit handling, publication cutoff, clarification and refusal. Categories are suggestions only. No financial questions or gold answers are supplied.

## Prepare and register

Use a new task directory beneath `DATA_ROOT/financial-report-rag`. All inputs, source reports and generated artifacts must remain outside Git repositories. Existing output files and freeze directories are never overwritten. Commands use the active project Python environment.

```bash
python -m financial_report_rag.human_evaluation prepare --count 24 --output "$DATA_ROOT/financial-report-rag/human-evaluation/template.json"
```

The custodian fills a separate copy named `completed.json`. Keep the template status `pending`. Fill `provenance.author` and `provenance.reviewer` with distinct identifiers and set `human_authored`, `human_review_confirmed` and `independent_of_system` to true only after the work actually occurs.

Each row needs a unique `id`, human-written `question`, ISO date `cutoff`, and `expected_action` from `answer`, `clarify` or `refuse`. Answer rows need a finite decimal string in `expected_value` and explicit `period`, `currency` and `unit`. Other rows leave the value blank. Optional per-row `absolute_tolerance` is a finite nonnegative decimal string and defaults to `0`. Humans must choose it before freezing, in the same units as the expected value. For percentage values use percentage points. Decimal inputs are bounded to 2048 characters, 1000 coefficient digits and an exponent magnitude of 1000. These limits apply to gold values, tolerances and submitted answers. Difference calculations use sufficient local precision to compare the bounded values exactly. No tolerance is inferred automatically. The question export excludes this field. Every row needs at least one evidence citation with an absolute external `source_path`, SHA-256 of the entire report in `report_sha256`, a one-based PDF `page`, and ISO publication date `published`. Citation `role` defaults to `eligible`, which requires publication no later than the cutoff. Set `role` to `excluded` to record an unavailable report as refusal provenance. Excluded citations are allowed only when `expected_action` is `refuse`, including reports published after the cutoff. They cannot support numerical answers or clarification labels. Source hashes and pages are still validated for excluded reports. Preserve the actual report period, currency and scale. For clarification or refusal, document the relevant report context in the citations. Do not invent a numeric answer for unavailable evidence.

```bash
python -m financial_report_rag.human_evaluation freeze --labels "$DATA_ROOT/financial-report-rag/human-evaluation/completed.json" --directory "$DATA_ROOT/financial-report-rag/human-evaluation/frozen-v1"
python -m financial_report_rag.human_evaluation export --directory "$DATA_ROOT/financial-report-rag/human-evaluation/frozen-v1" --output "$DATA_ROOT/financial-report-rag/human-evaluation/input-v1.json"
```

Freeze validates declarations, unique IDs, finite values, dates, pages and report bytes before registering. It writes a registered label snapshot and a manifest containing hashes of the snapshot and submitted file. Files are created exclusively and made read-only. Export verifies the snapshot and source hashes again. Preserve the manifest digest from the exported plan before any run.

## Blind run and later scoring

Give the operator only `input-v1.json` and the retrieval corpus. The export allowlist contains only ID, question and cutoff per row, plus schema and freeze digest. It excludes provenance, label values, expected actions and label citations. The custodian must separately review question wording for accidental answer disclosure. Keep the completed pack and freeze directory inaccessible to the operator through separate account or directory permissions. This CLI does not provision access controls or run the application.

The operator saves application answers separately using schema `human-evaluation-answers-v1`, the unchanged input `freeze_sha256` and an `answers` array. Each entry contains `id` and `action`. Answer entries also contain finite decimal string `value`, `period`, `currency`, `unit` and `citations` entries with `report_sha256` and positive integer `page`. Refusal and clarification submissions must omit `value`, `period`, `currency`, `unit` and `citations`, including blank values or empty arrays. Contradictory payloads are rejected without a score artifact. Record every question exactly once. Use a documented adapter for application outputs and preserve the original outputs for audit. Never consult gold to repair answers.

```bash
python -m financial_report_rag.human_evaluation score --directory "$DATA_ROOT/financial-report-rag/human-evaluation/frozen-v1" --answers "$DATA_ROOT/financial-report-rag/human-evaluation/answers-v1.json" --output "$DATA_ROOT/financial-report-rag/human-evaluation/score-v1.json"
```

The custodian scores only after outputs have been saved. The score binds answer bytes and the frozen manifest. Each file is read once so parsing and hashing use the same bytes even if the path is replaced during scoring. Exact action agreement is required. Numeric answers require an absolute Decimal difference no greater than the declared `absolute_tolerance`, with exact equality by default. Period, currency, unit and the full set of report hash and page pairs must still agree exactly. Only the tolerance declared before freezing is used. No prose-quality judgment is inferred. Invalid or incomplete submissions fail without a score artifact.

## Limits

Freezing before evaluation supports temporal blinding but cannot guarantee human identity or independence. Registration records declared provenance and integrity checks. It does not establish verified human identity, genuine independence, temporal proof or statistical representativeness. An owner with write access can replace files and recompute hashes. Preserve the exported digest through an independent trusted record to detect coordinated replacement. Read-only file modes and exclusive creation protect against accidental overwrites, not a malicious owner. Source changes invalidate later export and scoring. Physical page correctness and publication dates still require human verification.

The small pack supports a scoped manual assessment. It provides no population-level accuracy estimate, investment assurance or evidence of real-model quality until humans complete it and saved real application outputs are scored. Synthetic regression tests exercise software behavior only. Keep existing scientific limitations attached to any published results.
