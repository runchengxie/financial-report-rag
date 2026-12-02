# A-share sources and local-model experiments

[简体中文](a-share-models.zh-CN.md) · [Overview](../README.md)

The demo supports six pinned Chinese annual reports covering 贵州茅台 (`600519`), 美的集团 (`000333`) and 宁德时代 (`300750`) for FY2023/FY2024. It answers revenue, profit attributable to shareholders, adjusted attributable profit, and their YoY growth from the annual accounting-summary table. Coverage follows these fixed report profiles and explicitly selected revisions. General A-share parsing and live revision selection are future extensions.

## Use the interface

Run the existing Streamlit command. In Ask a question, choose A-share, company and report year, then load the selected report. The first load downloads that explicit CNINFO PDF revision. Subsequent loads verify and reuse it. The question's company/year must match the selected report. Use questions such as the following.

- `贵州茅台2024财年营业收入`
- `美的集团2023财年归母净利润同比增长率`
- `宁德时代2024财年扣非归母净利润`

Unqualified `净利润` requests clarification. Unsupported metrics, source mismatches and pre-publication cutoffs trigger clarification or refusal. Amounts are normalized to base CNY. Chinese display uses 亿元. Source table units remain visible. Annual comparatives use the selected report's as-presented figures, including its adjusted prior column. These comparatives can differ from historical first-disclosure values.

CNINFO publication timestamps are converted to Asia/Shanghai dates. The cutoff includes the selected date. Availability is evaluated at calendar-day granularity, with intraday verification left for a separate study. An inline `截至YYYY-MM-DD` must equal the selected cutoff. The parser accepts bounded annual-table/calculation wording. Its interpretation scope follows those supported forms.

## Sources and data contract

`cninfo.discover_reports(code, year, as_of=...)` resolves the issuer's orgId from CNINFO's security directory and returns all annual variants with identity, publication, source URL and revision classification. Incomplete or inconsistent pagination raises an error. Summaries, English versions, original full reports and revisions are distinct. Ambiguous versions require explicit selection.

`cninfo.acquire_report(record, root=...)` fetches only fixed CNINFO HTTPS hosts, rejects redirects, bounds the PDF to 30 MB and writes a unique acquisition with checksum and read-only manifest/PDF. Acquisition uses public requests under the source access policy. The web query endpoint requires availability and stability checks for each intended use. Follow source usage conditions and obtain any permissions required for redistribution.

The application pins six source hashes in `a_share_catalog.py` and checks source metadata plus bytes before calculation. It explicitly selects a source table page, row unit and prior column. Amounts are re-extracted from that source at runtime. The catalog supplies source identity and extraction coordinates. FY2023 宁德时代 uses 万元. FY2024 uses 千元. 茅台 FY2023 includes before/after adjustment columns. Whole PDFs have mixed units, so unit conversion is attached to each fact.

The default storage directory is `DATA_ROOT/financial-report-rag/cninfo/`. Set server environment variable `CNINFO_CORPUS_ROOT` to reuse an external acquisition directory. Downloads, source labels, rendered pages, model files, vectors and test traces remain outside Git. Do not point concurrent writable runs at the same experimental output directory or alter a shared latest/current pointer.

