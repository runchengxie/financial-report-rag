# Independent human evaluation handoff

[中文](human-evaluation.zh-CN.md)

The assessment is at the handoff stage with 24 blank annotation slots. Independent people must author and review the questions before a scored run. The markers record custodian declarations. Identity and independence require separate verification.

An independent author should write 20 to 30 questions from source reports without consulting existing project labels, generated answers or model outputs. A different independent reviewer checks every question, expected action, value and citation against the reports. Author and reviewer metadata is limited to local participant identifiers. Both people must be independent of system development and must avoid consulting its outputs during labeling.

The default template contains 24 blank rows. Its suggested quota is four rows each for value, growth, period or currency or unit handling, publication cutoff, clarification and refusal. Categories are suggestions only. Independent people supply the financial questions and gold answers.

## Prepare and register

Use a new task directory beneath `DATA_ROOT/financial-report-rag`. All inputs, source reports and generated artifacts must remain outside Git repositories. Every output file and freeze directory requires a fresh destination, preserving existing records. Commands use the active project Python environment.

```bash
python -m financial_report_rag.human_evaluation prepare --count 24 --output "$DATA_ROOT/financial-report-rag/human-evaluation/template.json"
```

The custodian fills a separate copy named `completed.json`. Keep the template status `pending`. Fill `provenance.author` and `provenance.reviewer` with distinct identifiers and set `human_authored`, `human_review_confirmed` and `independent_of_system` to true only after the work actually occurs.

Each row needs a unique `id`, human-written `question`, ISO date `cutoff`, and `expected_action` from `answer`, `clarify` or `refuse`. Answer rows need a finite decimal string in `expected_value` and explicit `period`, `currency` and `unit`. Other rows leave the value blank. Optional per-row `absolute_tolerance` is a finite nonnegative decimal string and defaults to `0`. Humans must choose it before freezing, in the same units as the expected value. For percentage values use percentage points. Decimal inputs are bounded to 2048 characters, 1000 coefficient digits and an exponent magnitude of 1000. These limits apply to gold values, tolerances and submitted answers. Difference calculations use sufficient local precision to compare the bounded values exactly. Tolerance is supplied explicitly before freezing. The question export excludes this field. Every row needs at least one evidence citation with an absolute external `source_path`, SHA-256 of the entire report in `report_sha256`, a one-based PDF `page`, and ISO publication date `published`. Citation `role` defaults to `eligible`, which requires publication no later than the cutoff. Set `role` to `excluded` to record an unavailable report as refusal provenance. Excluded citations are allowed only when `expected_action` is `refuse`, including reports published after the cutoff. Numerical answers and clarification labels require eligible citations. Source hashes and pages are still validated for excluded reports. Preserve the actual report period, currency and scale. For clarification or refusal, document the relevant report context in the citations. A numeric answer requires supporting eligible evidence.

```bash
python -m financial_report_rag.human_evaluation freeze --labels "$DATA_ROOT/financial-report-rag/human-evaluation/completed.json" --directory "$DATA_ROOT/financial-report-rag/human-evaluation/frozen-v1"
python -m financial_report_rag.human_evaluation export --directory "$DATA_ROOT/financial-report-rag/human-evaluation/frozen-v1" --output "$DATA_ROOT/financial-report-rag/human-evaluation/input-v1.json"
```

Freeze validates declarations, unique IDs, finite values, dates, pages and report bytes before registering. It writes a registered label snapshot and a manifest containing hashes of the snapshot and submitted file. Files are created exclusively and made read-only. Export verifies the snapshot and source hashes again. Preserve the manifest digest from the exported plan before any run.

## Blind run and later scoring

Give the operator only `input-v1.json` and the retrieval corpus. The export allowlist contains only ID, question and cutoff per row, plus schema and freeze digest. It excludes provenance, label values, expected actions and label citations. The custodian must separately review question wording for accidental answer disclosure. Keep the completed pack and freeze directory inaccessible to the operator through separate account or directory permissions. The custodian configures access controls separately, and the operator runs the application as a distinct step.

The operator saves application answers separately using schema `human-evaluation-answers-v1`, the unchanged input `freeze_sha256` and an `answers` array. Each entry contains `id` and `action`. Answer entries also contain finite decimal string `value`, `period`, `currency`, `unit` and `citations` entries with `report_sha256` and positive integer `page`. Refusal and clarification submissions must omit `value`, `period`, `currency`, `unit` and `citations`, including blank values or empty arrays. Contradictory payloads stop scoring with a validation error. Record every question exactly once. Use a documented adapter for application outputs and preserve the original outputs for audit. Never consult gold to repair answers.

```bash
python -m financial_report_rag.human_evaluation score --directory "$DATA_ROOT/financial-report-rag/human-evaluation/frozen-v1" --answers "$DATA_ROOT/financial-report-rag/human-evaluation/answers-v1.json" --output "$DATA_ROOT/financial-report-rag/human-evaluation/score-v1.json"
```

The [offline A-share runner](human-run.md) executes the question export against an acquired corpus and writes scoring-compatible answers with raw run evidence. Other application paths require their own documented adapter.

The custodian scores only after outputs have been saved. The score binds answer bytes and the frozen manifest. Each file is read once so parsing and hashing use the same bytes even if the path is replaced during scoring. Exact action agreement is required. Numeric answers require an absolute Decimal difference no greater than the declared `absolute_tolerance`, with exact equality by default. Period, currency, unit and the full set of report hash and page pairs must still agree exactly. Only the tolerance declared before freezing is used. Prose quality requires separate review. Invalid or incomplete submissions stop scoring with a validation error.

## Limits

Freezing before evaluation supports temporal separation of labels and outputs. Registration records declared provenance and file integrity. Human identity, independence, freeze timing and statistical representativeness each require independent evidence. An owner with write access can replace files and recompute hashes. Preserve the exported digest through an independent trusted record to detect coordinated replacement. Read-only file modes and exclusive creation address accidental overwrites. Resistance to a malicious owner requires an independently controlled trust record. Source changes invalidate later export and scoring. Physical page correctness and publication dates still require human verification.

The small pack supports a scoped manual assessment. Interpretation begins with humans completing the pack and scoring saved real application outputs. Population-level accuracy requires a representative sampling design. Investment decisions and model quality require their own evidence. Synthetic regression tests exercise software behavior only. Keep existing scientific limitations attached to any published results.
