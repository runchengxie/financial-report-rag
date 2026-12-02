# 财报证据检索与分析演示

[English](README.md) · [在线展示站](https://runchengxie.github.io/financial-report-rag/zh-CN/)

这个演示项目回答支持范围内的财报问题，提供来源引用，并用 Decimal 计算数值。项目使用 LlamaIndex 检索、LangGraph 工作流和 SQLite 只读查询，用于学习与作品展示，不提供投资建议，也没有经过验证的生产客户部署。

界面默认英文，支持中英文提问。数值问答覆盖 Apple FY2024，以及贵州茅台、美的集团和宁德时代 FY2023、FY2024 的六份固定年报。答案涵盖营收、已支持的利润口径及其同比。证据缺失或问题超出范围时，应用要求澄清或拒答。

应用默认使用规则和 BM25。实验性本地模型在记录的长问题上表现较差。[A 股实验指南](docs/a-share-models.zh-CN.md)保留了 60 道 Agent 交叉审阅题目的结果，以及 CPU 模型和向量实测。SEC 在线导入在收到 HTTP 403 后仍未验证。

在线展示站在浏览器中回放已有结果。运行支持范围内的财报问答需使用本地应用。站点首次发布对应 PR #6 合并后的 `f22d50a`。当前部署状态见 [Actions](https://github.com/runchengxie/financial-report-rag/actions)。源码推送和合并不会自动发布 Pages。

## 开始使用

安装 Python 3.12 和 uv，将 DATA_ROOT 设为仓库外的数据目录，再运行离线演示或 Streamlit 界面。

```bash
export DATA_ROOT=/absolute/path/to/data
export UV_PROJECT_ENVIRONMENT="$DATA_ROOT/financial-report-rag/envs/development"
uv sync --locked
uv run financial-report-rag demo
uv run streamlit run financial_report_rag/ui.py
```

虚构案例由 FY2023 的 1 亿美元增长至 FY2024 的 1.25 亿美元，同比增长 25.00%。首次获取真实报告需要联网。后续加载会校验并复用已有报告、索引和财务数据库。

验证命令、数据约定与证据限制见[开发与演示指南](docs/guide.zh-CN.md)。Apple PDF 来自 AnnualReports 镜像，披露日期由人工维护，引用使用从 1 开始的 PDF 页序号。英文报告采用词法检索，问题解析只支持限定表述。RAGFlow 提供经模拟测试的可选 REST 适配器，真实服务行为仍未验证。

本轮审计和检查范围见[维护记录](docs/maintenance-2026-12-02.zh-CN.md)。

静态构建、浏览器检查和手动 Pages 发布流程见[站点配置与发布](docs/site.zh-CN.md)。

类型门禁、缓存迁移和独立人工评测交接见[评测准备与录像说明](docs/evaluation-readiness.zh-CN.md)。
