# Static showcase: setup and review

[简体中文](site.zh-CN.md) · [Project overview](../README.md)

The Astro site in `site/` presents recorded evidence and existing documentation. The source repository is public, and GitHub Pages is configured for Actions deployment. Building or merging source does not automatically publish the website: use the reviewed manual workflow below. Check the repository's Actions and Pages settings for current deployment status.

## Install and validate

Use Node.js 24 and npm. From the repository root, set an absolute external `DATA_ROOT`, then keep the following environment variables in the same shell for build, validation and preview:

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

Astro 7 stages prerendered files under `site/.astro` and renames them into the output directory. The build output must be on the same physical filesystem as the source: crossing a filesystem or sandbox mount boundary can fail with `EXDEV`. The `/tmp` paths above share the source filesystem on the current development machine; verify that assumption on another machine. In the local agent sandbox, the build requires an unsandboxed tool invocation because of the mount boundary; normal user shells are unaffected. No symlinks or filesystem workarounds are needed. After a successful build, optionally copy the completed output to an external retention directory, keeping `SITE_OUTPUT_DIR` unchanged for preview and validation:

```bash
mkdir -p "$DATA_ROOT/financial-report-rag/site/retained-review"
cp -R "$SITE_OUTPUT_DIR" "$DATA_ROOT/financial-report-rag/site/retained-review/"
```

Use a new retention directory for each review to avoid combining artifacts.

`check` checks Astro/TypeScript; `test` runs the Node unit tests. `validate` checks the 12-page output, project-base links and selected publication boundaries. Playwright starts its own preview on port 18748 and tests desktop/mobile behavior. Keep that port free; stop a separately running preview before running browser tests. These checks do not constitute a comprehensive security or licensing audit.

## Preview the built artifact

In the same shell, from `site/`:

```bash
npm run preview -- --host 127.0.0.1 --port 18748
```

Open <http://127.0.0.1:18748/financial-report-rag/>. This is a local preview address, not a deployed site. Use the same base and output settings used for the build. For source development, `npm run dev -- --host 127.0.0.1 --port 18749` uses a separate port; it does not replace validation of the built artifact.

## Published content boundary

There are 12 allowlisted routes under `/financial-report-rag/`: an English home and docs index, their Chinese equivalents under `zh-CN/`, and four document pages in each language. The document IDs are `guide`, `a-share-models`, `validation-2026-12-02` and `validation-a-share-2026-12-02`. Their source files are the corresponding `docs/<id>.md` and `docs/<id>.zh-CN.md`; long evidence prose is imported from those originals. This setup guide is repository documentation and is not an additional site route.

The replay selects curated recorded outcomes in the browser. It does not submit live financial questions, run retrieval or call a model/backend API, and needs no API keys or runtime service. Supported answers and refusals retain their recorded scope. Agent-reviewed experiments are not human gold labels or production customer results.

Internal `docs/superpowers/` plans, raw reports, databases, model files, full labels, traces and runtime data are outside the publication allowlist. Review the generated artifact as well as source before public release. A preliminary source audit found no obvious credentials; this is not a complete credential/history audit. The already-public repository currently has no `LICENSE`; licensing remains an owner decision. This is not a claim that the repository cannot remain public or that ordinary authorized source integration must stop. This guide does not select a license or grant reuse rights for third-party reports or assets.

## Public release is a separate decision

CI validates the static site and retains review artifacts. Artifact access follows the existing public repository’s GitHub access rules; these are not private CI artifacts. CI does not automatically publish Pages. The `Publish reviewed Astro site (manual)` workflow requires manual dispatch on `main` with `publish_public_site` explicitly enabled, after the owner has reviewed the concrete artifact and confirmed public publication. Required GitHub Pages configuration, account eligibility and environment approvals must also be satisfied.

Ordinary authorized source integration into the existing public repository proceeds under the established workflow; it does not authorize publishing Pages. No repository visibility change is planned. Any future visibility change would be a separate action from publishing a public Pages artifact and would require its own explicit confirmation. Do not enable hosting or run the publishing workflow as part of local setup. The configured site origin is a build setting, not evidence of a live deployment.
