# Repository maintenance review, 2026-12-02

[简体中文](maintenance-2026-12-02.zh-CN.md) · [Project overview](../README.md)

This historical review covers reader-facing copy, repository state and public contracts within this repository. The fixes address reproduced boundary failures. Existing experiments and fixtures were retained. Function-level auditing is a separate task.

## Ownership and delivery evidence

The primary checkout was clean on `main` at `f22d50a`. The task uses `docs/plain-language` in an isolated worktree. The tracked project is self-contained, with zero `.gitmodules` entries and zero gitlinks. Submodule operations are outside this task’s scope.

PRs [#4](https://github.com/runchengxie/financial-report-rag/pull/4), [#5](https://github.com/runchengxie/financial-report-rag/pull/5) and [#6](https://github.com/runchengxie/financial-report-rag/pull/6) were verified merged. Their task branches and worktrees had already been removed. The corresponding plan checklists now include completion records. Their design records remain in Git.

The initial Pages deployment consumed `f22d50a` in [run 46863011867](https://github.com/runchengxie/financial-report-rag/actions/runs/46863011867). New source commits require a successful manual Pages deployment before the website consumes them. Local test results below describe this maintenance change. The PR and deployment workflow identify its eventual integrated and published revisions.

## Changes and reproduced failures

| Area | Evidence and correction |
| --- | --- |
| Reader-facing copy | The home page, Streamlit catalogs and documentation now state supported behavior directly. English and Chinese retain the same financial values and limitations. Historical experiment results remain dated records. |
| Publication boundary | The validator accepted twelve substituted routes, an unknown log asset and another owner's home path. It now checks the exact route set, rejects symbolic links and unreviewed asset types, and detects generic personal paths. Broken local fragments also fail validation. Seven boundary tests cover these behaviors. |
| RAGFlow transport | A valid JSON body padded to 2,000,001 bytes passed the earlier parser. The adapter now rejects bodies above 2,000,000 bytes before parsing. Tests retain the accepted upper boundary. |
| Financial evaluation | Malformed executor payloads could stop the run. They now count as failed cases and allow later cases to run. CLI success requires a nonempty selection with correct actions and all applicable numeric and citation checks. Correct refusal-only selections can succeed. |
| Rules and CI | `AGENTS.md` distinguishes the Apple workflow from direct A-share execution and links the site checks. Workflow Actions now use verified Node 24 releases. Existing workflow permissions and manual publication triggers were preserved. |

Test updates follow the revised wording while retaining source, refusal and privacy checks. Locale keys, interpolation fields and structured financial results retain their existing contracts.

## Contracts and retained material

Python remains `>=3.12,<3.13`, package version `0.1.0`. The installed CLI provides `demo`, `revenue` and `growth`. Module commands retain their existing arguments. Derived indexes and financial receipts retain schema version `1`. Intent fixtures retain `intent-provisional-v1`.

The Astro site consumes four English/Chinese Markdown pairs through fixed document IDs. Build artifacts contain twelve routes and HTML, CSS, JavaScript and SVG files. The manual Pages workflow consumes that validated static output. The declared integration scope is this repository. External Python consumer adoption requires a separate check. Existing APIs and schemas were preserved.

Static and command references still use the optional RAGFlow adapter, the original Apple evaluator and the synthetic retriever. They remain in place. The tracked inventory contains source, documentation, configuration and synthetic test material. Ignore rules cover development environments and generated output. Ignore patterns and test scope retained their existing configuration.

Ruff uses its configured default rule set. Existing broad exception catches sanitize errors at UI or evaluation boundaries. At this review stage, pytest ran with zero explicit skips or expected failures. Coverage exclusions numbered zero, with coverage reported descriptively. Python typing was advisory. The later required gate is documented in [evaluation readiness](evaluation-readiness.md). The site uses Astro's strict TypeScript configuration and excludes installed dependencies.

## Local validation

| Command or check | Observed result |
| --- | --- |
| `pytest -q --tb=short` with the configured Python 3.12 dependencies | 332 passed, including localhost transport fixtures |
| `ruff check .` | Passed |
| Synthetic `financial-report-rag demo` with isolated temporary data | Fictional revenue growth of 25.00% |
| `python -m financial_report_rag.query_evaluate --partition all` | All 67 provisional intent cases matched expected status and fields |
| `npm run check --prefix site` | Zero errors, warnings and hints |
| `npm test --prefix site` | 17 tests passed |
| External static build and `npm run validate --prefix site` | Twelve routes passed path, asset and publication checks |
| Chromium Playwright site tests | Four tests passed on desktop/mobile replay, locale switches and document navigation |
| Coverage.py over the Python suite | 1,601 of 1,841 statements covered, 86.96%, zero excluded statements. The measured scope is statement coverage. |
| `npm audit` | Zero known advisories reported on the audit date |
| `pip-audit` over 107 pinned installed distributions | Zero known advisories reported in the base-dependency environment. |
| Advisory `ty check --python <environment> financial_report_rag` | 18 diagnostics before and after the changes, with unchanged diagnostic categories. This check was advisory at the recorded revision. |

Temporary tool environments and retained results live outside Git. Actual remote CI and deployed-page checks are recorded separately during integration. External reference URLs were preserved. External URL availability requires a separate full network check.

## Remaining work

The advisory type diagnostics include inferred mixed dictionaries, optional retrieval scores, third-party graph typing and missing optional model imports. A dedicated typing change can address them with compatible annotations. This review preserved the existing diagnostic reporting.

At this historical review stage, the E5 cache identity covered model hashes, labels and sampling. Adapter/runtime identity versioning was a follow-up item. Adapter changes may need cache invalidation. A future change can version that identity with a migration plan. Existing cache files were left untouched.

Real RAGFlow service validation and SEC live import remain outstanding. This maintenance task reused the prior report-dependent A-share and model experiment records. Their prior sample results and limitations remain in the validation documents. Independent human labeling and production customer validation require separate work. Licensing awaits the owner’s decision.
