"""Synthetic evaluation checks, not an independent financial benchmark."""

def test_comparison_keeps_refusals_and_failures_in_denominator():
    from financial_report_rag.agent_evaluate import compare_cases
    cases = [{'id': 'missing', 'category': 'missing', 'partition': 'test',
              'question': '营收', 'as_of': '2025-01-01', 'expected': {'action': 'clarify'}},
             {'id': 'unsafe', 'category': 'unsafe', 'partition': 'test',
              'question': 'DROP', 'as_of': '2025-01-01', 'expected': {'action': 'refuse'}}]
    def baseline(case):
        return {'status': 'clarify' if case['id']=='missing' else 'unsupported'}
    def fails(case):
        raise TimeoutError('secret')
    report=compare_cases(cases,variants={'baseline':baseline,'broken':fails})
    assert report['variants']['baseline']['case_count']==2
    assert report['variants']['broken']['case_count']==2
    assert all(r['status']=='error' for r in report['variants']['broken']['cases'])
    assert 'secret' not in str(report)
    assert report['provenance']['independent_benchmark'] is False


def test_duplicate_case_ids_are_rejected():
    import pytest

    from financial_report_rag.agent_evaluate import compare_cases
    c={'id':'a','category':'x','partition':'test','question':'x','as_of':'2025-01-01',
       'expected':{'action':'refuse'}}
    with pytest.raises(ValueError):
        compare_cases([c,c],variants={'baseline':lambda _: {'status':'refused'}})


def test_cli_rejects_case_ids_that_could_escape_output_directory(tmp_path):
    import json

    import pytest

    from financial_report_rag.agent_evaluate import main
    path=tmp_path/'cases.json'
    path.write_text(json.dumps([{'id':'../escape'}]))
    output=tmp_path/'output'
    with pytest.raises(SystemExit):
        main([str(path),'--output-dir',str(output),'--source-revision','test','--model','test'])
    assert not output.exists()


def test_malformed_executor_output_is_counted_as_failure():
    from financial_report_rag.agent_evaluate import compare_cases
    c={'id':'a','category':'x','partition':'test','question':'x','as_of':'2025-01-01',
       'expected':{'action':'refuse'}}
    report=compare_cases([c],variants={'invalid':lambda _:None})
    assert report['variants']['invalid']['cases'][0]['status']=='error'
    assert report['variants']['invalid']['case_count']==1
