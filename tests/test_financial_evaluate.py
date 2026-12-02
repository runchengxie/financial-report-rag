import json

import pytest

from financial_report_rag import financial_evaluate


def test_numeric_and_refusal_denominators_are_separate():
    cases = [
        {'id': 'v', 'category': 'value', 'partition': 'dev', 'question': 'synthetic',
         'as_of': '2025-01-01', 'expected': {'action': 'answer', 'value': '12', 'unit': 'CNY',
          'evidence': {'sha256': 'synthetic', 'pdf_page_number': 2}}},
        {'id': 'r', 'category': 'pre_publication', 'partition': 'holdout', 'question': 'future',
         'as_of': '2025-01-01', 'expected': {'action': 'refuse'}},
    ]
    def execute(case):
        if case['id'] == 'r':
            return {'status': 'refused'}
        return {'status': 'answered', 'answer': {'value': '12', 'unit': 'CNY',
                'citations': [{'sha256': 'synthetic', 'pdf_page': 2, 'published': '2024-12-01'}]}}
    result = financial_evaluate.evaluate_cases(cases, executor=execute)
    assert result['numeric']['count'] == 1
    assert result['numeric']['correct'] == 1
    assert result['citation']['correct'] == 1
    assert result['refusal']['expected_count'] == 1
    assert result['refusal']['precision'] == 1
    assert result['refusal']['recall'] == 1


def test_unsupported_is_not_counted_as_correct_clarification():
    cases = [{'id': 'c', 'category': 'missing_year', 'partition': 'dev', 'question': 'synthetic',
              'as_of': '2025-01-01', 'expected': {'action': 'clarify'}}]
    result = financial_evaluate.evaluate_cases(cases, executor=lambda c: {'status': 'unsupported'})
    assert result['action_correct'] == 0
    assert result['numeric']['count'] == 0
    assert result['numeric']['accuracy'] is None


def test_refusal_with_an_answer_payload_is_not_a_correct_refusal():
    cases = [{'id': 'r', 'category': 'pre_publication', 'partition': 'dev',
              'question': 'synthetic', 'as_of': '2025-01-01', 'expected': {'action': 'refuse'}}]
    result = financial_evaluate.evaluate_cases(cases, executor=lambda c: {
        'status': 'refused', 'answer': {'value': '12', 'unit': 'CNY'}})
    assert result['action_correct'] == 0
    assert result['refusal']['correct'] == 0
    assert result['refusal']['precision'] == 0
    assert result['refusal']['recall'] == 0


def value_case(identity='v'):
    return {'id': identity, 'category': 'value', 'partition': 'dev',
            'company': 'Synthetic Co', 'fiscal_year': 2024, 'company_group': 'synthetic',
            'as_of': '2025-01-01', 'expected': {'action': 'answer', 'value': '12', 'unit': 'CNY',
            'evidence': {'sha256': 'synthetic', 'pdf_page_number': 2}}}


def valid_answer():
    return {'status': 'answered', 'answer': {'value': '12', 'unit': 'CNY',
            'citations': [{'sha256': 'synthetic', 'pdf_page': 2, 'published': '2024-12-01'}]}}


