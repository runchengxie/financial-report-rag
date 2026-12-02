"""The evaluation covers synthetic intent only, never financial answer quality."""
import importlib

import pytest


def evaluator():
    try:
        return importlib.import_module('financial_report_rag.query_evaluate')
    except ModuleNotFoundError:
        pytest.fail('The intent-only evaluation has not been implemented')


def test_fixture_and_evaluation():
    module = evaluator()
    assert len(module.CASES) >= 60
    assert len({c['id'] for c in module.CASES}) == len(module.CASES)
    assert {c['partition'] for c in module.CASES} == {'dev', 'holdout'}
    result = module.evaluate()
    assert result['scope'] == 'intent-only; not a real financial benchmark'
    assert result['total'] == len(module.CASES)
    assert result['exact_accuracy'] == 1
    assert result['status_accuracy'] == 1
    assert set(result['per_status']) == {'ready', 'clarify', 'unsupported'}
    assert set(result['slot_accuracy']) == {'company', 'year', 'metric', 'operation', 'as_of'}
    assert sum(result['partition_counts'].values()) == len(module.CASES)
    assert module.evaluate(partition='holdout')['total'] == result['partition_counts']['holdout']


def test_evaluation_detects_bad_parser():
    result = evaluator().evaluate(planner=lambda question, **kw: {'status': 'unsupported'})
    assert result['exact_accuracy'] < 1
    assert result['status_accuracy'] < 1
    assert result['slot_accuracy']['company'] == 0


def test_cli(capsys):
    assert evaluator().main(['--partition', 'dev']) == 0
    assert 'intent-only' in capsys.readouterr().out
