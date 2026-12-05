# 有边界的 Agent 核验实验

[English](agent-collaboration.md) · [会话记忆](memory.zh-CN.md) · [AutoGen 对照](autogen.zh-CN.md)

默认财务引擎继续采用无状态、确定性的执行流程。可选核验路径实际调用 LangChain
模型和工具，并由 LangGraph 协调证据工作者与核验工作者。实验使用现有固定语料，检验核验流程的工程行为。
多智能体对财务准确率的影响需另行评测，客户部署也需单独验证。

## 执行核验

```python
from financial_report_rag.agent_workflow import (
    LangChainReviewer, local_chat_model, run_collaboration,
)

worker = LangChainReviewer(local_chat_model(
    base_url='http://127.0.0.1:18769', model='local-tool-capable-model'))
verifier = LangChainReviewer(local_chat_model(
    base_url='http://127.0.0.1:18769', model='local-tool-capable-model'))
result = run_collaboration('贵州茅台2024财年营业收入', as_of='2025-06-01',
                           worker=worker, verifier=verifier)
```

先准备固定年报，并将 `CNINFO_CORPUS_ROOT` 指向已获取的语料。此路径不自动下载报告。
本地模型工厂只访问数字回环地址，使用无敏感信息的占位密钥，不继承代理。请求超时
30 秒、提供方重试为零、每次最多生成 384 token，不读取凭据或开放任意远程端点。

每个角色使用新的消息上下文。证据工作者必须调用一次无参数的只读证据工具。核验工作者
把提案当作待查证数据，独立读取证据。最终结构化结论须与来源支持的金额、指标、财年、
单位及证据哈希完全一致。每次工具读取和最终返回前重新核对来源字节与截止日。
确定性引擎计算返回数值。核验角色使用独立上下文，可以与证据工作者使用同一模型，
两者仍可能产生相关错误。独立人工复核需另行安排。

最多两轮角色协作，每个角色两次模型调用，总计最多八次。错误工具调用、无效结论或来源
变化会触发拒答。核验分歧允许再提案一次。最终未通过时返回 `agent_verification_failed`，
不附带数值答案。`reported_token_stop` 在角色执行后检查已报告用量，
实际用量可能超出阈值，也可能缺失。`usage_complete` 标明统计是否完整。
自定义模型和证据回调需自行约束超时。本地工厂限制模型请求，来源读取为同步操作，
当前没有整个工作流的统一墙钟截止时间。

## 复现实验

```sh
uv sync --locked --group models --group autogen
uv run python -m financial_report_rag.agent_evaluate /external/source-gold.json \
  --framework langchain --model local-tool-capable-model \
  --output-dir "$DATA_ROOT/financial-report-rag/experiments/my-agent-comparison" \
  --source-revision EXACT_GIT_COMMIT
```

使用 `uv run --group autogen python -m financial_report_rag.agent_evaluate`
加 `--framework autogen` 执行归档框架的隔离对照。两种路径各自与当前规则基线运行
相同题目。`--limit` 选择前 N 个题目并记录 ID。输出目录必须是仓库外、绝对路径的新目录。
结果保留输入及题集哈希、源码版本、逐题失败、数值与引用元数据检查、p50/p95 耗时、模型
调用次数、已报告 token 与缺失标记。可选审计回调将模型原始响应保存在私有结果目录。
公开答案和审计事件摘要只保留经过筛选的结果与元数据。原始对话和本地来源路径留在私有记录中。
费用与性能提升需单独测量。该题集在开发中可见，独立基准需另行准备。

运行以下命令评测会话。

```sh
uv run python -m financial_report_rag.memory_evaluate \
  --output-dir "$DATA_ROOT/financial-report-rag/experiments/my-memory-comparison" \
  --source-revision EXACT_GIT_COMMIT
```

实验使用 24 组开发者或 Agent 编写的双轮会话，分别核对预设槽位、动作、无状态结果及
明确完整问题的确定性引擎数值和引用。结果衡量与原引擎的一致性，独立准确率需另行核验。
重置清除当前上下文，不删除历史检查点。数据保留与单写入约束见记忆指南。
运行数据库不进入 Git。
