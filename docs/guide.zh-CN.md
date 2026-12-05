# 开发、实验与演示

[English](guide.md) · [项目概览](../README.zh-CN.md)

Python 包位于 `src/financial_report_rag/`，测试位于 `tests/`，运行辅助脚本位于 `scripts/`，Astro 网站位于 `site/`。导入包或启动界面前运行 `uv sync --locked`。开发环境通过可编辑安装加载 `src/` 中的源码，安装包继续使用 `financial_report_rag` 导入名和 `financial-report-rag` 命令。wheel 包含中英文语言资源。CI 安装构建后的 wheel，在仓库外检查导入与 CLI。

## 已支持的流程

原有数值流程执行 Apple FY2024 营收、净利润与同比。[A 股扩展](a-share-models.zh-CN.md)另加入六份固定年报及不同的人民币利润口径。中英文问题由受限的离线规则解析，需明确财年，例如 `Apple FY2024 revenue growth` 或 `苹果2024财年营收同比增长率`。缺少信息时要求澄清。其他公司、超出范围的指标和含糊自然年会触发澄清或拒答。证据截止日期由调用方指定。微软问题需要另行加载对应报告，当前应用语料覆盖上文列出的来源。

应用依次处理问题 → 受约束意图 → 数据覆盖校验 → 检索 → 只读查数 → Decimal 计算 → 引用答案或拒答。原有 `query.validate_plan` 校验 Apple/Microsoft 字段。可选本地模型扩展使用独立严格校验并实际调用回环模型服务，默认仍用规则。该校验覆盖结构与范围，问题理解质量需单独评测。SQL、计算及答案格式由应用的确定性流程控制。

## 安装与常规验证

需要 Python 3.12 和 uv。运行前明确设置仓库外的 DATA_ROOT。并行测试使用独立环境与任务数据目录。

```bash
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/development"
uv sync --locked
uv run pytest
uv run ruff check .
uv run financial-report-rag demo
uv run python -m financial_report_rag.query_evaluate
uv run streamlit run src/financial_report_rag/ui.py
```

界面默认英文，可切换中文。语言选择的保存范围为当前会话。文本使用稳定语义键与英文回退。

## 报告与数据库复用

报告按钮检查清单、目录来源和文件哈希后复用已有下载。JSON 文本块索引的标识包含源文件校验值、完整元数据、解析器版本和切块参数。财务数据库回执也绑定来源与解析器版本。缓存事实仍需对照 PDF 重新校验。复用可以减少重复下载、建索引和建库。每次加载仍需校验证据。

显式调用 `library.load_or_acquire(refresh=True)` 会新增下载并保留历史材料。已知报告的源文件损坏时拒绝继续。派生产物损坏可重建。各次下载采用独立留存路径，清理由所有者显式管理。当前本地锁使用 Unix/Linux 的 `fcntl`。目录来源和本地哈希用于本地来源核对，发行人身份认证需要独立信任机制。存储访问由所有者控制。JSON 保存静态数据，识别内容与校验值的协同替换需要独立可信的完整性记录。

PDF、清单、索引、数据库和运行产物保存在配置的数据根目录。Apple PDF 来自第三方托管的 AnnualReports 镜像，另记 SEC 引用。引用按文件顺序从 1 开始计算 PDF 页序号，印刷页码可能不同。披露日期采用固定来源配置中的离线登记值。

## 评测与实验证据

现有检查分别覆盖以下证据范围。

1. 离线合成单元与界面测试验证工程行为。
2. `query_evaluate` 测量开发者编写的意图用例。开发组与保留组仍属暂定。证据阶段为开发者编写的意图回归，独立财务金标准与广泛语言理解评测需要专门题集。
3. 现有真实 PDF 烟测只核对固定哈希样本中的两项检索金额，以及公司和披露时间过滤。覆盖范围限于这些检查。
4. SEC 解析仍属离线探索。A 股扩展另行记录了真实本地模型与多语言嵌入实验，见对应指南。

对已有下载运行原有真实报告烟测。

```bash
uv run python -m financial_report_rag.evaluate /absolute/path/to/acquisition/manifest.json
```

后续质量题集需独立核对相关原文、精确金额、财务期间、单位、披露版本与预期拒答。同一问题族或报告的改写题须归入同一分区。分别报告检索 recall@k/MRR、数值准确性、引用支持和拒答精确率/召回率及样本数。最初目标是在少量公司与报告年度上建立约 60 道独立核对的端到端问题。[A 股扩展](a-share-models.zh-CN.md)现已记录 60 道基于来源、经 Agent 交叉审阅的题目。题目配置在开发中可见，问题族也有重复，独立人工财务标注是下一证据阶段。

### SEC companyfacts 探索

