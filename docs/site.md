# Static showcase setup and publication

[简体中文](site.zh-CN.md) · [Project overview](../README.md)

The Astro site in `site/` presents recorded evidence and imports the existing documentation. The [English site](https://runchengxie.github.io/financial-report-rag/) and [Chinese site](https://runchengxie.github.io/financial-report-rag/zh-CN/) were first published at `f22d50a` after PR #6 merged. Check [Actions](https://github.com/runchengxie/financial-report-rag/actions) for current deployment status. The source repository is public. Pages updates follow a separately authorized manual publication workflow. Use the manual workflow below to publish a reviewed update.

## Install and validate

Use Node.js 24 and npm. From the repository root, set an absolute external `DATA_ROOT`, then keep the following environment variables in the same shell for build, validation and preview.

```bash
export DATA_ROOT=/absolute/path/to/data
export SITE_BASE_PATH=/financial-report-rag
export SITE_OUTPUT_DIR="/tmp/financial-report-rag-site-review/dist"
export SITE_CACHE_DIR="/tmp/financial-report-rag-site-review/cache"
export SITE_TEST_ARTIFACTS="/tmp/financial-report-rag-site-review/browser"
export npm_config_cache="$DATA_ROOT/financial-report-rag/site/tool-cache/npm"
export PLAYWRIGHT_BROWSERS_PATH="$DATA_ROOT/financial-report-rag/site/tool-cache/playwright"
mkdir -p "$SITE_OUTPUT_DIR" "$SITE_CACHE_DIR" "$SITE_TEST_ARTIFACTS"
cd site
npm ci
npm run check
npm test
npm run build
npm run validate
npx playwright install --with-deps --only-shell chromium
npm run test:browser
```

Choose a distinct `/tmp/financial-report-rag-site-review` directory for each concurrent task. Keep these paths stable between commands. The default `SITE_OUTPUT_DIR` is the stable `/tmp/financial-report-rag-site/dist`, so build followed by preview works without an override. Explicit per-task paths are still recommended to avoid concurrent tasks overwriting the same output. Output, Astro cache, browser artifacts and tool caches stay outside the repository. npm installs dependencies into the ignored `site/node_modules/` directory. Browser installation downloads Chromium and may need permission to install operating-system dependencies.

Astro 7 stages prerendered files under `site/.astro` and renames them into the output directory. Keep build output on the same filesystem as the source. Renaming across filesystems or sandbox mount boundaries can fail with `EXDEV`. The earlier local build encountered a sandbox mount boundary and succeeded outside that sandbox. Verify filesystem placement and tool permissions before using the `/tmp` example paths. After a successful build, optionally copy the completed output to an external retention directory, keeping `SITE_OUTPUT_DIR` unchanged for preview and validation.

```bash
mkdir -p "$DATA_ROOT/financial-report-rag/site/retained-review"
cp -R "$SITE_OUTPUT_DIR" "$DATA_ROOT/financial-report-rag/site/retained-review/"
```

Use a new retention directory for each review to avoid combining artifacts.

`check` checks Astro/TypeScript. `test` runs the Node unit tests. `validate` requires the exact 24-route allowlist and checks project-base links. It rejects symlinks and unknown asset extensions, allowing HTML, CSS, JS and SVG files only. It also checks for selected private paths and unpublished content. Playwright starts its own preview on port 18748 and tests desktop/mobile behavior. Keep that port free. Stop a separately running preview before running browser tests. These checks cover selected publication boundaries. A comprehensive security or licensing audit remains outside their scope.

## Preview the built artifact

Run the preview from `site/` in the same shell.

```bash
npm run preview -- --host 127.0.0.1 --port 18748
```

Open <http://127.0.0.1:18748/financial-report-rag/> for local preview. The published URLs are linked above. Use the same base and output settings used for the build. For source development, `npm run dev -- --host 127.0.0.1 --port 18749` uses a separate port. Validate the built artifact separately before publication.

## Published content boundary

The site publishes exactly 24 allowlisted routes under `/financial-report-rag/`. Each language has a home page, a docs index and ten document pages. Chinese routes use `zh-CN/`. The document IDs are `guide`, `poc`, `human-run`, `a-share-models`, `validation-2026-12-02`, `validation-a-share-2026-12-02`, `memory`, `agent-collaboration`, `autogen` and `agent-experiments-2026-12-03`. Their source files are the corresponding `docs/<id>.md` and `docs/<id>.zh-CN.md`. Long evidence prose is imported from those originals. This setup guide is available as repository documentation. The site routes follow the fixed allowlist above.

The replay selects curated recorded outcomes entirely in the browser, including evidence answers and refusals, two-turn session memory, and reconstructed worker/verifier traces. Session cases expose reset, isolation, ambiguity and cutoff behavior. The comparison separates the six development-visible agent cases from the older 60-question intent-planning experiment; the 24-conversation memory checks measure engineering contracts. Independent accuracy requires a dedicated assessment. Traces show selected event metadata and incomplete usage without publishing raw model transcripts. Live financial questions, retrieval and model calls run in the local application. Supported answers and refusals retain their recorded scope. Experiment labels are at the agent-review stage. Independent human assessment and production customer validation require separate work.

Internal `docs/superpowers/` plans, raw reports, databases, model files, full labels, traces and runtime data are outside the publication allowlist. Review the generated artifact as well as source before public release. The source audit is preliminary. A complete credential and history audit is a separate review step. Licensing awaits an owner decision and addition of a `LICENSE` file. Third-party reports and assets retain their own usage conditions. Ordinary authorized source integration continues under the established workflow.

## Publish a reviewed update

CI validates the static site and retains review artifacts under the public repository's GitHub access rules. Treat those artifacts as publicly accessible. Publishing uses `.github/workflows/pages-manual.yml`, named `Publish reviewed Astro site (manual)`. After the concrete artifact is reviewed and publication is authorized for that release, dispatch the workflow on `main` with `publish_public_site` enabled. The workflow requires GitHub Pages configuration, account eligibility and any enforced environment approvals.

The 2026-12-03 showcase update has release-specific authorization to use this manual workflow after review and integration. Verify deployment through the workflow results and live routes. Local setup ends after validation and preview. Publishing an update requires authorization for that release, beyond ordinary source integration. The existing release is already public. Future repository visibility changes require separate explicit confirmation.

The annual-brief home section adds three recorded states: a source-backed Maotai comparison, an early-cutoff block, and a CATL prior-value mismatch. Facts and calculated values have separate labels; expanded evidence retains exact amounts, source dates, hashes, formulas and unresolved questions. Comparison readiness is limited to the supported numerical checks. See [annual brief usage and boundaries](annual-brief.md). Browser tests can use a task-specific `SITE_PREVIEW_PORT`; the default remains 18748.

## Research workspace presentation

The 2026-12-05 redesign keeps Astro and the existing 24 routes. The home page starts with a compact project introduction and an annual comparison table. A desktop section index links to recorded questions, agent runs and evaluation. On small screens the index wraps above the content and the comparison table scrolls inside its own keyboard-focusable region. Each metric retains expandable formulas and exact source amounts. The question replay places its answer beside report evidence on wide screens and stacks those panels on smaller screens. Historical retrieval results expand on demand.

The presentation follows Carbon-style table and disclosure patterns, using local system fonts and a restrained blue accent. It adds no UI dependencies or remote assets. Financial calculations, replay records and source-verification behavior retain their existing contracts. The accompanying English and Chinese wording review makes scope and evidence requirements explicit. This release passed 573 Python tests, Ruff, the package type gate, the offline demo, all 67 provisional query cases, Astro checks, 40 Node tests, 24-route artifact validation and 16 desktop/mobile browser checks. These are engineering checks for the stated scope. Independent financial accuracy requires its own evaluation.

The shared navigation offers System, Light and Dark appearance. The default follows the operating system. The browser stores your selection for later visits and applies it across site routes and languages. System mode follows OS changes while the page is open. When browser storage is blocked, the selector still works for the current page. With JavaScript disabled, CSS follows the OS and hides the selector. Both palettes cover financial tables, source excerpts, status labels and documentation code blocks.
