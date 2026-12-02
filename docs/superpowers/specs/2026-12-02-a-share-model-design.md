# A-share and real-model extension

Continue the previously authorized financial-evidence roadmap with real A-share source acquisition, source-grounded evaluation and measured local-model experiments. Retain the Apple workflow as a regression baseline.

## Architecture and boundaries

- CNINFO discovery resolves securities from the published directory, requests annual-report metadata with bounded pagination, and preserves publication/revision identity. Only fixed CNINFO HTTPS hosts are fetched. No credential or anti-bot bypass.
- A small, explicit annual-report corpus supplies CNY financial facts and page citations. Revenue, net income, profit attributable to shareholders and adjusted attributable profit are different metrics. Financial units belong to each fact, not an entire mixed-unit PDF. Unsupported companies, versions, metrics, quarter-to-date periods and incomplete sources fail closed.
- Questions may use deterministic parsing or an explicitly selected local-model planner. The model outputs constrained intent, never SQL/code or calculated financial numbers; caller cutoff and verified corpus scope remain authoritative. Model failures do not silently become successful rule results. After review, model execution is confirmation-only for rule-supported intents; explicit unsupported clauses cannot be re-approved by a model.
- Optional local ONNX E5 embeddings provide actual dense-versus-BM25/fusion measurement. Pin model revisions and file hashes and record hardware, parameters, labels and latency. Downloaded models/runtime assets stay outside Git.
- Financial evaluation labels must be derived from original pages separately from implementation outputs and independently cross-reviewed. Distinguish agent review from human-reviewed gold. Keep development/held-out reports separate and publish denominators and limitations.
- English/Chinese catalogs, evidence presentation, offline tests, real-report checks and headless browser verification remain aligned. No paid APIs, global MCP configuration changes or production service changes are needed.

## Validation

Run full offline tests, lint, synthetic demo and existing intent evaluation; additionally run live source acquisition, deterministic A-share answers, local-model schema/planning examples, real embedding retrieval comparisons and browser flows. Record failed external access and unsuccessful model results instead of claiming coverage. Review and integrate through the owner's private-repository PR workflow after final combined checks.
