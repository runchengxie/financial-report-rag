# A-share sources and local-model experiments

[简体中文](a-share-models.zh-CN.md) · [Overview](../README.md)

The demo now supports six pinned Chinese annual reports: 贵州茅台 (`600519`), 美的集团 (`000333`) and 宁德时代 (`300750`), FY2023/FY2024. It answers revenue, profit attributable to shareholders, adjusted attributable profit, and their YoY growth from the annual accounting-summary table. These are bounded report profiles, not a general A-share financial parser or a live latest-revision service.

## Use the interface

Run the existing Streamlit command. In **Ask a question**, choose **A-share**, company and report year, then load the selected report. The first load downloads that explicit CNINFO PDF revision; subsequent loads verify and reuse it. The question's company/year must match the selected report. Examples:

- `贵州茅台2024财年营业收入`
- `美的集团2023财年归母净利润同比增长率`
- `宁德时代2024财年扣非归母净利润`

Unqualified `净利润` requests clarification. Unsupported metrics, source mismatches and pre-publication cutoffs produce no numeric answer. Amounts are normalized to base CNY; Chinese display uses 亿元. Source table units remain visible. Annual comparatives use the selected report's as-presented figures, including its adjusted prior column; they are not historical first-disclosure values.

CNINFO publication timestamps are converted to Asia/Shanghai dates. The cutoff is inclusive at date granularity, not a claim of intraday availability. An inline `截至YYYY-MM-DD` must equal the selected cutoff. The parser accepts bounded annual-table/calculation wording; it is not unrestricted natural-language understanding.

## Sources and data contract

`cninfo.discover_reports(code, year, as_of=...)` resolves the issuer's orgId from CNINFO's security directory and returns all annual variants with identity, publication, source URL and revision classification. Incomplete or inconsistent pagination raises an error. Summaries, English versions, original full reports and revisions are distinct; there is no automatic ambiguous latest-version choice.

`cninfo.acquire_report(record, root=...)` fetches only fixed CNINFO HTTPS hosts, rejects redirects, bounds the PDF to 30 MB and writes a unique acquisition with checksum and read-only manifest/PDF. No login, cookies or anti-bot bypass is used. The underlying web query endpoint is not a guaranteed official data-service contract. Follow source usage conditions; public availability is not a redistribution license.

The application pins six source hashes in `a_share_catalog.py` and checks source metadata plus bytes before calculation. It explicitly selects a source table page, row unit and prior column. Amounts are re-extracted from that source; financial amounts are not hardcoded in the catalog. FY2023 宁德时代 uses 万元; FY2024 uses 千元. 茅台 FY2023 includes before/after adjustment columns. Whole PDFs have mixed units, so unit conversion is attached to each fact.

Default storage: `DATA_ROOT/financial-report-rag/cninfo/`. Set server environment variable `CNINFO_CORPUS_ROOT` to reuse an external acquisition directory. Downloads, source labels, rendered pages, model files, vectors and test traces remain outside Git. Do not point concurrent writable runs at the same experimental output directory or alter a shared latest/current pointer.

