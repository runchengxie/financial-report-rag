# AutoGen 对比适配器

[English](autogen.md)

可选的 `autogen` 依赖组提供 AutoGen AgentChat 对比适配器。AutoGen 已归档，仅用于学习和对比；主运行流程仍使用 LangGraph。参见[官方仓库](https://github.com/microsoft/autogen)。

`AutoGenReviewer(model_client, timeout=30).review(question, read_evidence, proposal=None)` 返回 `{"claim": ..., "events": ...}`。为协作协调器分别提供工作者和核验者实例。每次调用都会创建独立的 `AssistantAgent` 上下文，调用一次无参数的 `read_financial_evidence` 工具，再进行一次模型总结。核验结果在五个证据字段之外增加 `supported` 或 `rejected` 判定。格式错误或越权工具请求会终止流程。协调器负责检查证据并决定是否允许修正。

模型客户端配置应放在仓库外，不要将密钥写入提示词或测试数据。返回事件只含角色、框架、用量和工具执行元数据，不含原始工具内容或模型文本。同步接口要求调用方没有运行中的 asyncio 事件循环。超时限制异步模型操作；可信证据回调本身必须及时返回。

测试通过 AutoGen 的真实 `ReplayChatCompletionClient` 执行脚本化的合成消息与函数调用，验证框架编排及错误边界，不代表真实模型或真实财报验证。
