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
