# 有边界的会话记忆

[English](memory.md)

`MemoryAssistant` 在现有确定性问答引擎外增加由 SQLite 保存的 LangGraph
会话检查点。每个被接受的问题都会使用调用方本次提供的截止日期和证据参数重新执行引擎。
会话检查点保存问题意图，每轮所需的财务证据和答案由引擎重新核验与计算。

```python
from financial_report_rag.memory import MemoryAssistant

assistant = MemoryAssistant('/external/private-data/session-memory.sqlite')
assistant.ask('茅台2024财年营业收入', user_id='alice', session_id='research',
              as_of='2025-12-01')
assistant.ask('同比呢', user_id='alice', session_id='research',
              as_of='2025-12-01')
```

公司、财年、指标及金额/同比操作可跨实例保存。用户、会话和市场的完整组合标识一条会话。
调用应用负责身份认证，并提供经过授权的用户标识。显式指定的字段覆盖记忆。完整问题建立新的意图。
省略字段的追问接受有限的词元组合，包括公司别名、`FY2023`/`2023财年`、已支持的指标、
`同比`/`同比增长`/`同比增长率` 或 `金额`，末尾可加 `呢`/`是多少` 和问号。
缺少必要字段时要求澄清。未知文字、指令和 A 股含义不明的 `净利润` 不会被删去以拼凑有效问题。
符合追问语法但含糊的利润指标返回 `ambiguous_profit`，要求明确指标，不会沿用之前的营业收入。
被拒绝的问题保留上一次有效上下文。公司范围与财务能力沿用原引擎。记忆解析无需模型。

`reset=True` 先清空当前上下文，再处理本次问题。它不会删除历史 SQLite 检查点。
文件包含私有意图字段，应在项目数据根目录下、Git 仓库外保存，预先设置私有目录与权限，
并按需管理保留期限。本实现不增加长期偏好库。同一实例内调用串行执行。
共用数据库的其他实例或进程需要由应用串行调度。
返回值在原引擎结果上增加 `memory.context` 和 `memory.reset`。
可注入的 `answer_fn` 用于离线工程测试。真实年报准确率和模型效果需使用相应数据单独评测。
