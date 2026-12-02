import sqlite3
from decimal import Decimal

import pytest

from financial_report_rag import Refusal, bootstrap, build_graph, growth, lookup


@pytest.fixture
def db(tmp_path):
    return bootstrap(tmp_path)


def invoke(db, **changes):
    args = {'company': 'Orbit Widgets', 'year': 2024, 'as_of': '2025-03-01',
            'operation': 'growth'}
    args.update(changes)
    return build_graph(db).invoke(args)


def test_demo(db):
    result = invoke(db)
    assert '25.00%' in result['answer']
    assert 'SYNTHETIC FICTIONAL' in result['answer']
    assert 'fictional-orbit-2023.txt' in result['answer']
    assert result['trace'] == ['retrieve', 'parameterized_lookup', 'calculate', 'answer']


@pytest.mark.parametrize('changes', [
    {'year': 2022}, {'as_of': '2025-02-28'},
    {'company': "Orbit Widgets' OR 1=1 --"},
    {'company': "'; DROP TABLE facts;--"}, {'operation': 'eval'},
    {'as_of': 'not-a-date'},
])
def test_graph_refusal(db, changes):
    assert invoke(db, **changes)['answer'].startswith('REFUSED:')
    assert lookup(db, 'Orbit Widgets', 2024, '2025-03-01')['value'] == '125'


def test_no_future_evidence(db):
    result = invoke(db, as_of='2024-03-01', year=2023, operation='revenue')
    assert '100 USD million' in result['answer']
    assert '2025-03-01' not in str(result)


@pytest.mark.parametrize('column,value', [('value', '0'), ('unit', 'thousand'),
                                           ('currency', 'EUR')])
def test_inconsistent_graph(db, column, value):
    # Fixed test-only SQL; production lookup never interpolates inputs.
    statements = {'value': 'UPDATE facts SET value=? WHERE year=2023',
                  'unit': 'UPDATE facts SET unit=? WHERE year=2023',
                  'currency': 'UPDATE facts SET currency=? WHERE year=2023'}
    with sqlite3.connect(db) as conn:
        conn.execute(statements[column], (value,))
    assert invoke(db)['answer'].startswith('REFUSED:')


def test_bootstrap_preserves_changed_report(db):
    report = db.parent / 'fictional-orbit-2024.txt'
    report.write_text('SYNTHETIC changed evidence', encoding='utf-8')
    bootstrap(db.parent)
    assert report.read_text(encoding='utf-8') == 'SYNTHETIC changed evidence'
    assert 'disagree' in invoke(db)['answer']


@pytest.mark.parametrize('operation', ['revenue', 'growth'])
def test_malformed_decimal_refuses(db, operation):
    report = db.parent / 'fictional-orbit-2024.txt'
    report.write_text(report.read_text(encoding='utf-8').replace('125', 'not-numeric'),
                      encoding='utf-8')
    with sqlite3.connect(db) as conn:
        conn.execute('UPDATE facts SET value=? WHERE year=2024', ('not-numeric',))
    result = invoke(db, operation=operation)
    assert result['answer'].startswith('REFUSED:')
    assert result['trace'][-1] == 'refuse'


def test_decimal(db):
    facts = [lookup(db, 'Orbit Widgets', y, '2025-03-01') for y in [2023, 2024]]
    assert growth(facts) == Decimal(25)
    facts[0]['value'] = 'NaN'
    with pytest.raises(Refusal):
        growth(facts)


def test_graph_keeps_optional_dictionary_schema(db):
    graph = build_graph(db)
    expected_types = {
        'company': 'string', 'year': 'integer', 'as_of': 'string',
        'operation': 'string', 'facts': 'array', 'evidence': 'array',
        'answer': 'string', 'error': 'string', 'trace': 'array',
    }
    for schema in (graph.get_input_jsonschema(), graph.get_output_jsonschema()):
        assert schema['type'] == 'object'
        assert not schema.get('required')
        assert {name: prop['type'] for name, prop in schema['properties'].items()} == expected_types
    result = invoke(db)
    assert isinstance(result, dict)
    assert set(result) == set(expected_types) - {'error'}
