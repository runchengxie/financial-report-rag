"""Explicitly synthetic statement snippets; no network."""
import pytest

from financial_report_rag.facts import ingest_facts, lookup, parse_operations

TEXT = '''CONSOLIDATED STATEMENTS OF OPERATIONS
(In millions, except number of shares)
Years ended
2023
2024
2022
Net sales:
Total net sales 100,000 120,000 90,000
Net income $ 10,000 $ 12,000 $ 9,000
Earnings per share:
'''


def test_source_checksum(tmp_path):
    source = tmp_path / 'synthetic.pdf'
    source.write_bytes(b'not a real disclosure')
    with pytest.raises(ValueError, match='checksum'):
        ingest_facts(source, {'sha256': 'wrong'})


def test_cutoff_and_integrity(tmp_path, monkeypatch):
    import hashlib
    import json
    import sqlite3

    source = tmp_path / 'synthetic.txt'
    source.write_text('synthetic evidence')
    db = tmp_path / 'test.sqlite'
    from types import SimpleNamespace

    from financial_report_rag.reports import CATALOG

    # Mock only the PDF reader: this fixture is explicitly synthetic, never real-report validation.
    monkeypatch.setattr('financial_report_rag.facts.PdfReader',
                        lambda _: SimpleNamespace(pages=[None] * 31 +
                                                  [SimpleNamespace(extract_text=lambda: TEXT)]))
    evidence = {**CATALOG['apple-2024'], 'source_path': str(source),
                'fiscal_period': 'FY2023', 'report_fiscal_period': 'FY2024', 'pdf_page': 32,
                'quote': parse_operations(TEXT)[0]['quote'],
                'sha256': hashlib.sha256(source.read_bytes()).hexdigest()}
    with sqlite3.connect(db) as con:
        con.execute('CREATE TABLE facts(metric,year,value,evidence)')
        con.execute('INSERT INTO facts VALUES(?,?,?,?)',
                    ('revenue', 2023, '100000', json.dumps(evidence)))
    with pytest.raises(ValueError, match='cutoff'):
        lookup(db, 'revenue', 2023, '2024-10-31')
    assert lookup(db, 'revenue', 2023, '2024-11-01')[0] == 100000
    with sqlite3.connect(db) as con:
        con.execute('UPDATE facts SET value=?', ('999999',))
    with pytest.raises(ValueError, match='does not match'):
        lookup(db, 'revenue', 2023, '2024-11-01')
    with sqlite3.connect(db) as con:
        con.execute('UPDATE facts SET value=?, evidence=?',
                    ('100000', json.dumps({**evidence, 'unit': 'billion'})))
    with pytest.raises(ValueError, match='metadata integrity'):
        lookup(db, 'revenue', 2023, '2024-11-01')
    source.write_text('changed synthetic evidence')
    with pytest.raises(ValueError, match='integrity'):
        lookup(db, 'revenue', 2023, '2024-11-01')


def test_reordered_years():
    facts = parse_operations(TEXT)
    assert [(f['year'], f['value']) for f in facts[:2]] == [(2023, '100000'), (2024, '120000')]
    assert facts[0]['quote'] in TEXT


@pytest.mark.parametrize('text', [
    TEXT.replace('100,000', '10,00'),
    TEXT.replace('Net income', 'Net income 1\nNet income'),
    TEXT.replace('(In millions, except number of shares)', ''),
    TEXT.replace('2024', '2023'),
    TEXT.replace('Earnings per share:', ''),
    TEXT.replace('Total net sales', 'Total net sales adjusted'),
])
def test_fail_closed(text):
    with pytest.raises(ValueError):
        parse_operations(text)


def test_facts_graph_keeps_optional_dictionary_schema(tmp_path):
    from financial_report_rag.facts import build_facts_graph

    graph = build_facts_graph(tmp_path / 'unused.sqlite', None)
    expected_types = {
        'metric': 'string', 'year': 'integer', 'as_of': 'string',
        'operation': 'string', 'hits': 'array', 'answer': 'object',
    }
    for schema in (graph.get_input_jsonschema(), graph.get_output_jsonschema()):
        assert schema['type'] == 'object'
        assert not schema.get('required')
        assert {name: prop['type'] for name, prop in schema['properties'].items()} == expected_types
