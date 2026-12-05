# Run blinded questions offline

[中文](human-run.zh-CN.md) · [Project](../README.md)

This adapter runs a blind question export through the local A-share rules application. It produces answers for a separate custodian to score. Independent people supply the questions and reviewed labels in a later assessment. Development smoke runs verify the adapter and keep their developer-authored provenance.

## Prepare and run

The custodian registers independently authored labels and exports only the questions using the [human evaluation handoff](https://github.com/runchengxie/financial-report-rag/blob/main/docs/human-evaluation.md). Give the runner the blind export and an already acquired, pinned CNINFO corpus. Keep labels and the registration directory outside the runner's accessible inputs.

```bash
uv run --locked python -m financial_report_rag.human_run \
  --input /absolute/path/blind-input.json \
  --output-dir /absolute/path/task-run \
  --corpus-root /absolute/path/acquired-cninfo
```

All three paths must be outside Git repositories. The output directory must be new and separate from the corpus tree. The original corpus is read; verified PDFs and exact acquisition manifest bytes are copied into the task directory. Retrieval caches are created beside those copies. The runner uses `load_report(..., acquire=False)` throughout execution. It loads no model weights, downloads no reports, and leaves process environment variables unchanged. The programmatic API is `run(input_path, output_dir, corpus_root)` in `financial_report_rag.human_run`.

The CLI prints a completion message or a generic failure type, without question text or source/input paths. Local artifacts contain questions and provenance paths. Keep the task directory private and share only the intended handoff artifact.

## Input boundary

Accepted top-level fields are exactly `schema`, `freeze_sha256`, and `questions`. The schema is `human-evaluation-input-v1`. Each question contains exactly `id`, `question`, and `cutoff`; strings must be nonempty, IDs unique, and cutoff dates valid `YYYY-MM-DD` dates. Duplicate JSON keys, additional fields (including gold fields), and malformed hashes are rejected before planning begins.

`freeze_sha256` must be 64 lowercase hexadecimal characters. The runner checks this format. The custodian verifies the digest against the trusted registered manifest while holding the frozen labels separately. Developer-authored smoke inputs may use an explicitly synthetic binding token; those runs demonstrate execution only and must not be presented as registered human evaluation.

## Outputs and mapping

- `input.json` stores exact original input bytes, bound by `input_sha256`.
- `raw/000001.json`, etc. store one write-once application result per completed question, with its ID, parsed plan, and complete output. Earlier records survive a later failure.
- `raw.json` stores combined results after all questions complete.
- `answers.json` stores `human-evaluation-answers-v1`, with the same freeze binding and question IDs, directly consumable by the separate scoring command.
- `run.json` stores completion/failure status, planner, input/output hashes, Python module content revision and per-module hashes, available `pyproject.toml`/`uv.lock` hashes, Python and installed dependency versions, selected pinned profiles, and verified source/manifest hashes. The module content revision identifies the exact source bytes, including local edits. Record the corresponding Git commit separately.
- `corpus/` stores verified task-local report copies and derived retrieval caches.

`answered` maps to `answer`. The adapter retains the application's exact Decimal string, `FY` period, source currency, output unit (`CNY` or `percent`), and every citation's report SHA-256/page. Comparative growth retains both citations, including duplicate report/page pairs. Raw results retain quotes, source units, comparative periods, publication dates, and source identities.

`clarify` maps to `clarify`. Application `unsupported` and `refused` map to `refuse`; raw status/code distinguish the reasons. Non-answer rows omit value, period, currency, unit, and citations as required by the scoring contract. A cutoff before publication yields `evidence_unavailable`, with the excluded pinned profile recorded even though no numerical evidence is loaded.

Missing/corrupt eligible corpus, manifest changes, extraction/retrieval failures, missing dependencies, and unexpected backend errors abort execution. These failures retain their infrastructure or execution classification. Preflight failures create no run directory; failures after reservation retain partial artifacts and a failed manifest without publishing a completed answers submission. Use a run for scoring only when its manifest is `complete` and its artifact hashes match. Caught failures remove the generated answers file; a process crash can still leave partial artifacts. Failed or incomplete directories must never be scored. A directory is never reused or rewritten; retry with a new task directory.

The custodian scores `answers.json` separately against the registered labels. The runner supplies no labels or human identity verification. See [evaluation readiness](https://github.com/runchengxie/financial-report-rag/blob/main/docs/evaluation-readiness.md), [A-share scope](a-share-models.md), and the [PoC handoff](poc.md).
