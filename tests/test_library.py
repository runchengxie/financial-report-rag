"""Synthetic offline acquisition and persistent retrieval checks."""
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from financial_report_rag import reports


def library():
    from financial_report_rag import library
    return library


@pytest.fixture
def acquisition(tmp_path, monkeypatch):
    monkeypatch.setattr(reports, 'reports_dir', lambda: tmp_path)
    folder = tmp_path / 'apple-2024-synthetic'
    folder.mkdir()
    path = folder / 'report.pdf'
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    writer = PdfWriter()
    page = writer.add_blank_page(width=200, height=200)
    font = DictionaryObject({NameObject('/Type'): NameObject('/Font'),
                             NameObject('/Subtype'): NameObject('/Type1'),
                             NameObject('/BaseFont'): NameObject('/Helvetica')})
    page[NameObject('/Resources')] = DictionaryObject({
        NameObject('/Font'): DictionaryObject({NameObject('/F1'): writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b'BT /F1 12 Tf 10 100 Td (SYNTHETIC revenue 123) Tj ET')
    page[NameObject('/Contents')] = writer._add_object(stream)
    writer.write(path)
    metadata = {**reports.CATALOG['apple-2024'], 'report_id': 'apple-2024',
                'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'acquired_at': '2026-12-02T00:00:00+00:00'}
    (folder / 'manifest.json').write_text(json.dumps(metadata))
    return path, metadata


def test_reuse_never_downloads(acquisition, monkeypatch):
    def forbidden(*args):
        pytest.fail('Reuse attempted network acquisition')
    monkeypatch.setattr(reports, 'fetch_report', forbidden)
    assert library().load_or_acquire() == acquisition


@pytest.mark.parametrize('damage', ['source', 'provenance', 'manifest', 'identity', 'missing'])
def test_known_corruption_fails_closed(acquisition, monkeypatch, damage):
    path, metadata = acquisition
    manifest = path.with_name('manifest.json')
    if damage == 'source':
        path.write_bytes(b'corrupt')
    elif damage == 'missing':
        path.unlink()
    elif damage == 'manifest':
        manifest.write_text('{')
    else:
        metadata['company' if damage == 'provenance' else 'report_id'] = 'wrong'
        manifest.write_text(json.dumps(metadata))
    monkeypatch.setattr(reports, 'fetch_report', lambda *_: pytest.fail('Redownloaded corruption'))
    with pytest.raises(ValueError):
        library().load_or_acquire()


def test_refresh_preserves_old_acquisition(acquisition, monkeypatch):
    path, metadata = acquisition
    monkeypatch.setattr(reports, 'fetch_report', lambda report_id: (path.parent / 'new.pdf', metadata))
    assert library().load_or_acquire(refresh=True)[0].name == 'new.pdf'
    assert path.exists() and path.with_name('manifest.json').exists()


def test_unknown_id_rejected(acquisition):
    with pytest.raises(ValueError):
        library().load_or_acquire('../escape')


def test_index_reuses_json_without_parsing(acquisition, monkeypatch):
    path, metadata = acquisition
    first = library().load_or_index(path, metadata)
    assert first.retrieve('revenue')[0].node.text == 'SYNTHETIC revenue 123'
    assert list(path.parent.glob('index-v1-*.json'))
    monkeypatch.setattr(reports, 'index_report', lambda *a, **kw: pytest.fail('Reparsed cached PDF'))
    second = library().load_or_index(path, metadata)
    assert second.retrieve('revenue')[0].node.metadata['pdf_page'] == 1


@pytest.mark.parametrize('damage', ['json', 'text', 'metadata', 'version'])
def test_corrupt_derived_cache_rebuilds(acquisition, damage):
    path, metadata = acquisition
    library().load_or_index(path, metadata)
    cache = next(path.parent.glob('index-v1-*.json'))
    content = json.loads(cache.read_text())
    if damage == 'json':
        cache.write_text('{')
    else:
        if damage == 'text':
            content['nodes'][0]['text'] = 'forged revenue 999'
        elif damage == 'metadata':
            content['nodes'][0]['metadata']['company'] = 'Wrong'
        else:
            content['identity']['parser_version'] = 'obsolete'
        cache.write_text(json.dumps(content))
    result = library().load_or_index(path, metadata)
    assert result.retrieve('revenue')[0].node.text == 'SYNTHETIC revenue 123'


def test_cache_never_bypasses_source_checksum(acquisition):
    path, metadata = acquisition
    library().load_or_index(path, metadata)
    path.write_bytes(b'corrupt')
    with pytest.raises(ValueError, match='checksum'):
        library().load_or_index(path, metadata)
    assert path.read_bytes() == b'corrupt'


def test_index_keys_include_metadata_and_chunk_size(acquisition):
    path, metadata = acquisition
    library().load_or_index(path, metadata)
    changed = {**metadata, 'company': 'Synthetic changed provenance'}
    result = library().load_or_index(path, changed, chunk_words=20)
    assert result.nodes[0].metadata['company'] == 'Synthetic changed provenance'
    assert len(list(path.parent.glob('index-v1-*.json'))) == 2


def test_concurrent_index_publication(acquisition):
    path, metadata = acquisition
    module = library()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: module.load_or_index(path, metadata), range(8)))
    assert all(r.retrieve('revenue')[0].node.text == 'SYNTHETIC revenue 123' for r in results)
    assert len(list(path.parent.glob('index-v1-*.json'))) == 1


@pytest.fixture
def fact_source(acquisition, monkeypatch):
    from types import SimpleNamespace

    from financial_report_rag import facts
    path, metadata = acquisition
    monkeypatch.setenv('DATA_ROOT', str(path.parent.parent / 'data'))
    text = '''CONSOLIDATED STATEMENTS OF OPERATIONS
(In millions, except number of shares)
Years ended
2024
2023
2022
Net sales:
Total net sales 120,000 100,000 90,000
Net income 12,000 10,000 9,000
Earnings per share:
'''
    # Only PDF extraction is replaced; SQL ingestion and source-backed lookup are real.
    monkeypatch.setattr(facts, 'PdfReader', lambda _: SimpleNamespace(
        pages=[None] * 31 + [SimpleNamespace(extract_text=lambda: text)]))
    return path, metadata


def test_facts_reuses_verified_database(fact_source, monkeypatch):
    from financial_report_rag import facts
    path, metadata = fact_source
    db = library().load_or_ingest_facts(path, metadata)
    monkeypatch.setattr(facts, 'ingest_facts', lambda *a: pytest.fail('Unnecessary DB ingestion'))
    assert library().load_or_ingest_facts(path, metadata) == db
    assert facts.lookup(db, 'net_income', 2022, '2024-11-01')[0] == 9000


@pytest.mark.parametrize('metric', ['revenue', 'net_income'])
@pytest.mark.parametrize('year', [2022, 2023, 2024])
def test_facts_all_rows_checked_even_with_updated_cache_checksum(fact_source, metric, year):
    import sqlite3

    from financial_report_rag import facts
    path, metadata = fact_source
    db = library().load_or_ingest_facts(path, metadata)
    with sqlite3.connect(db) as con:
        con.execute('UPDATE facts SET value=? WHERE metric=? AND year=?', ('999', metric, year))
    # Simulate a cache whose integrity receipt was also rewritten: lookup must still reject it.
    receipt = next(path.parent.glob('facts-v1-*.json'))
    payload = json.loads(receipt.read_text())
    payload['db_sha256'] = hashlib.sha256(db.read_bytes()).hexdigest()
    receipt.write_text(json.dumps(payload))
    repaired = library().load_or_ingest_facts(path, metadata)
    assert repaired != db and db.exists() and path.exists()
    assert facts.lookup(repaired, metric, year, '2024-11-01')[0] != 999


def test_facts_source_corruption_fails_before_reuse(fact_source):
    path, metadata = fact_source
    library().load_or_ingest_facts(path, metadata)
    path.write_bytes(b'broken source')
    with pytest.raises(ValueError, match='checksum'):
        library().load_or_ingest_facts(path, metadata)


def test_facts_parser_version_change_builds_fresh_database(fact_source, monkeypatch):
    import pypdf
    path, metadata = fact_source
    first = library().load_or_ingest_facts(path, metadata)
    monkeypatch.setattr(pypdf, '__version__', 'future-parser')
    second = library().load_or_ingest_facts(path, metadata)
    assert first != second and first.exists()


def test_first_acquisition_persists_and_subsequently_reuses(acquisition, monkeypatch):
    from contextlib import closing
    from io import BytesIO
    from types import SimpleNamespace

    path, _ = acquisition
    content = path.read_bytes()
    path.with_name('manifest.json').unlink()
    path.unlink()
    path.parent.rmdir()
    monkeypatch.setattr('urllib.request.build_opener', lambda *_: SimpleNamespace(
        open=lambda *a, **kw: closing(BytesIO(content))))
    first = library().load_or_acquire()
    monkeypatch.setattr(reports, 'fetch_report', lambda *a: pytest.fail('Repeated acquisition'))
    assert library().load_or_acquire() == first
    assert first[0].read_bytes() == content


def test_concurrent_facts_reuses_one_database(fact_source):
    path, metadata = fact_source
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: library().load_or_ingest_facts(path, metadata), range(8)))
    assert len(set(results)) == 1