@pytest.mark.parametrize('malformed', [
    None, 'private-error-body', [], {'status': []},
    {'status': 'answered', 'answer': 'private-error-body'},
    {'status': 'answered', 'answer': None},
    {'status': 'answered', 'answer': {'value': {'private-error-body': 1}}},
    {'status': 'answered', 'answer': {'value': '12', 'unit': 'CNY', 'citations': None}},
    {'status': 'answered', 'answer': {'value': '12', 'unit': 'CNY', 'citations': 'private-error-body'}},
    {'status': 'answered', 'answer': {'value': '12', 'unit': 'CNY', 'citations': [None]}},
    {'status': 'answered', 'answer': {'value': '12', 'unit': 'CNY', 'citations': [
        {'sha256': 'synthetic', 'pdf_page': 2, 'published': 123}]}},
    {'status': 'answered', 'answer': {'value': '12', 'unit': 'CNY', 'citations': [
        {'sha256': 'synthetic', 'pdf_page': 2}]}},
    {'status': 'answered', 'answer': {'value': 'private-error-body', 'unit': 'CNY',
                                    'citations': []}},
    {'status': 'answered', 'answer': {'value': '12', 'unit': 'CNY', 'citations': [
        {'sha256': 'synthetic', 'pdf_page': True, 'published': '2024-12-01'}]}},
    {'status': 'answered', 'answer': {'value': '12', 'unit': 'CNY', 'citations': [
        {'sha256': 'synthetic', 'pdf_page': 2, 'published': '2024-99-99'}]}},
])
def test_malformed_executor_output_fails_and_continues(malformed):
    if isinstance(malformed, dict):
        malformed = {**malformed, 'code': 'private-error-body',
                     'model_run': {'error': 'private-error-body'}}
    result = financial_evaluate.evaluate_cases(
        [value_case('bad'), value_case('good')],
        executor=lambda case: malformed if case['id'] == 'bad' else valid_answer())
    assert result['count'] == 2
    assert result['action_correct'] == 1
    assert result['numeric']['count'] == result['citation']['count'] == 2
    assert result['numeric']['correct'] == result['citation']['correct'] == 1
    assert result['cases'][0]['status'] == 'error'
    assert 'private-error-body' not in json.dumps(result)


def test_executor_exception_records_failure_without_error_body():
    def execute(case):
        if case['id'] == 'bad':
            raise RuntimeError('private-error-body')
        return valid_answer()

    result = financial_evaluate.evaluate_cases(
        [value_case('bad'), value_case('good')], executor=execute)
    assert result['count'] == 2
    assert result['action_correct'] == 1
    assert result['numeric']['correct'] == result['citation']['correct'] == 1
    assert 'private-error-body' not in json.dumps(result)


@pytest.mark.parametrize('scenario, expected_exit', [
    ('correct', 0), ('citation_failure', 1), ('numeric_failure', 1),
    ('action_failure', 1), ('refusal_only', 0), ('empty', 1), ('malformed', 1),
])
def test_cli_success_contract(tmp_path, monkeypatch, capsys, scenario, expected_exit):
    from financial_report_rag import a_share

    case = value_case()
    response = valid_answer()
    if scenario == 'citation_failure':
        response['answer']['citations'][0]['sha256'] = 'wrong-source'
    elif scenario == 'numeric_failure':
        response['answer']['value'] = '13'
    elif scenario == 'action_failure':
        response = {'status': 'refused'}
    elif scenario == 'refusal_only':
        case.update(category='pre_publication', expected={'action': 'refuse'})
        response = {'status': 'refused'}
    elif scenario == 'malformed':
        response = {'status': 'answered', 'answer': 'private-error-body'}
    labels = tmp_path / 'labels.json'
    labels.write_text(json.dumps({'cases': [] if scenario == 'empty' else [case]}))
    calls = []

    def answer_plan(plan):
        calls.append(plan)
        return response

    monkeypatch.setattr(a_share, 'answer_plan', answer_plan)
    monkeypatch.setattr('sys.argv', ['financial-evaluate', str(labels), '--mode', 'engine'])
    assert financial_evaluate.main() == expected_exit
    result = json.loads(capsys.readouterr().out)
    assert result['count'] == (0 if scenario == 'empty' else 1)
    assert len(calls) == result['count']
    assert 'private-error-body' not in json.dumps(result)
    if scenario == 'refusal_only':
        assert result['numeric']['accuracy'] is None
        assert result['citation']['accuracy'] is None
        assert result['refusal']['recall'] == 1


@pytest.mark.parametrize('status', ['refused', 'unsupported', 'clarify'])
def test_nonanswer_payload_cannot_satisfy_numeric_or_citation_target(status):
    result = financial_evaluate.evaluate_cases(
        [value_case('bad'), value_case('good')],
        executor=lambda case: {'status': status, 'answer': 'private-error-body'}
        if case['id'] == 'bad' else valid_answer())
    assert result['count'] == 2
    assert result['numeric']['count'] == result['citation']['count'] == 2
    assert result['numeric']['correct'] == result['citation']['correct'] == 1
    assert result['cases'][0]['status'] == status
    assert result['cases'][0]['actual_value'] is None
    assert 'private-error-body' not in json.dumps(result)
