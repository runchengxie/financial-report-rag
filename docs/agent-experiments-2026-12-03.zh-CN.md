# 会话记忆与 Agent 核验实测

[English](agent-experiments-2026-12-03.md) · [复现实验](agent-collaboration.zh-CN.md)

持久会话意图和有边界的模型协作已实现并通过工程验证，默认仍使用确定性引擎。在六道开发题上，LangChain 核验与规则基线得到相同结果，但明显增加耗时；AutoGen 的可选配置只完成了部分题目。这轮测量没有证明多 Agent 带来了额外收益。

## 会话记忆

24 组开发者或 Agent 编写的会话共 48 轮，上下文和预期动作分别通过 48/48。36 次已解析问题与完整明确问题的原确定性引擎在数值/引用投影上一致，其中包含两次披露截止日拒答；34 轮返回来源支持的答案。其余案例检查重置、用户/会话/市场隔离、利润歧义和不安全后缀。这是工程约定及原引擎一致性检查，不是独立财务准确率。调用方仍负责身份认证和跨进程串行调度，重置不删除历史检查点。

## 真实年报与本地模型对照

两种模型路径都使用独立的工作者/核验者上下文，每个角色调用一次只读证据工具，最终返回结构化结论，由确定性规则控制是否发布。核验者另行读取证据，两者一致也不能覆盖原引擎的来源检查。本实验发生在确定性意图解析之后，不是旧版实验性模型意图规划器的新准确率测试。

| 配置 | 正确数值答案 | 引用元数据检查 | p50 秒 | p95 秒 | 尝试的模型调用 | 已报告 token |
| --- | --- | --- | --- | --- | --- | --- |
| LangChain 本轮规则基线 | 6/6 | 6/6 | 0.346 | 0.454 | 0 | 0 |
| LangChain 结构化核验 | 6/6 | 6/6 | 36.683 | 41.362 | 24 | 24862 |
| AutoGen 本轮规则基线 | 6/6 | 6/6 | 0.304 | 0.495 | 0 | 0 |
| AutoGen 结构化核验 | 3/6 | 3/6 | 38.886 | 43.701 | 24 | 18813 已报告，统计不完整 |

AutoGen 其余三题拒答，没有发布未经核验的数值。中断调用缺少用量，因此其 token 合计只是已报告下界。两种配置的提示词和超时范围仍不同：LangChain 每次请求 30 秒，AutoGen 每个角色 30 秒，不能据此判定框架优劣。主机同时运行了其他任务验证，耗时只描述本轮运行，不是受控硬件基准。

初始无结构约束的 LangChain 与 AutoGen 均未通过六题核验，诊断记录继续保留在 `langchain-six` 和 `autogen-six`。它们的工作树代码未冻结，后来也改进了用量统计，因此不作为可复现的最终测量。固定版本 `6311e84` 的 AutoGen 自由文本配置仍为 0/6，记录保留在 `autogen-final-six`。随后在可见样本上调整了结构化输出和先取证协议；最终结果不是未见测试表现，失败配置没有删除。

## 工程验证

最终后端通过 507 项测试、Ruff、含模型库的完整类型门禁，并分别核对有/无 AutoGen 的环境；67 道临时意图题和合成命令行演示通过。安装后的 wheel 在源码目录外检查导入。框架单元测试实际执行框架的消息和工具流程，但模型是脚本化合成对象；真实模型证据仅为上表的单独实测。

在较早的后端交付中，PoC 文档被静态站引用，初始 CI 捕获了新增的仓库内相对链接；改成明确的 GitHub 链接后，本地 Astro 检查、18 项 Node 测试、构建、16 页发布范围检查及 6 项桌面/移动浏览器检查均通过。那次后端交付没有请求或执行 Pages 发布。后续回放网页版本及其扩展后的页面范围见[站点指南](https://github.com/runchengxie/financial-report-rag/blob/main/docs/site.zh-CN.md)。

相关的 [Orchestrator 交接 PR #11](https://github.com/runchengxie/quant-task-orchestrator/pull/11) 已合并至 `47e39c4b4300cacc6c21083caf02cefb54d9e352`，185 项测试通过、8 项按需集成跳过，合并后的 CI 通过。独立的合成演示覆盖恢复、工作者交接、重启和按任务代次验收。两个仓库仍是独立组件，不表示已完成生产 Runtime 集成。

## 复现记录

- 记忆与 LangChain 实测源码：`45e77efdc18cd8978c7f60ce45838d140fb203b4`。
- 最终 AutoGen 实测源码：`7f959d54a959150cb5f9229fd39c4e0871a3e9b7`。
- 框架：LangChain 1.5.2、LangGraph 1.2.24、SQLite checkpointer 3.1.3、AutoGen 0.7.5、Python 3.12.16。
- 模型：Qwen2.5-0.5B-Instruct GGUF Q4_K_M，官方文件版本 `9217f5db79a29953eb74d5343926648285ec7e67`；重新计算 SHA256 为 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`。
- llama.cpp b12921，CPU 双线程、8192 上下文、仅回环服务。请求别名与服务器返回的文件路径标识不同，不能使用 AutoGen 的别名映射估算金额费用。
- 输入标签文件 SHA256：`258a3a64fd3188e651c0d73d47a113d9f23934dbbec80e6afd2811ce42f497f7`。
- 六题集合 SHA256：`9ac783d78e71e224ca5bd7cc1d6f3c8791b0553255692b4cea9df2c779ef4601`。
- 私有产物目录：`DATA_ROOT/financial-report-rag/experiments/20261203-agent-memory/`。`memory-24/report.json`、`langchain-final-six/results.json`、`autogen-structured-six/results.json` 和逐题 `responses-*.json` 保留实际输出；运行数据库和原始对话不进入 Git。

题目 ID 为 `600519-2023-{value,growth}-{revenue,attributable_net_income,adjusted_attributable_net_income}`，仅覆盖一家公司的一份年报。披露日期、单位与哈希沿用固定语料。六题由 Agent 编写和交叉复核，开发时可见，不是独立人工金标准。没有测量金额费用、广泛泛化能力或客户使用效果。
