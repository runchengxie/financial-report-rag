from financial_report_rag.memory_evaluate import CASES, evaluate_memory


def test_frozen_engineering_conversations_and_agreement(tmp_path):
    calls = []
    def engine(question, **kwargs):
        calls.append((question, kwargs))
        return {'status': 'needs_report', 'code': 'needs_report'}
    report = evaluate_memory(tmp_path / 'memory.sqlite', answer_fn=engine)
    assert len(CASES) == 24
    assert all(len(case['turns']) >= 2 for case in CASES)
    assert report['summary']['context_passed'] == report['summary']['turns']
    assert report['summary']['action_passed'] == report['summary']['turns']
    assert report['scope']['independent_gold'] is False
    assert calls


def test_numeric_citation_agreement_omits_raw_report_text(tmp_path):
    def engine(question, **kwargs):
        return {'status': 'answered', 'answer': {
            'value': '123.45', 'unit': 'CNY', 'metric': 'revenue', 'year': 2024,
            'citations': [{'sha256': 'a' * 64, 'pdf_page': 1,
                           'quote': 'PRIVATE RAW REPORT', 'source_path': '/private/input.pdf'}]}}
    report = evaluate_memory(tmp_path / 'memory.sqlite', answer_fn=engine)
    summary = report['summary']
    assert summary['engine_agreement_passed'] == summary['engine_comparisons']
    assert summary['source_answered_turns'] > 0
    assert 'PRIVATE RAW REPORT' not in str(report)
    assert '/private/input.pdf' not in str(report)


def test_rejects_existing_state_and_relative_cli_output(tmp_path):
    import pytest

    from financial_report_rag.memory_evaluate import main
    existing = tmp_path / 'exists.sqlite'
    existing.touch()
    with pytest.raises(ValueError):
        evaluate_memory(existing)
    with pytest.raises(SystemExit):
        main(['--output-dir', 'relative', '--source-revision', 'synthetic'])
