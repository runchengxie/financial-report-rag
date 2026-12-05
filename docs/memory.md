# Bounded conversation memory

[简体中文](memory.zh-CN.md)

`MemoryAssistant` adds SQLite-backed LangGraph session checkpoints around the
existing deterministic answer engine. Every accepted turn calls that engine
again with the current caller cutoff and evidence arguments. Checkpoints retain intent slots.
The engine revalidates evidence and recomputes answers for each accepted turn.

The public memory replay displays both recorded turns together. Select a scenario to compare its follow-up question and answer immediately. Labels distinguish retained, updated and cleared intent fields. User B uses a separate context. An ambiguous profit request keeps the last saved metric visible with a clarification label and leaves its answer empty. The evidence-cutoff scenario shows the changed date and recorded refusal. Desktop screens show the turns side by side, and narrow screens stack them in order.

```python
from financial_report_rag.memory import MemoryAssistant

assistant = MemoryAssistant('/external/private-data/session-memory.sqlite')
assistant.ask('茅台2024财年营业收入', user_id='alice', session_id='research',
              as_of='2025-12-01')
assistant.ask('同比呢', user_id='alice', session_id='research',
              as_of='2025-12-01')
```

Company, fiscal year, metric and value/growth operation persist across instances.
The exact user/session/market tuple identifies a thread. Authentication and
selection of authorized user IDs remain the calling application's responsibility.
Explicit slots replace remembered slots. Complete queries establish a fresh
intent. Partial turns accept only a bounded sequence of company aliases,
`FY2023`/`2023财年`, supported metric names, `同比`/`同比增长`/`同比增长率`,
or `金额`, with optional terminal `呢`/`是多少` and question mark. Missing slots
request clarification. Unknown wording, instructions and ambiguous A-share
`净利润` are never removed to salvage a follow-up. A bounded profit follow-up
requests clarification of the metric (`ambiguous_profit`) without reusing the
previous revenue metric. Rejected turns retain the
previous valid context. Supported companies and financial scope remain those of
the source engine. No model is needed for memory resolution.

`reset=True` clears active remembered context before processing that turn.
It does not erase historical SQLite checkpoints. The file contains private intent
slots. Provision its parent directory and permissions privately, retain it outside
Git under the project's data root, and apply an appropriate retention policy.
No long-term preference store is added. Calls on one assistant instance serialize.
Applications must serialize separate instances/processes that share a database.
The wrapper returns the source result plus `memory.context` and `memory.reset`.
Its injectable `answer_fn` supports offline engineering tests. Real-report accuracy
and model quality require separate evaluations with the corresponding data.
