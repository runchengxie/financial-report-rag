# A 股来源与本地模型实验

[English](a-share-models.md) · [项目概览](../README.zh-CN.md)

当前支持六份固定版本的中文年报，贵州茅台（`600519`）、美的集团（`000333`）、宁德时代（`300750`），各含 FY2023/FY2024。可以查询年度主要会计数据表中的营业收入、归母净利润、扣非归母净利润及同比。应用只支持这些固定报告配置，尚不支持通用 A 股财务解析或实时选择最新修订版。

## 界面使用

运行原有 Streamlit 命令，在财务问答中选择 A 股、公司和报告年度，再加载报告。首次加载下载指定版本的巨潮 PDF，后续校验并复用。问题中的公司、财年必须与选择一致。可使用以下问题。

- `贵州茅台2024财年营业收入`
- `美的集团2023财年归母净利润同比增长率`
- `宁德时代2024财年扣非归母净利润`

只问 `净利润` 会要求澄清。不支持的指标、来源不匹配和披露日前截止日期不返回数值。金额统一为人民币元，中文以亿元展示，同时显示原表单位。上年比较数使用所选报告列示口径，存在调整前后列时采用该版本指定的调整后数。这些比较数可能与历史首次披露值不同。

巨潮时间戳转换为 Asia/Shanghai 日期，截止日包含当日，日内可用时间尚未验证。问题内的 `截至YYYY-MM-DD` 必须与界面截止日期一致。解析器只接受受限的年度表格与计算表述，不具备无限制自然语言理解。

## 来源与数据约定

`cninfo.discover_reports(code, year, as_of=...)` 从巨潮证券目录解析发行人的 orgId，返回年报的身份、披露日期、链接和版本分类。分页不完整或不一致会报错。摘要、英文版、原始全文和修订版分别保留，存在版本歧义时会拒绝自动选择。

`cninfo.acquire_report(record, root=...)` 仅访问固定巨潮 HTTPS 主机，拒绝重定向，PDF 上限 30 MB，写入唯一下载目录并保存校验值和只读清单/PDF。获取过程无需登录或 Cookie，也不绕过反爬限制。网页查询接口缺少数据服务稳定性承诺。使用时需遵守来源条件，再分发前需取得所需许可。

应用在 `a_share_catalog.py` 固定六份来源哈希，计算前核对元数据与文件。配置明确指定原表页、行单位及上年比较列。金额从原文件重新抽取，没有写死在目录中。宁德时代 FY2023 使用万元、FY2024 使用千元。茅台 FY2023 有调整前后两列。整份 PDF 单位混合，因此单位换算绑定到每个事实。

默认保存于 `DATA_ROOT/financial-report-rag/cninfo/`。可通过服务端环境变量 `CNINFO_CORPUS_ROOT` 指定已有下载目录。PDF、来源题集、页面图像、模型、向量和 trace 均在 Git 外。并行可写实验使用不同输出目录，不修改共享 latest/current 指针。

