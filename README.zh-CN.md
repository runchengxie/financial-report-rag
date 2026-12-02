# 财报证据检索与分析 Demo

[English](README.md) · [静态展示站配置与审阅](docs/site.zh-CN.md)

结合 LlamaIndex 检索、LangGraph 工作流、SQLite 只读查询与 Decimal 计算的可追溯演示项目。用于学习和作品展示，不提供投资建议，也不代表生产客户交付。

## 当前范围

- 双语界面，默认英文，可切中文；使用指标卡片和可展开证据。
- 离线合成工作流，明确区别于真实披露。
- 受限中英文问题解析，支持营收/净利润与同比；数值执行覆盖 Apple FY2024 和六份固定 A 股年报。默认规则，可选本地模型不得改变受支持范围或生成 SQL/代码。
- 真实 Apple 报告 BM25 检索、从 1 开始的 PDF 页序号引用，以及窄范围财务表解析。PDF 来自 AnnualReports 镜像而非发行人服务器；披露日期为人工维护，未经实时核验。
- 校验哈希和来源后复用报告、版本化 JSON 索引和经过校验的财务数据库。
- 开发者编写的意图评测、单元/界面测试和可选 Playwright 无头烟测。
- A 股来源获取、明确人民币单位与调整列，以及 60 道来源扎实、经 Agent 交叉复核的题目。已记录真实 CPU 模型/向量实验：默认保留 BM25，小模型仍属实验且长问题表现不足。SEC 在线导入在 403 后仍未验证。

## 开始使用

需要 Python 3.12 和 uv，先设置仓库外的数据目录：

```bash
export DATA_ROOT=/absolute/path/to/data
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/development"
uv sync --locked
uv run financial-report-rag demo
uv run streamlit run financial_report_rag/ui.py
```

合成案例由 FY2023 的 1 亿美元增长至 FY2024 的 1.25 亿美元，同比增长 **25.00%**；公司与披露均为虚构。首次获取真实报告需要联网，后续校验通过后复用已有文件。英文报告检索仍为词法检索；受限问题解析器不是通用翻译器或语义搜索引擎。

优先阅读 [A 股来源与本地模型实测](docs/a-share-models.zh-CN.md)。

验证命令、浏览器测试、数据约定、实验接口、证据边界与下一阶段质量目标，见[开发、实验与演示指南](docs/guide.zh-CN.md)。RAGFlow 仍为仅经模拟测试的可选 REST 适配器，不是已验证服务，也不是主流程依赖。