@pytest.mark.parametrize('damage', ['database', 'receipt'])
def test_corrupt_facts_artifact_rebuilds_without_removal(fact_source, damage):
    path, metadata = fact_source
    first = library().load_or_ingest_facts(path, metadata)
    if damage == 'database':
        first.write_bytes(b'broken derived db')
    else:
        next(path.parent.glob('facts-v1-*.json')).write_text('{')
    second = library().load_or_ingest_facts(path, metadata)
    assert second != first and first.exists() and path.exists()


def test_node_ids_survive_cache_reload_and_independent_cold_build(acquisition, tmp_path):
    path, metadata = acquisition
    first = library().load_or_index(path, metadata)
    warm = library().load_or_index(path, metadata)
    other = tmp_path / 'independent'
    other.mkdir()
    copy = other / 'report.pdf'
    copy.write_bytes(path.read_bytes())
    cold = library().load_or_index(copy, metadata)
    assert [n.id_ for n in first.nodes] == [n.id_ for n in warm.nodes]
    assert [n.id_ for n in first.nodes] == [n.id_ for n in cold.nodes]


def test_repeated_chunk_text_has_distinct_stable_ids(acquisition, tmp_path):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import DecodedStreamObject, NameObject

    path, metadata = acquisition
    writer = PdfWriter()
    page = writer.add_page(PdfReader(path).pages[0])
    stream = DecodedStreamObject()
    stream.set_data(b'BT /F1 12 Tf 10 100 Td (' + b'revenue ' * 60 + b') Tj ET')
    page[NameObject('/Contents')] = writer._add_object(stream)
    source = tmp_path / 'repeated.pdf'
    writer.write(source)
    metadata = {**metadata, 'sha256': hashlib.sha256(source.read_bytes()).hexdigest()}
    first = library().load_or_index(source, metadata, chunk_words=20)
    other = tmp_path / 'copy'
    other.mkdir()
    copy = other / 'repeated.pdf'
    copy.write_bytes(source.read_bytes())
    second = library().load_or_index(copy, metadata, chunk_words=20)
    assert len({n.text for n in first.nodes}) == 1
    assert len({n.id_ for n in first.nodes}) == 3
    assert [n.id_ for n in first.nodes] == [n.id_ for n in second.nodes]


def test_index_parser_version_changes_cache_key(acquisition, monkeypatch):
    import pypdf

    path, metadata = acquisition
    library().load_or_index(path, metadata)
    monkeypatch.setattr(pypdf, '__version__', 'future-parser')
    library().load_or_index(path, metadata)
    assert len(list(path.parent.glob('index-v1-*.json'))) == 2
