# Evaluation readiness and local demonstration

[简体中文](evaluation-readiness.zh-CN.md) · [Project overview](../README.md)

The project now has a Python type gate, versioned embedding caches and an offline handoff for independently written human labels. The human assessment remains pending until independent people complete and review the pack. Existing agent-reviewed results keep their original scope.

## Type checks

The development group pins `ty==1.0.0`. Run the complete package check with the optional model libraries installed. This step installs runtime libraries. Model acquisition and inference are separate operations.

```bash
uv sync --locked --group models
uv run --locked --group models ty check src/financial_report_rag
uv run --locked ruff check .
uv run --locked pytest
```

CI keeps the base test environment separate from the model-library typing job. The base environment supports importing `financial_report_rag.embeddings` through lazy optional-runtime loading. LangGraph 1.2.24 schema construction has a narrow documented constructor typing boundary for ty 1.0.0. The actual TypedDict schemas and runtime calls remain unchanged, with regression coverage for their fields and output mappings.

## Cache identity and migration

New benchmark caches use `financial-report-rag.e5-vectors.v2`. Identity includes `e5-onnx-v1`, Python and package versions, effective CPU embedding configuration, model-file hashes and exact ordered passage/query fingerprints. Sampling and label fingerprints remain included.

The key changes when the adapter revision, runtime, configuration or inputs change. The first compatible run creates a new cache file. Existing unversioned caches remain retained as legacy records. Reuse requires the v2 identity. Use a separate task output directory. Preserve old identities and keep publication of shared latest pointers under separately coordinated authorization. A malformed matching cache stops the run with a validation error, preserving the existing file.

Adapter maintainers must increment `ADAPTER_REVISION` when tokenization, pooling or other embedding semantics change. The benchmark validates vector counts, dimensions, finite values and nonzero vectors before retrieval consumes them. These checks establish format compatibility. Writer authentication requires a separately trusted access and provenance mechanism.

## Independent human handoff

Follow the [human evaluation guide](human-evaluation.md). A 24-row blank template can be prepared now. Human-authored questions, reviewed expected answers and a real scored blind run are still required. Human-authored status requires actual independent human authorship. Agent-generated questions retain their agent provenance. Keep the gold pack inaccessible to the run operator and retain the freeze digest through a trusted independent record.

## Record the actual application

The [demo-20261202 recording release](https://github.com/runchengxie/financial-report-rag/releases/tag/demo-20261202) contains reviewed media from `c2f4d9f`. `scripts/record_demo.py` captures the actual local Streamlit interface using Playwright. It asserts one Moutai FY2024 revenue answer, opens its source excerpt and verifies refusal at a cutoff before publication. Browser automation performs the clicks. The recording uses existing verified report bytes and the deterministic rules workflow.

Use an isolated data directory and an existing corpus, then start the application in one terminal. Keep the source clean and commit the recording script before producing a release artifact.

```bash
export DATA_ROOT=/absolute/path/to/task-data
export CNINFO_CORPUS_ROOT=/absolute/path/to/acquired/corpus
uv sync --locked --group browser
uv run --group browser playwright install --with-deps --only-shell chromium ffmpeg
uv run streamlit run src/financial_report_rag/ui.py --server.headless true \
  --server.address 127.0.0.1 --server.port 18754 --browser.gatherUsageStats false
```

In another terminal using the same environment, record into a new directory outside Git.

```bash
uv run --group browser python scripts/record_demo.py \
  --url http://127.0.0.1:18754 --corpus-root "$CNINFO_CORPUS_ROOT" \
  --output-dir "$DATA_ROOT/financial-report-rag/experiments/demo-recording" \
  --locale zh-CN --seconds 90
```

The output contains `recording.webm`, three screenshots and `manifest.json`. The manifest records the source revision, dirty-state flag, report hash, video hash and asserted events. The video captures browser visuals only. A release may include a compressed MP4 and a bilingual transcript derived from the actual events. Generated media and raw reports remain outside Git. Review the frames for private paths and credentials before uploading.

## Validation record

The local combined check passed 432 Python tests, Ruff, full-package ty and all 67 provisional intent cases. The site passed its 17 Node tests, Astro/TypeScript checks, twelve-route artifact validation and four desktop/mobile browser tests. Human-completed labels and a scored independent run remain pending.

A real local E5 cold run created a v2 cache for the existing 218 chunks and 18 questions. A second run reused the same identity and returned identical retrieval metrics. Measured embedding/cache time was 36.960 seconds cold and 0.042 seconds warm on this run. The warm measurement covers cache loading. The experiment reuses the existing agent-reviewed sample. Independent human benchmarking remains at the blank-pack handoff stage. Older cache files were retained.
