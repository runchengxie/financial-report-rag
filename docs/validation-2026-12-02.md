# Exploration validation — 2026-12-02

[简体中文](validation-2026-12-02.zh-CN.md) · [Guide](guide.md)

Application and test source revision: `badde0e` (documentation may receive a follow-up revision). The local suite passed 179 tests; Ruff, the synthetic CLI demo and local documentation links passed. Independent code review found no critical/important issues.

## Separate evidence classes

- Intent evaluation: 67 agent-authored provisional cases, 36 development and 31 holdout; all expected statuses/slots matched. This is not blind evaluation or an independently verified financial benchmark.
- Offline Chromium smoke: default English, synthetic revenue/growth, stale-result clearing, missing-report refusal, missing-fiscal-year clarification and Chinese switch passed.
- Local real-PDF validation: Apple FY2024 source SHA256 `ec74758cd767465362c641cf2fd5d8fedd477aed2bf7f62117e67610435dcb88`; 246 nodes. Two curated amount retrieval checks and the publication-cutoff check passed. The acquisition and facts database were reused; node IDs survived index reload.
- Real-PDF assistant: Chinese revenue returned `391035` USD million; FY2024 revenue YoY was approximately `2.021994%`. Pre-publication queries refused; Microsoft queries did not use the Apple corpus.
- Real-PDF browser: Chinese revenue displayed `391,035.00 USD million`, growth `2.02%`; changing submitted inputs cleared stale results, and a 2024-10-31 cutoff refused an answer.

One local timing observation: first index load 7.764 seconds, warm load 0.053 seconds. This is a single sample on one document, not a latency distribution or performance guarantee.

Retained detailed results and screenshots belong under `DATA_ROOT/financial-report-rag/experiments/20261202-assistant/`; raw reports and traces are not committed. The local Chromium smoke used an explicitly selected cached headless shell; CI installs the browser revision matched to the locked Playwright package.

## Not validated

Live SEC requests for Apple and Microsoft returned HTTP 403. XBRL parser and rank-fusion behavior were tested with synthetic inputs; no real multi-company import or embedding/model quality was established. There were no paid model calls, real RAGFlow calls, customer deployments or production configuration changes. Independent financial-answer gold, model selection and semantic-retrieval comparisons remain follow-up work, with runnable local-data entry points supplied.

The first CI browser run exposed cold-start readiness: HTTP health was available before Streamlit finished importing the application, exceeding the default five-second first-heading assertion. The smoke now waits up to 30 seconds for the actual application heading; subsequent checks keep their normal bounds.
