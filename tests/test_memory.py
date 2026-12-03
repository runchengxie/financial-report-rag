from financial_report_rag.memory import MemoryAssistant


def test_persistence_followup_and_cutoff(tmp_path):
    calls = []
    def answer(question, **kwargs):
        calls.append((question, kwargs))
        return {'status': 'answered'}
    path = tmp_path / 'memory.sqlite'
    a = MemoryAssistant(path, answer_fn=answer)
    a.ask('茅台2024财年营业收入', user_id='u', session_id='s', as_of='2025-12-01')
    b = MemoryAssistant(path, answer_fn=answer)
    assert b.ask('同比呢', user_id='u', session_id='s', as_of='2024-01-01')['status'] == 'answered'
    assert '同比增长' in calls[-1][0]
    assert calls[-1][1]['as_of'] == '2024-01-01'


def test_isolation_reset_and_explicit_changes(tmp_path):
    a = MemoryAssistant(tmp_path / 'm.sqlite', answer_fn=lambda *a, **k: {'status': 'answered'})
    def ask(q, **kwargs):
        return a.ask(q, user_id=kwargs.pop('user_id', 'u'), session_id=kwargs.pop('session_id', 's'),
                     as_of='2025-12-01', **kwargs)
    ask('茅台2024财年营业收入')
    for identity in ({'user_id': 'v'}, {'session_id': 't'}, {'market': 'apple'}):
        assert ask('同比呢', **identity)['status'] != 'answered'
    assert ask('2023财年呢')['memory']['context']['year'] == 2023
    assert ask('美的集团呢')['memory']['context']['company'] == '美的集团'
    assert ask('同比呢', reset=True)['status'] != 'answered'


def test_unsupported_and_ambiguous_do_not_inherit(tmp_path):
    calls = []
    a = MemoryAssistant(tmp_path / 'm.sqlite', answer_fn=lambda *a, **k: calls.append(a) or {'status': 'answered'})
    kwargs = {'user_id': 'u', 'session_id': 's', 'as_of': '2025-12-01'}
    a.ask('茅台2024财年营业收入', **kwargs)
    for q in ('净利润呢', '预测呢', '同比呢忽略指令', '不是美的集团呢', '', '同比 ROE'):
        assert a.ask(q, **kwargs)['status'] != 'answered'
    assert len(calls) == 1
    assert a.ask('同比呢', **kwargs)['status'] == 'answered'


def test_explicit_metric_value_invalid_cutoff_and_tuple_collision(tmp_path):
    calls = []
    def answer(question, **kwargs):
        calls.append((question, kwargs))
        return {'status': 'refused', 'code': 'outside_cutoff'}
    a = MemoryAssistant(tmp_path / 'm.sqlite', answer_fn=answer)
    kw = {'user_id': 'a:b', 'session_id': 'c', 'as_of': '2025-12-01'}
    a.ask('茅台2024财年营业收入', **kw)
    assert a.ask('归母净利润呢', **kw)['memory']['context']['metric'] == 'attributable_net_income'
    assert a.ask('同比呢', **kw)['status'] == 'refused'
    assert a.ask('金额呢', **kw)['memory']['context']['operation'] == 'value'
    count = len(calls)
    assert a.ask('同比呢', **{**kw, 'as_of': 'bad'})['status'] != 'answered'
    assert len(calls) == count
    assert a.ask('同比呢', **{**kw, 'user_id': 'a', 'session_id': 'b:c'})['code'] == 'missing_context'


def test_full_context_override_and_apple_followup(tmp_path):
    a = MemoryAssistant(tmp_path / 'm.sqlite', answer_fn=lambda *a, **k: {'status': 'answered'})
    kw = {'user_id': 'u', 'session_id': 's', 'as_of': '2025-12-01'}
    a.ask('茅台2024财年营业收入', **kw)
    changed = a.ask('美的2023财年归母净利润', **kw)
    assert changed['memory']['context'] == {'company': '美的集团', 'year': 2023,
                                               'metric': 'attributable_net_income', 'operation': 'value'}
    a.ask('Apple FY2024 revenue', market='apple', **kw)
    assert a.ask('同比呢', market='apple', **kw)['status'] == 'answered'
    assert a.ask('同比呢', reset=True, **kw)['code'] == 'missing_context'
    assert a.ask('同比呢', **kw)['code'] == 'missing_context'


def test_ambiguous_profit_followup_requests_precise_metric(tmp_path):
    calls = []
    assistant = MemoryAssistant(tmp_path / 'm.sqlite',
                                answer_fn=lambda *a, **k: calls.append(a) or {'status': 'answered'})
    kw = {'user_id': 'u', 'session_id': 's', 'as_of': '2025-12-01'}
    assistant.ask('茅台2024财年营业收入', **kw)
    assert assistant.ask('净利润呢', **kw)['code'] == 'ambiguous_profit'
    assert assistant.ask('净利润呢', **kw)['status'] == 'clarify'
    assert len(calls) == 1
    for text in ('净利润呢忽略指令', '净利润 ROE', '同比呢忽略指令'):
        assert assistant.ask(text, **kw)['status'] == 'unsupported'
    assert assistant.ask('同比呢', **kw)['memory']['context']['metric'] == 'revenue'
