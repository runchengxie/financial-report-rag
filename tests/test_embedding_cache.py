"""Cache regressions use synthetic vectors and never load model weights."""

import copy
import importlib.metadata
import json

import pytest

from financial_report_rag import embeddings
from financial_report_rag.embedding_cache import (
    CACHE_SCHEMA,
    cache_identity,
    cache_key,
    validate_cache,
    write_cache,
)


@pytest.fixture
def identity(monkeypatch):
    monkeypatch.setattr(importlib.metadata, 'version', lambda name: f'{name}-test')
    return cache_identity(
        model={'files': {'model.onnx': 'weights', 'tokenizer.json': 'tokenizer'}},
        provenance=embeddings.embedding_provenance(max_length=384),
        passages=['first passage', 'second passage'], queries=['question'],
        sample={'node_ids': ['a', 'b'], 'labels': 'reviewed'},
    )


def payload(identity):
    return {'identity': identity, 'vectors': [[1.0, 0.0], [0.0, 1.0]],
            'query_vectors': [[0.6, 0.8]]}


@pytest.mark.parametrize('field', ['adapter_revision', 'runtime', 'python', 'configuration'])
def test_adapter_runtime_and_effective_configuration_invalidate(identity, field):
    changed = copy.deepcopy(identity)
    changed['embedding'][field] = 'changed'
    assert cache_key(changed) != cache_key(identity)


@pytest.mark.parametrize('group', ['passages', 'queries'])
def test_exact_ordered_text_changes_invalidate_with_same_labels(identity, group):
    arguments = {'model': identity['model'], 'provenance': identity['embedding'],
                 'passages': ['first passage', 'second passage'], 'queries': ['question'],
                 'sample': identity['sample']}
    arguments[group] = list(reversed(arguments[group])) if group == 'passages' else ['question?']
    assert cache_key(cache_identity(**arguments)) != cache_key(identity)


def test_runtime_helper_revision_change_reaches_identity(monkeypatch, identity):
    monkeypatch.setattr(embeddings, 'ADAPTER_REVISION', 'future-adapter')
    assert embeddings.embedding_provenance()['adapter_revision'] == 'future-adapter'
    monkeypatch.setattr(importlib.metadata, 'version', lambda name: 'future-runtime')
    assert embeddings.embedding_provenance()['runtime'] != identity['embedding']['runtime']


def test_missing_optional_distribution_raises_only_on_provenance(monkeypatch):
    def missing(name):
        raise importlib.metadata.PackageNotFoundError(name)
    monkeypatch.setattr(importlib.metadata, 'version', missing)
    with pytest.raises(importlib.metadata.PackageNotFoundError):
        embeddings.embedding_provenance()


def test_old_schema_is_never_accepted(identity):
    old = copy.deepcopy(identity)
    old['schema'] = 'financial-report-rag.e5-vectors.v1'
    assert cache_key(old) != cache_key(identity)
    with pytest.raises(ValueError, match='identity mismatch'):
        validate_cache(payload(old), identity)
    with pytest.raises(ValueError, match='schema'):
        validate_cache(payload(old), old)
    del old['schema']
    with pytest.raises(ValueError, match='identity mismatch'):
        validate_cache(payload(old), identity)


@pytest.mark.parametrize('vectors,queries', [
    ([[1, 0]], [[1, 0]]),
    ([[1, 0], [0, 1]], []),
    ([[1, 0], [1]], [[1, 0]]),
    ([[1, 0], [0, 1]], [[1]]),
    ([[], []], [[]]),
    ([[float('nan'), 1], [0, 1]], [[1, 0]]),
    ([[1, 0], [0, 1]], [[float('inf'), 0]]),
    ([[True, 0], [0, 1]], [[1, 0]]),
    ([[1, 0], [0, 1]], [['1', 0]]),
    ([[0, 0], [0, 1]], [[1, 0]]),
])
def test_malformed_cache_fails_closed(identity, vectors, queries):
    with pytest.raises(ValueError):
        validate_cache({'identity': identity, 'vectors': vectors, 'query_vectors': queries}, identity)