The project accesses these source endpoints through a narrow adapter. The adapter operates within the application process. [Community cninfo-mcp](https://github.com/youhaozhao/cninfo-mcp) is a third-party tool for optional external report discovery. The application runs independently of it.

## Optional local planning model

The default is rules. Local model (experimental) uses a server-configured loopback OpenAI-compatible endpoint. The server owns endpoint configuration and credentials. Model output is restricted to company/year/metric/operation or clarification/refusal. Financial execution uses the validated deterministic workflow. The caller cutoff, explicit issuer/year, metric ambiguity and selected report remain authoritative. A model plan conflicting with an unambiguous rule plan is refused. Rule rejection remains authoritative. Execution requires agreement with an already supported rule intent, and conflicts retain refusal status.

```bash
# Use an owner-controlled local runtime and a pinned GGUF file outside Git.
/path/to/llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 18745 \
  -c 2048 -t 2 --parallel 1 --alias qwen2.5-0.5b-local
export LOCAL_MODEL_BASE_URL=http://127.0.0.1:18745
export LOCAL_MODEL_NAME=qwen2.5-0.5b-local
uv run streamlit run src/financial_report_rag/ui.py
```

The experiment used official Qwen2.5-0.5B-Instruct Q4_K_M, model revision `9217f5db79a29953eb74d5343926648285ec7e67`, GGUF SHA256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`, llama.cpp build `b12921` / commit `08dc1cea9`. Execution used the local CPU runtime throughout. The recorded failures below limit the model's current usefulness.

## Source-grounded evaluation

The retained 60-case dataset was authored by one agent directly from original PDF pages and cross-reviewed by another agent against all six rendered table pages, without reading implementation outputs. The labels are at the agent-cross-review stage. Independent human authorship and review are the next evaluation stage. Development has 40 cases (茅台/美的), and the company-separated holdout has 20 (宁德). Profiles and partitions were visible during development. Interpret results as development-visible checks of these report profiles. Blind assessment and generalization to new reports or wording require separately authored, held-out data.

The dataset contains 18 values, 18 computed growth ratios, six pre-publication refusals, six profit-ambiguity clarifications, six unsupported EBITDA refusals and six missing-year clarifications. Financial values preserve the original displayed precision. Ratios are recalculated from comparative operands in the same report. The resulting ratios retain calculation precision independently of printed rounded percentages.

```bash
export CNINFO_CORPUS_ROOT=/absolute/path/to/acquired/corpus
# Engine: labelled slots, 36 numerical and 6 temporal cases; not language understanding.
uv run python -m financial_report_rag.financial_evaluate /absolute/path/source-gold.json --mode engine
# Original question wording is preserved in these modes.
uv run python -m financial_report_rag.financial_evaluate /absolute/path/source-gold.json --mode rules
uv run python -m financial_report_rag.financial_evaluate /absolute/path/source-gold.json --mode local-model
```

The sample produced the following results.

| Mode | Action match | Numerical checks | Citation metadata |
| --- | --- | --- | --- |
| Labelled-slot engine | 42/42 | 36/36 | 36/36 |
| Rules, original 60 questions | 60/60 | 36/36 | 36/36 |
| Frozen local model, original 60 questions | 18/60 | 0/36 | 0/36 |

The local model requested clarification or refused the long constrained numerical questions. It returned no numerical answers for those questions. Twelve additional short Chinese questions successfully produced source-backed answers with rule-consistent slots. This is a small convenience sample. Rules remain the default pending broader model evaluation. Citation evaluation checks source hash/page/cutoff metadata. Automated textual entailment requires separate evaluation. See `financial_evaluate` output for denominators and failure codes.

## Actual multilingual vector comparison

Install the model experiment dependencies as an optional group. The default application uses the base dependency group.

```bash
uv sync --locked --group models
uv run --group models python scripts/retrieval_benchmark.py /absolute/path/source-gold.json \
  --model-dir /absolute/path/local-e5 --output-dir "$DATA_ROOT/financial-report-rag/experiments/my-retrieval"
```

The local directory must contain `model.onnx` and `tokenizer.json`. Prepare these model files explicitly before running. The experiment used official `intfloat/multilingual-e5-small` revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`, its `onnx/model_qint8_avx512_vnni.onnx` exported as local `model.onnx` (SHA256 `dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88`). E5 query/passage prefixes, attention-mask mean pooling and L2 normalization were applied on CPU with two threads. Model identity and parameters are written with results.

The comparison used the first 20 physical pages of each report, 218 overlapping text chunks and 18 original value questions. Company/year/publication filtering precedes ranking. Relevance targets contain the reviewed amount on its summary page. The labels cover only those target chunks. Exhaustive semantic relevance, entailment, full-document retrieval and cross-company generalization require separate evaluation sets.

| Retrieval | Recall@5 | MRR@5 |
| --- | --- | --- |
| Chinese-bigram BM25 | 1.000 | 0.907 |
| Quantized E5 dense | 0.611 | 0.226 |
| Rank fusion | 0.944 | 0.556 |

The recorded cold embedding run took about 47.7 seconds for passages plus queries. Report cached runs separately as cache-read measurements. These results support retaining BM25 for this sample. The comparison applies to the recorded model, fusion configuration and sample. The experiment API records caller vectors at the caller-supplied evidence stage. This runner records the actual local-model fingerprint and source identities separately.

## Browser and routine validation

Keep `uv run pytest`, `uv run ruff check .`, synthetic demo and existing intent evaluation as the offline baseline. Browser CI uses offline fixtures. Real CNINFO acquisition and model runs use the separate experiment workflow.

For a separately acquired real corpus, start Streamlit with the matching `CNINFO_CORPUS_ROOT`, then run the browser smoke.

```bash
uv sync --locked --group browser
uv run --group browser playwright install --with-deps chromium
uv run --group browser python scripts/a_share_browser_smoke.py \
  --url http://127.0.0.1:18746 --corpus-root /absolute/path/to/acquired/corpus \
  --artifacts "$DATA_ROOT/financial-report-rag/experiments/my-a-share-browser"
```

This verifies revenue, stale-result clearing, selected-report isolation, profit clarification and pre-publication refusal. The server must use the same pre-acquired corpus. The script's local preflight refuses a missing pinned source. UI loading can acquire a source if its server has no cached copy, so configure the shared test root explicitly.

Retained evidence is under `DATA_ROOT/financial-report-rag/experiments/20261202-a-share/`. It includes source receipts and PDFs, source labels and independent cross-review, engine/rules/model results, actual embedding results and browser artifacts. Public redistribution requires source-specific permission review. Full end-to-end citations/financial correctness beyond the pinned annual-summary scope, stronger model selection, broader report formats, quarterly parsing, OCR and production deployment remain separate extensions.

[Validation record](validation-a-share-2026-12-02.md)

## References

- [CNINFO](https://www.cninfo.com.cn/)
- [Community cninfo-mcp and web-interface limitations](https://github.com/youhaozhao/cninfo-mcp)
- [Qwen2.5-0.5B GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)
- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [Multilingual E5 small](https://huggingface.co/intfloat/multilingual-e5-small)
