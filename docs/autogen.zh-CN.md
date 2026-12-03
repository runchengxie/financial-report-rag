# AutoGen 对比适配器

[English](autogen.md)

可选的 `autogen` 依赖组提供 AutoGen AgentChat 对比适配器。AutoGen 已归档，仅用于学习和对比；主运行流程仍使用 LangGraph。参见[官方仓库](https://github.com/microsoft/autogen)。

`AutoGenReviewer(model_client, timeout=30).review(question, read_evidence, proposal=None)` 返回 `{"claim": ..., "events": ...}`。为协作协调器分别提供工作者和核验者实例。每次调用都会创建独立的 `AssistantAgent` 上下文，调用一次无参数的 `read_financial_evidence` 工具，再进行一次模型总结。核验结果在五个证据字段之外增加 `supported` 或 `rejected` 判定。格式错误或越权工具请求会终止流程。协调器负责检查证据并决定是否允许修正。

模型客户端配置应放在仓库外，不要将密钥写入提示词或测试数据。返回事件只含角色、框架、用量和工具执行元数据，不含原始工具内容或模型文本。同步接口要求调用方没有运行中的 asyncio 事件循环。超时限制异步模型操作；可信证据回调本身必须及时返回。

测试通过 AutoGen 的真实 `ReplayChatCompletionClient` 执行脚本化的合成消息与函数调用，验证框架编排及错误边界，不代表真实模型或真实财报验证。

两个对比适配器请求相同的严格 JSON 结构：工作者输出五个字段，核验者增加判定字段。AutoGen 通过 `AssistantAgent.output_content_type` 使用严格的 Pydantic 模型，拒绝额外字段和布尔型年份。注入的客户端必须支持结构化输出。模式只约束结构，不预设证据值；协调器仍会核验每项声明。各框架的提示词和工具行为不同，因此该结果不构成框架间的受控因果对比。可选审计回调会在 AssistantAgent 消息校验前捕获模型原始响应，调用方应将记录保存在 Git 仓库外。

记录代理在底层模型客户端返回之后、AssistantAgent 校验最终消息之前运行。提供方客户端可能在自身调用内部先校验结构化输出，因此这类失败仍可能缺少原始文本与用量。未知用量会标记为不完整，审计不保证捕获每个失败的提供方响应。