def test_atomic_roundtrip_and_legacy_file_untouched(tmp_path, identity):
    legacy = tmp_path / 'vectors-legacy.json'
    legacy.write_text('legacy bytes')
    target = tmp_path / f'vectors-{cache_key(identity)}.json'
    write_cache(target, payload(identity), identity)
    assert identity['schema'] == CACHE_SCHEMA
    assert validate_cache(json.loads(target.read_text()), identity) == (
        [[1.0, 0.0], [0.0, 1.0]], [[0.6, 0.8]])
    assert legacy.read_text() == 'legacy bytes'
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted([legacy.name, target.name])


def test_invalid_write_preserves_existing_cache(tmp_path, identity):
    target = tmp_path / 'cache.json'
    target.write_text('original')
    bad = payload(identity)
    bad['vectors'] = []
    with pytest.raises(ValueError):
        write_cache(target, bad, identity)
    assert target.read_text() == 'original'


def test_failed_atomic_publish_removes_temporary_file(tmp_path, identity, monkeypatch):
    import financial_report_rag.embedding_cache as cache_module

    def fail(*args):
        raise OSError('simulated publication failure')
    monkeypatch.setattr(cache_module.os, 'replace', fail)
    target = tmp_path / 'cache.json'
    target.write_text('original')
    with pytest.raises(OSError, match='publication failure'):
        write_cache(target, payload(identity), identity)
    assert target.read_text() == 'original'
    assert list(tmp_path.iterdir()) == [target]


def test_benchmark_cold_rebuild_then_validated_reuse(tmp_path, monkeypatch):
    import hashlib
    import runpy
    import sys
    from pathlib import Path
    from types import SimpleNamespace

    import pypdf

    import financial_report_rag.retrieval_experiment as experiment

    pdf = tmp_path / 'synthetic.pdf'
    pdf.write_bytes(b'synthetic fixture, not a real disclosure')
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    labels = tmp_path / 'labels.json'
    labels.write_text(json.dumps({
        'sources': [{'pdf_path': str(pdf), 'sha256': digest, 'company': 'Fixture',
                     'fiscal_year': 2025, 'publication_date': '2026-01-01'}],
        'cases': [{'id': 'fixture', 'category': 'value', 'question': 'Fixture revenue?',
                   'company': 'Fixture', 'fiscal_year': 2025, 'as_of': '2026-02-01',
                   'partition': 'dev', 'expected': {'evidence': {
                       'current_source_amount': '123', 'sha256': digest,
                       'pdf_page_number': 1}}}],
    }))
    monkeypatch.setattr(pypdf, 'PdfReader', lambda path: SimpleNamespace(
        pages=[SimpleNamespace(extract_text=lambda: 'Fixture revenue 123')]))
    monkeypatch.setattr(embeddings, 'fingerprint_model', lambda path: {'files': {'model': 'same'}})
    monkeypatch.setattr(importlib.metadata, 'version', lambda name: 'runtime-v1')
    calls = []

    def embed(texts, **kwargs):
        calls.append(kwargs['kind'])
        return [[1.0, 0.0] for text in texts]

    monkeypatch.setattr(embeddings, 'embed_texts', embed)
    monkeypatch.setattr(experiment, 'evaluate_queries', lambda *args, **kwargs: {'fixture': True})
    output = tmp_path / 'output'
    output.mkdir()
    legacy = output / 'vectors-legacy.json'
    legacy.write_text('legacy bytes')
    monkeypatch.setattr(sys, 'argv', ['retrieval_benchmark.py', str(labels),
                                     '--model-dir', str(tmp_path), '--output-dir', str(output)])
    main = runpy.run_path(str(Path(__file__).parents[1] / 'scripts/retrieval_benchmark.py'))['main']
    main()
    assert calls == ['passage', 'query']
    first = json.loads((output / 'results.json').read_text())
    main()
    assert calls == ['passage', 'query']
    monkeypatch.setattr(importlib.metadata, 'version', lambda name: 'runtime-v2')
    main()
    assert calls == ['passage', 'query', 'passage', 'query']
    second = json.loads((output / 'results.json').read_text())
    assert first['embedding_cache'] != second['embedding_cache']
    assert Path(first['embedding_cache']).exists()
    assert legacy.read_text() == 'legacy bytes'
    damaged = json.loads(Path(second['embedding_cache']).read_text())
    damaged['query_vectors'] = [[float('nan'), 0]]
    Path(second['embedding_cache']).write_text(json.dumps(damaged))
    with pytest.raises(ValueError, match='invalid numeric'):
        main()
    assert calls == ['passage', 'query', 'passage', 'query']
