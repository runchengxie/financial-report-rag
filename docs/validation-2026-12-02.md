# Exploration validation 2026-12-02

[简体中文](validation-2026-12-02.zh-CN.md) · [Guide](guide.md)

This record covers application and test source revision `badde0e`. Later A-share model and vector results are recorded in the [extension validation](validation-a-share-2026-12-02.md). The local suite passed 179 tests. Ruff, the synthetic CLI demo and local documentation links passed. Independent code review found no critical/important issues.

## Separate evidence classes

- The intent evaluation matched expected statuses/slots for all 67 agent-authored provisional cases, with 36 development and 31 holdout cases. The cases were visible during development and lack independent financial verification.
- Offline Chromium smoke passed checks for default English, synthetic revenue/growth, stale-result clearing, missing-report refusal, missing-fiscal-year clarification and Chinese switching.
- Local real-PDF validation used the Apple FY2024 source with SHA256 `ec74758cd767465362c641cf2fd5d8fedd477aed2bf7f62117e67610435dcb88`, indexed as 246 nodes. Two curated amount retrieval checks and the publication-cutoff check passed. The acquisition and facts database were reused. Node IDs survived index reload.
- The real-PDF assistant answered the Chinese revenue question with `391035` USD million. FY2024 revenue YoY was approximately `2.021994%`. Pre-publication queries refused. Microsoft queries did not use the Apple corpus.
- The real-PDF browser displayed the Chinese revenue answer as `391,035.00 USD million`, growth `2.02%`. Changing submitted inputs cleared stale results, and a 2024-10-31 cutoff refused an answer.

One local observation measured 7.764 seconds for the first index load and 0.053 seconds for a warm load. The single-document sample cannot establish a latency distribution or performance guarantee.

Retained detailed results and screenshots belong under `DATA_ROOT/financial-report-rag/experiments/20261202-assistant/`. Raw reports and traces are not committed. The local Chromium smoke used an explicitly selected cached headless shell. CI installs the browser revision matched to the locked Playwright package.

## Not validated

Live SEC requests for Apple and Microsoft returned HTTP 403. XBRL parser and rank-fusion behavior were tested with synthetic inputs. No real multi-company import or embedding/model quality was established. There were no paid model calls, real RAGFlow calls, customer deployments or production configuration changes. At this revision, independent financial-answer gold, model selection and semantic-retrieval comparisons remained follow-up work. Runnable local-data entry points were supplied. The later A-share validation records actual model and vector runs with their sample limits. Human-reviewed financial gold remains unavailable.

The first CI browser run failed the default five-second first-heading assertion. HTTP health was available before Streamlit finished importing the application. The smoke now waits up to 30 seconds for the actual application heading. Subsequent checks keep their normal bounds.
