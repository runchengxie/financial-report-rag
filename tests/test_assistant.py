"""Boundary tests; fake graph outputs are synthetic, not real-report validation."""
from unittest.mock import MagicMock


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
