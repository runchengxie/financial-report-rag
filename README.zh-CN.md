# 财报证据检索与分析 Demo

[English](README.md)

结合文档检索、结构化财务查询和确定性计算的可追溯演示项目。用于学习与作品展示，不提供投资建议，不是生产客户交付。

## 第一阶段范围

先用**明确标注的虚构公司与合成披露**完成离线、可复现演示，验证来源与计算边界；之后再引入真实年报与模型规划。

- LlamaIndex：文档节点与检索。
- LangGraph：显式编排检索、查数、计算和回答/拒答。
- SQLite：参数化查询，不执行模型生成的任意 SQL。
- Decimal：白名单计算，不执行任意代码。

离线阶段不需要模型 API 密钥。离线检索不代表已验证语义搜索效果，合成测试不代表真实财务准确性。

## 运行离线骨架

需要 Python 3.12 和 uv，先指定仓库外的数据目录：

```bash
export DATA_ROOT=/absolute/path/to/data
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/bootstrap"
uv sync --python 3.12 --locked
uv run financial-report-rag demo
uv run pytest
uv run ruff check .
```

示例计算虚构公司 Orbit Widgets 的营收：FY2023 为 100 百万美元，FY2024 为 125 百万美元，同比增长 **25.00%**。下面演示披露时间截止限制：

```bash
uv run financial-report-rag growth --company "Orbit Widgets" --year 2024 --as-of 2025-02-28
```

这条命令应拒答并返回退出码 2，因为合成 FY2024 报告的发布日期为 2025-03-01。

**合成命令仍是工程骨架，不是完整 RAG 助手。**使用 LlamaIndex 对预选的合成报告做关键词匹配，以 LangGraph 编排和模板回答。独立的真实 PDF 检索与中文界面见下文；没有任意自然语言理解或 LLM 生成。虚构文件名不是真实披露引用。

## 数据边界

运行数据和生成产物放在 `DATA_ROOT/financial-report-rag`。不提交真实披露原件、数据库、API 凭证、付费研报或公司私有数据。公开可访问不等于允许再分发；未来接入真实报告时，记录来源 URL、发布日期、校验值，并检查许可与使用条件。

## 真实报告检索与中文界面

结果优先展示指标卡片、明确财年、中文金额单位与计算说明。原文证据和技术 JSON 放入折叠详情，不再替代答案本身；合成结果始终明确标注。修改查询条件后会隐藏旧结果，重新运行后再展示，避免把历史结果误认为当前查询答案。财务数据不构成模型生成的投资结论。

```bash
uv run streamlit run financial_report_rag/ui.py
```

中文界面分别展示合成计算、真实报告证据和可选 RAGFlow。固定 Apple FY2024 报告下载需要网络，来源是 **AnnualReports 第三方镜像，不是发行人服务器**。清单另记录 SEC 来源网址、人工维护的披露日期、校验值和使用限制。原始 PDF 不进入 Git。当前是 LlamaIndex 接口下的英文 BM25 词法检索，不是向量语义检索；英文报告请使用英文查询。引用为从 1 开始的 **PDF 页序号**，不是印刷页码。真实报告检索返回原文。另有窄范围解析器从固定 Apple 报告 PDF 第 32 页读取合并营收与净利润，写入仓库外 SQLite，再由 LangGraph 将检索证据、只读查数和 Decimal 同比计算连接起来。比较年度采用 FY2024 报告的披露截止时间，不冒充原年度当时已知数据。它不是通用财报解析器。

通过界面下载后，可复现四项真实文档检索与范围烟测：

```bash
uv run python -m financial_report_rag.evaluate /absolute/path/to/acquisition/manifest.json
```

GitHub Actions 在 PR 上执行离线测试与 lint；真实报告烟测需要单独获取 PDF，不包含在 CI 中。

真实样本实测：246 个文本块；不含答案数字的营收、净利润查询均在前 10 条中检索到 PDF 第 32 页的预期金额。两项人工烟测**不是完整质量评测**。源文件 SHA256：`ec74758cd767465362c641cf2fd5d8fedd477aed2bf7f62117e67610435dcb88`。

RAGFlow REST 使用服务端环境变量 `RAGFLOW_BASE_URL`、`RAGFLOW_API_KEY`、`RAGFLOW_DATASET_ID`，不要提交密钥。适配器**仅通过模拟测试**，未连接真实服务，也未完成效果对比；不能认为它与本地检索具有相同的时间或权限过滤保证。

## 路线图（部分起步项已实现）

1. 离线合成数据端到端流程与边界测试。
2. 带页码来源的公开财报导入，以及人工核对的财务数据。
3. 版本化评测集：分别测检索、数值、引用支持与拒答。
4. 可选 RAGFlow 检索适配器已通过模拟测试；真实后端与同题对比仍待验证，主流程不依赖它。
5. 简洁中文界面已实现，可选模型接入尚未实现。

## 本项目不能证明什么

不能据此声称具备生产 RAG 部署、客户验收、监管合规、自主多智能体交付或投资业绩。真实数据需要额外核对财务期间、披露时间、币种、单位和合并口径。
