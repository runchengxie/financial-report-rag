"""Boundary tests; fake graph outputs are synthetic, not real-report validation."""
from unittest.mock import MagicMock

import pytest


def test_missing_information_is_clarified_before_report_loading():
    from financial_report_rag.assistant import answer_question
    result = answer_question('营收多少', as_of='2025-01-01')
    assert result['status'] == 'clarify'
    assert 'answer' not in result


def test_supported_question_requires_report():
    from financial_report_rag.assistant import answer_question
    result = answer_question('苹果2024财年营收是多少', as_of='2025-01-01')
    assert result['status'] == 'needs_report'
    assert 'answer' not in result


def test_other_company_never_uses_loaded_apple_report():
    from financial_report_rag.assistant import answer_question
    result = answer_question('微软2024财年营收是多少', as_of='2025-01-01',
                             report_path='unused', report_metadata={}, report_index=object())
    assert result['status'] == 'unsupported'
    assert result['code'] == 'unsupported_corpus'


def test_valid_question_invokes_only_allowlisted_graph(monkeypatch):
    from financial_report_rag import facts
    from financial_report_rag.assistant import answer_question
    monkeypatch.setattr('financial_report_rag.library.load_or_ingest_facts', lambda *args: 'synthetic-db')
    graph = MagicMock()
    graph.invoke.return_value = {'answer': {'value': '123', 'metric': 'revenue',
                                           'year': 2024, 'unit': 'USD million',
                                           'citations': []}}
    monkeypatch.setattr(facts, 'build_facts_graph', lambda *args: graph)
    result = answer_question('Apple FY2024 revenue', as_of='2025-01-01',
                             report_path='unused', report_metadata={}, report_index=object())
    assert result['status'] == 'answered'
    assert result['answer']['value'] == '123'
    assert graph.invoke.call_args.args[0] == {
        'metric': 'revenue', 'year': 2024, 'as_of': '2025-01-01', 'operation': 'value'}
    assert result['planner'] == 'offline-rules-v1'


def test_backend_failures_never_leak_secrets(monkeypatch):
    from financial_report_rag.assistant import answer_question
    def fail(*args):
        raise ValueError('/private/credential secret')
    monkeypatch.setattr('financial_report_rag.library.load_or_ingest_facts', fail)
    result = answer_question('Apple FY2024 revenue', as_of='2025-01-01',
                             report_path='unused', report_metadata={}, report_index=object())
    assert result['status'] == 'refused'
    assert 'secret' not in str(result)
    assert 'answer' not in result


def test_a_share_missing_report_is_not_implicitly_downloaded(monkeypatch):
    from financial_report_rag.assistant import answer_question
    def no_report(*args, **kwargs):
        assert kwargs['acquire'] is False
        raise FileNotFoundError('not loaded')
    monkeypatch.setattr('financial_report_rag.a_share.load_report', no_report)
    result = answer_question('贵州茅台2024财年营业收入', as_of='2025-06-01', market='a-share')
    assert result['status'] == 'needs_report'


def test_model_cannot_override_unambiguous_rule_slots(monkeypatch):
    from financial_report_rag.assistant import answer_question
    monkeypatch.setattr('financial_report_rag.local_model.plan_with_local_model',
                        lambda *args, **kwargs: {'status': 'ready', 'company': '贵州茅台',
                                                'year': 2024, 'metric': 'revenue',
                                                'operation': 'growth', 'as_of': '2025-06-01'})
    result = answer_question('贵州茅台2024财年营业收入', as_of='2025-06-01',
                             market='a-share', planner='local-model')
    assert result['status'] == 'refused'
    assert result['code'] == 'model_plan_conflict'


def test_a_share_ambiguous_profit_is_clarified_before_model(monkeypatch):
    from financial_report_rag.assistant import answer_question
    def forbidden(*args, **kwargs):
        raise AssertionError('Model must not override metric ambiguity policy')
    monkeypatch.setattr('financial_report_rag.local_model.plan_with_local_model', forbidden)
    result = answer_question('宁德时代2024财年净利润', as_of='2025-06-01',
                             market='a-share', planner='local-model')
    assert result['status'] == 'clarify'


def test_a_share_selected_report_cannot_be_replaced_by_another_cached_company():
    from financial_report_rag.assistant import answer_question
    result = answer_question('宁德时代2024财年营业收入', as_of='2025-06-01',
                             market='a-share', a_share_selection=('600519', 2024))
    assert result['status'] == 'unsupported'
    assert result['code'] == 'selected_report_mismatch'


@pytest.mark.parametrize('question', [
    '贵州茅台2024财年营业收入（美元）是多少',
    '贵州茅台2024财年营业收入和总资产是多少',
    '贵州茅台2024财年营业收入是多少？仅使用2023年报。',
])
def test_model_cannot_revive_explicitly_unsupported_constraints(monkeypatch, question):
    from financial_report_rag.assistant import answer_question
    monkeypatch.setattr('financial_report_rag.local_model.plan_with_local_model',
                        lambda *args, **kwargs: {'status': 'ready', 'company': '贵州茅台',
                                                'year': 2024, 'metric': 'revenue',
                                                'operation': 'value', 'as_of': '2025-06-01'})
    def forbidden(*args, **kwargs):
        raise AssertionError('Unsupported constraints must not reach financial execution')
    monkeypatch.setattr('financial_report_rag.a_share.answer_plan', forbidden)
    result = answer_question(question, as_of='2025-06-01', market='a-share', planner='local-model')
    assert result['status'] == 'unsupported'