The project uses a narrow adapter to the same source endpoints rather than installing a global MCP server. [Community cninfo-mcp](https://github.com/youhaozhao/cninfo-mcp) remains a possible external discovery tool; it is not a CNINFO official product or a required runtime dependency.

## Optional local planning model

The default is **rules**. **Local model (experimental)** uses a server-configured loopback OpenAI-compatible endpoint. No credentials/URL are entered in the UI. The model emits company/year/metric/operation or clarification/refusal, never financial answers, SQL or code. The caller cutoff, explicit issuer/year, metric ambiguity and selected report remain authoritative. A model plan conflicting with an unambiguous rule plan is refused; no silent successful rule fallback occurs. Requests rejected by rules cannot be re-approved by the model; this is a confirmation experiment over supported intents, not an expansion of executable scope.

```bash
# Use an owner-controlled local runtime and a pinned GGUF file outside Git.
/path/to/llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 18745 \
  -c 2048 -t 2 --parallel 1 --alias qwen2.5-0.5b-local
export LOCAL_MODEL_BASE_URL=http://127.0.0.1:18745
export LOCAL_MODEL_NAME=qwen2.5-0.5b-local
uv run streamlit run financial_report_rag/ui.py
```

The experiment used official Qwen2.5-0.5B-Instruct Q4_K_M, model revision `9217f5db79a29953eb74d5343926648285ec7e67`, GGUF SHA256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`, llama.cpp build `b12921` / commit `08dc1cea9`. There were no paid API calls. Small local model suitability is an empirical question, not a feature checkbox; see the recorded failures below.

## Source-grounded evaluation

The retained 60-case dataset was authored by one agent directly from original PDF pages and cross-reviewed by another agent against all six rendered table pages, without reading implementation outputs. It is **agent-reviewed, not human gold or blind evaluation**. Development has 40 cases (茅台/美的); the company-separated holdout has 20 (宁德). Profiles and partitions are visible during development, so these results do not establish generalization to unseen reports or phrasing.

The dataset contains 18 values, 18 computed growth ratios, six pre-publication refusals, six profit-ambiguity clarifications, six unsupported EBITDA refusals and six missing-year clarifications. Financial values preserve the original displayed precision; ratios use same-report comparative operands rather than printed rounded growth percentages.

```bash
export CNINFO_CORPUS_ROOT=/absolute/path/to/acquired/corpus
# Engine: labelled slots, 36 numerical and 6 temporal cases; not language understanding.
uv run python -m financial_report_rag.financial_evaluate /absolute/path/source-gold.json --mode engine
# Original question wording is preserved in these modes.
uv run python -m financial_report_rag.financial_evaluate /absolute/path/source-gold.json --mode rules
uv run python -m financial_report_rag.financial_evaluate /absolute/path/source-gold.json --mode local-model
```

Observed on this sample:

| Mode | Action match | Numerical checks | Citation metadata |
| --- | --- | --- | --- |
| Labelled-slot engine | 42/42 | 36/36 | 36/36 |
| Rules, original 60 questions | 60/60 | 36/36 | 36/36 |
| Frozen local model, original 60 questions | 18/60 | 0/36 | 0/36 |

The local model clarified/refused the long constrained numerical questions rather than answering. Twelve additional short Chinese questions successfully produced source-backed answers with rule-consistent slots. This is a small convenience sample, not a reason to promote the model to default. Citation evaluation checks source hash/page/cutoff metadata; it is not automated textual entailment grading. See `financial_evaluate` output for denominators and failure codes.

## Actual multilingual vector comparison

Install optional dependencies; the default application does not need them:

```bash
uv sync --locked --group models
uv run --group models python scripts/retrieval_benchmark.py /absolute/path/source-gold.json \
  --model-dir /absolute/path/local-e5 --output-dir "$DATA_ROOT/financial-report-rag/experiments/my-retrieval"
```

The local directory must contain `model.onnx` and `tokenizer.json`. No model is downloaded automatically. The experiment used official `intfloat/multilingual-e5-small` revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`, its `onnx/model_qint8_avx512_vnni.onnx` exported as local `model.onnx` (SHA256 `dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88`). E5 query/passage prefixes, attention-mask mean pooling and L2 normalization were applied on CPU with two threads. Model identity and parameters are written with results.

Scope: first 20 physical pages of each report, 218 overlapping text chunks, 18 original value questions; company/year/publication filtering precedes ranking. Relevance targets contain the reviewed amount on its summary page. They are not exhaustive semantic relevance or entailment labels. This is not a full-document or cross-company generalization benchmark.

| Retrieval | Recall@5 | MRR@5 |
| --- | --- | --- |
| Chinese-bigram BM25 | 1.000 | 0.907 |
| Quantized E5 dense | 0.611 | 0.226 |
| Rank fusion | 0.944 | 0.556 |

The recorded cold embedding run took about 47.7 seconds for passages plus queries; cached runs are different and must not be compared as inference time. These results support retaining BM25 for this sample. They do not show that all semantic models or fusion methods are inferior. The experiment API still labels caller vectors unverified; this runner records the actual local-model fingerprint and source identities separately.

## Browser and routine validation

Keep `uv run pytest`, `uv run ruff check .`, synthetic demo and existing intent evaluation as the offline baseline. Browser CI remains offline and does not fetch CNINFO or run models.

For a separately acquired real corpus, start Streamlit with the matching `CNINFO_CORPUS_ROOT`, then:

```bash
uv sync --locked --group browser
uv run --group browser playwright install --with-deps chromium
uv run --group browser python scripts/a_share_browser_smoke.py \
  --url http://127.0.0.1:18746 --corpus-root /absolute/path/to/acquired/corpus \
  --artifacts "$DATA_ROOT/financial-report-rag/experiments/my-a-share-browser"
```

This verifies revenue, stale-result clearing, selected-report isolation, profit clarification and pre-publication refusal. The server must use the same pre-acquired corpus; the script's local preflight refuses a missing pinned source. UI loading can acquire a source if its server has no cached copy, so configure the shared test root explicitly.

Retained exploration evidence is under `DATA_ROOT/financial-report-rag/experiments/20261202-a-share/`: source receipts and PDFs, source labels and independent cross-review, engine/rules/model results, actual embedding results and browser artifacts. Do not treat these artifacts as a publicly redistributable dataset. Full end-to-end citations/financial correctness beyond the pinned annual-summary scope, stronger model selection, broader report formats, quarterly parsing, OCR and production deployment remain separate extensions.

[Validation record](validation-a-share-2026-12-02.md)

## References

- [CNINFO](https://www.cninfo.com.cn/)
- [Community cninfo-mcp and web-interface limitations](https://github.com/youhaozhao/cninfo-mcp)
- [Qwen2.5-0.5B GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)
- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [Multilingual E5 small](https://huggingface.co/intfloat/multilingual-e5-small)
