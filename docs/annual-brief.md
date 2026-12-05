# Annual report comparison brief

[简体中文](annual-brief.zh-CN.md) · [Project overview](../README.md)

Generate a source-backed comparison of FY2024 with FY2023 for one of the three pinned A-share issuers. The brief separates disclosed amounts, deterministic calculations, checks, missing evidence and next research questions. Business causes, consensus comparisons, stock valuation and portfolio recommendations require separate research.

## Use the local application

Open Streamlit and choose Annual comparison brief. Select the issuer and evidence cutoff. Choose Load the two annual reports to acquire or verify FY2024 and FY2023. Choose Generate comparison brief to read existing verified reports from the cache. Changing issuer, cutoff or language clears the old result. Download the localized standalone HTML and the supporting JSON from the same result.

The default language is English, with an explicit Chinese switch. The public site's `#annual-brief` section replays recorded Maotai results, an early-cutoff refusal, and a CATL comparison failure. Report queries and model calls execute in the local application.

```bash
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/development"
uv sync --locked
uv run streamlit run src/financial_report_rag/ui.py
```

For an already acquired corpus, set `CNINFO_CORPUS_ROOT` in the server environment. Keep raw reports and exports outside Git. CLI generation takes an explicit output path.

```bash
uv run python -m financial_report_rag.annual_brief \
  --stock-code 600519 --year 2024 --as-of 2025-06-01 \
  --corpus-root "$CNINFO_CORPUS_ROOT" \
  --output-dir "$DATA_ROOT/financial-report-rag/experiments/<run-id>/maotai" \
  --locale en
```

This creates `annual-brief.json` and `annual-brief.html`. Exit status 0 means a bounded comparison is available, possibly with caveats. Exit status 2 means blocked, or a CLI input error. A blocked evidence result still produces an explicit report with missing values and reasons. The CLI rejects output under its source checkout. A new output directory per run avoids overwriting an earlier record.

## How the comparison is checked

Supported metrics are revenue, attributable net income and adjusted attributable net income. Values are retained in original source units and normalized to CNY with Decimal. Deterministic Decimal parsing and calculations handle this path.

Growth uses the current and comparative-year values in the same latest annual report. The original prior-year annual report provides a separate tie-out. Its current-year amount must exactly match the later comparative amount after scale normalization. The growth denominator remains the comparative-year value from the latest report. Every fact retains its source identity, page, period, metric definition, currency, scale and basis. Source records retain PDF SHA-256, publication date and retrieval time.

The service checks source integrity, issuer/year identity, cutoff, annual periods, definitions, currency, scale conversion, uniqueness and the prior-value tie-out. Unrelated valid rows are retained when a metric is missing or duplicated. Existing question answering still requires its original complete table by default. A missing original report leaves comparison readiness unresolved. A changed prior amount blocks the affected comparison. Restatement, rounding and accounting-error explanations require further disclosure review. A restatement bridge remains future work. An exact amount match verifies one control. A complete accounting-policy and comparability audit requires separate review.

Nonpositive prior values retain the disclosed amounts and a supported absolute change, but suppress percentage growth. Missing values remain null. Per-row evidence codes and the overall status determine whether calculations may be displayed. Blocked and stale results cannot be presented as valid comparisons.

`ready` means all three bounded numerical comparisons passed. `ready_with_caveats` means some comparisons are usable or percentage growth has a limitation. `blocked` means none is ready or the source bundle/cutoff failed. These states describe numerical comparison readiness. Investment decisions require dedicated research. The output lists management commentary, consensus and causal interpretation as missing sources and questions.

## Recorded real-report checks

Six previously acquired, hash-pinned CNINFO PDFs were checked with a `2025-06-01` evidence cutoff.

| Issuer | Three metric comparisons | Result |
| --- | --- | --- |
| Maotai | All three prior-value tie-outs match | Bounded comparison ready |
| Midea | All three prior-value tie-outs match after unit normalization | Bounded comparison ready |
| CATL | All three original and comparative amounts differ | Disclosed facts retained. All comparisons blocked |

For CATL, the FY2024 report presents FY2023 revenue as CNY 400,917,045,000. The FY2023 report's original amount normalizes to CNY 400,917,044,900. The original source table uses ten-thousand CNY and the later table thousand CNY. The brief retains these facts and lists the cause as an unresolved research question. Attribution and adjusted-attribution profit lines likewise fail exact tie-out. Reconciling the issuer's detailed schedules and disclosures is the next useful step.

The Maotai early-cutoff record uses `2024-06-01`, before the FY2024 report publication, and returns no unavailable financial rows. Current records are agent-reviewed source checks. Independent human accuracy evaluation remains pending. Developer-authored synthetic tests exercise failures separately. Independent financial evaluation remains outstanding.

## Design reference

This feature adapts the evidence labels, source normalization, comparability and readiness concepts in OpenAI's [Public Equity Investing plugin](https://github.com/openai/plugins/tree/main/plugins/public-equity-investing), particularly [financials-normalizer](https://github.com/openai/plugins/blob/main/plugins/public-equity-investing/skills/financials-normalizer/SKILL.md), its [normalization schema](https://github.com/openai/plugins/blob/main/plugins/public-equity-investing/skills/financials-normalizer/references/normalization-schema.md), and [model-audit-tieout](https://github.com/openai/plugins/blob/main/plugins/public-equity-investing/skills/model-audit-tieout/SKILL.md). The code implements the bounded demo workflow independently, adapting only the design concepts above. Plugin runtime, provider access, numerical parser and investment-recommendation capabilities remain outside its integration scope.

Run the repository's full validation gates from `AGENTS.md`. Focused tests are `tests/test_annual_brief.py`, `tests/test_brief_presentation.py` and `tests/test_brief_ui.py`. Site validation retains the existing 24-route publication boundary.

## Validation record

The final implementation passed 573 Python tests with the optional model and AutoGen groups installed, Ruff and the full-package type gate. The offline demo ran, and all 67 provisional intent cases retained their expected outcomes. The site passed Astro checks, 40 Node tests, the 24-route artifact validator and 16 desktop/mobile browser tests. Both localized exported HTML reports were inspected on desktop/320px layouts. The checks table scrolls within its container instead of squeezing Chinese into single-character columns. The installed wheel was also exercised outside the checkout. Fresh code review findings on stale calculations and per-metric failure isolation were fixed and re-reviewed.

These checks establish implementation behavior for the stated scope. Independent financial accuracy, general PDF extraction coverage, customer acceptance and investment results each require dedicated validation. Authoritative reports, generated briefs and review artifacts remain under the project data root. The website includes only the explicitly reviewed public replay records.