项目采用窄范围来源适配器，没有全局安装 MCP 服务。[社区 cninfo-mcp](https://github.com/youhaozhao/cninfo-mcp) 是第三方工具，可选用于外部报告发现，应用可独立运行。

## 可选本地规划模型

默认使用规则。本地模型（实验）调用服务端配置的回环 OpenAI 兼容接口，界面不输入凭据或 URL。模型只输出公司、财年、指标、操作或澄清/拒答，不生成财务答案、SQL 或代码。调用方截止日期、明确的公司/年度、指标歧义政策及所选报告仍是约束。模型结果与明确规则计划冲突时拒答，不静默回退成规则成功答案。规则已拒绝的条件也不能由模型重新批准。当前模型是已支持意图的确认实验，不扩展可执行问题范围。

```bash
# 使用仓库外、由所有者控制的本地运行程序和固定 GGUF 模型。
/path/to/llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 18745 \
  -c 2048 -t 2 --parallel 1 --alias qwen2.5-0.5b-local
export LOCAL_MODEL_BASE_URL=http://127.0.0.1:18745
export LOCAL_MODEL_NAME=qwen2.5-0.5b-local
uv run streamlit run financial_report_rag/ui.py
```

实验使用官方 Qwen2.5-0.5B-Instruct Q4_K_M，版本 `9217f5db79a29953eb74d5343926648285ec7e67`，GGUF SHA256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`，llama.cpp build `b12921` / commit `08dc1cea9`。没有付费 API 调用。下文保留了模型失败结果，供判断当前适用范围。

## 来源题集与评测

保留的 60 题由一位 Agent 直接读取原始 PDF 编写，再由另一位 Agent 查看全部六张原表图像交叉核对，未依赖实现输出。题集缺少人工金标准标注。开发组 40 题（茅台、美的），按公司隔离的保留组 20 题（宁德）。报告配置和分组在开发中可见，来源范围也较窄，因此无法进行盲测，也无法据此证明对未见报告或表述的泛化。

题目包括 18 个金额、18 个同比、6 个披露日前拒答、6 个净利润歧义澄清、6 个不支持 EBITDA 拒答，以及 6 个缺失财年澄清。金额保留原表显示精度。同比使用同一份报告的本期与上年数重新计算，不直接抄四舍五入后的百分比。

```bash
export CNINFO_CORPUS_ROOT=/absolute/path/to/acquired/corpus
# 引擎评测使用已标注字段，36 个数值和 6 个时间边界，不测语言理解。
uv run python -m financial_report_rag.financial_evaluate /absolute/path/source-gold.json --mode engine
# 以下两种模式保留原始问题措辞。
uv run python -m financial_report_rag.financial_evaluate /absolute/path/source-gold.json --mode rules
uv run python -m financial_report_rag.financial_evaluate /absolute/path/source-gold.json --mode local-model
```

本样本得到以下结果。

| 模式 | 动作符合预期 | 数值检查 | 引用元数据 |
| --- | --- | --- | --- |
| 已标注字段的引擎 | 42/42 | 36/36 | 36/36 |
| 规则，原始60题 | 60/60 | 36/36 | 36/36 |
| 冻结本地模型，原始60题 | 18/60 | 0/36 | 0/36 |

小模型对较长、包含多项约束的数值问题均返回澄清或拒答，未返回数值答案。额外 12 个简短中文问题均返回了有原文支持、与规则字段一致的答案。这只是小规模便利样本，不足以把模型提升为默认。引用检查核对来源哈希、页码及截止日期，尚未自动评估原文能否支持答案。各项分母与失败代码见评测输出。

## 真实多语言向量对比

安装可选依赖。默认应用无需这些包即可运行。

```bash
uv sync --locked --group models
uv run --group models python scripts/retrieval_benchmark.py /absolute/path/source-gold.json \
  --model-dir /absolute/path/local-e5 --output-dir "$DATA_ROOT/financial-report-rag/experiments/my-retrieval"
```

本地模型目录必须包含 `model.onnx` 和 `tokenizer.json`，不会自动下载模型。实验使用官方 `intfloat/multilingual-e5-small` 版本 `614241f622f53c4eeff9890bdc4f31cfecc418b3`，将其 `onnx/model_qint8_avx512_vnni.onnx` 保存为本地 `model.onnx`，SHA256 `dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88`。采用 E5 query/passage 前缀、注意力掩码均值池化和 L2 归一化，CPU 两线程运行。结果记录模型身份与参数。

实验使用每份报告前 20 个 PDF 物理页、218 个有重叠的文本块和 18 个原始金额问题。先过滤公司、财年和披露日期，再排序。相关性标签只覆盖原表页中包含已核对金额的目标块。完整的语义相关性、原文对答案的支持程度、全文检索和跨公司泛化均未评估。

| 检索方式 | Recall@5 | MRR@5 |
| --- | --- | --- |
| 中文双字 BM25 | 1.000 | 0.907 |
| 量化 E5 向量 | 0.611 | 0.226 |
| 排名融合 | 0.944 | 0.556 |

本次冷运行生成文档与查询向量约 47.7 秒。缓存运行不能当作推理时间比较。结果支持在这个样本上保留 BM25，不能推断所有语义模型或融合方法都更差。实验 API 仍将调用方向量标记为未验证。该运行器另行记录实际本地模型指纹及来源身份。

## 浏览器与常规验证

保留 `uv run pytest`、`uv run ruff check .`、合成演示与原有意图评测作为离线基线。浏览器 CI 不下载巨潮报告、不运行模型。

对已经获取的真实报告，使用匹配的 `CNINFO_CORPUS_ROOT` 启动 Streamlit 后运行浏览器检查。

```bash
uv sync --locked --group browser
uv run --group browser playwright install --with-deps chromium
uv run --group browser python scripts/a_share_browser_smoke.py \
  --url http://127.0.0.1:18746 --corpus-root /absolute/path/to/acquired/corpus \
  --artifacts "$DATA_ROOT/financial-report-rag/experiments/my-a-share-browser"
```

脚本验证营收、旧结果清除、所选报告隔离、净利润澄清和披露日前拒答。服务端必须使用同一预先获取的目录。脚本本地预检查会拒绝缺失的固定来源。若服务端没有缓存，界面加载按钮仍可能下载，因此需显式配置一致的测试目录。

本轮证据保存在 `DATA_ROOT/financial-report-rag/experiments/20261202-a-share/`，包括来源回执和 PDF、来源题集与独立交叉审阅、引擎/规则/模型结果、实际向量结果和浏览器产物。不要将这些产物视为可公开再分发的数据集。固定年度摘要表以外的财务正确性、更多模型、报告格式、季报、OCR 和生产部署仍需另行扩展。

[验证记录](validation-a-share-2026-12-02.zh-CN.md)

## 参考资料

- [巨潮资讯](https://www.cninfo.com.cn/)
- [社区 cninfo-mcp 及网页接口限制](https://github.com/youhaozhao/cninfo-mcp)
- [Qwen2.5-0.5B GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)
- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [Multilingual E5 small](https://huggingface.co/intfloat/multilingual-e5-small)