`xbrl.parse_companyfacts` 接受调用方提供的 JSON、CIK、指标、明确起止期间和截止日期，选择无歧义的合格 10-K 美元事实，保留标签、申报编号、期间和申报日期。最新版本冲突或多个营收标签竞争时拒绝选择。当前导入范围为上述合格观测，公司自定义标签、10-K/A、通用 IFRS 和 PDF 对账属于后续扩展。companyfacts 金额单位为美元基础单位，Apple PDF 表格使用百万美元。

```bash
uv run python scripts/experiment.py xbrl /absolute/path/companyfacts.json \
  --cik 0000320193 --metric revenue --start 2023-10-01 --end 2024-09-28 \
  --as-of 2024-11-01
```

探索期间 Apple、Microsoft 的在线 SEC 请求均返回 HTTP 403，真实多公司导入验证属于后续任务。遵守来源访问政策。不得切换凭据绕过 403，也不得根据这些失败请求声称已有数据覆盖。

### 检索对比探索

`retrieval_experiment.compare_retrieval` 比较限定范围的 BM25、调用方提供的向量或分数，以及倒数排名融合。公司、财年与披露时间过滤在候选选择之前执行。`evaluate_queries` 对调用方标注的相关节点计算宏平均 recall@k 和截断 MRR。外部输入与标签的来源登记为调用方提供，独立核验由实验负责人开展。嵌入实验需要显式提供模型文件或调用方向量。

```bash
uv run python scripts/experiment.py retrieval \
  /absolute/path/acquisition/manifest.json /absolute/path/labels.json
```

标签 JSON 的每个元素包含 `query`、`company`、`as_of`、`fiscal_period`、`relevant_ids`。可选 `external_scores` 或 `external_vectors` 加 `query_vector`，键采用 `library.load_or_index(...).nodes` 的稳定节点标识。对比需固定来源、切块、模型和题集。词法运行测量词法检索，语义检索需要使用实际模型对比。A 股指南已记录多语言 E5 与融合的比较。后续可比较双语术语映射加 BM25 和 BGE-M3 等其他多语言向量模型，再决定是否加入重排序。记录模型版本、硬件、建索引时间、p50/p95 延迟、内存、token 用量及 API 支出。成本与延迟结论需要目标负载下的实测。

## 无头浏览器验证

安装可选依赖组与匹配的 Chromium，使用本仓库锁定的 Playwright 依赖，并核对匹配的浏览器版本。

```bash
uv sync --locked --group browser
uv run --group browser playwright install --with-deps chromium
# 终端一，使用任务专属 DATA_ROOT 与空闲端口。
uv run streamlit run src/financial_report_rag/ui.py --server.headless true \
  --server.address 127.0.0.1 --server.port 18743
# 终端二，产物必须在源代码仓库外。
uv run --group browser python scripts/browser_smoke.py \
  --url http://127.0.0.1:18743 \
  --artifacts "$DATA_ROOT/financial-report-rag/experiments/browser-smoke"
```

脚本检查默认英文、合成计算、旧结果清除和缺少报告时的提示，保存截图与 trace。AppTest 覆盖语言切换及其他状态/错误行为。离线浏览器烟测使用合成数据和本地应用流程，真实报告获取及模型调用属于独立实验。可选 GitHub Actions 任务安装匹配的无头浏览器，使用独立临时数据运行脚本。

## 五分钟方案演示

1. 说明应用如何检索和核对财务证据，保持公司、期间与披露日期一致。
2. 加载已有报告，用中文询问一个已支持问题并展示数值。
3. 展开引用与计算过程，解释 PDF 页序号与印刷页码的区别。
4. 把截止日期改到披露前展示拒答。用含糊或超范围问题展示澄清/拒答。
5. 分开说明评测证据、当前覆盖、部署选项与实测资源成本。

当前验证阶段为单用户本地演示，租户权限、客户验收及生产运维需要按试点单独验证。客户试点前需约定数据访问/留存、认证、部署网络、审计可见性、并发与验收指标，再按试点实际需要增加控制。试点结果应与本演示分开记录。

[验证记录](validation-2026-12-02.zh-CN.md)

## 参考资料

- [SEC 接口](https://www.sec.gov/search-filings/edgar-application-programming-interfaces)
- [LangGraph 工作流与 Agent](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LlamaIndex 排名融合](https://developers.llamaindex.ai/python/framework/integrations/retrievers/reciprocal_rerank_fusion/)
- [BGE-M3 模型说明](https://huggingface.co/BAAI/bge-m3)
- [Streamlit 缓存](https://docs.streamlit.io/develop/concepts/architecture/caching)
- [Playwright CI](https://playwright.dev/python/docs/ci)
