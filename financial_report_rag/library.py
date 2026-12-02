"""Immutable acquisition reuse and disposable JSON retrieval artifacts.

Trust boundary: the catalog pins provenance, not publisher content hashes. A
manifest checksum detects accidental source changes; it does not authenticate a
publisher. Keep acquisitions and caches in owner-controlled storage. JSON avoids
pickle execution, and payload hashes detect corruption, but an attacker able to
rewrite both payload and hash can forge evidence. Rebuild from a trusted source
when storage integrity is uncertain. Locks coordinate cooperating local processes;
external writers must not mutate sources during indexing or retrieval.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

import pypdf
from llama_index.core.schema import TextNode

from financial_report_rag import reports
from financial_report_rag.reports import ReportRetriever


def _encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def _lock(path):
    # Persistent lock files must not be unlinked: waiters share the same inode.
    import fcntl
    with path.open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def _source(path, metadata):
    digest = _sha(path)
    if metadata.get('sha256') != digest:
        raise ValueError('Report checksum mismatch or missing checksum')
    return digest


def load_or_acquire(report_id='apple-2024', *, refresh=False) -> tuple[Path, dict]:
    """Reuse only fully verified current catalog acquisitions; refresh adds a copy.

    Any damaged acquisition belonging to this report fails closed, even if a
    different valid copy exists. Explicit refresh bypasses reuse without removing
    or modifying historical acquisitions.
    """
    if report_id not in reports.CATALOG:
        raise ValueError('Unknown report id; arbitrary URL downloads are not supported')
    root = reports.reports_dir()
    root.mkdir(parents=True, exist_ok=True)
    with _lock(root / '.library-acquisition.lock'):
        if refresh:
            return reports.fetch_report(report_id)
        candidates = []
        for folder in sorted(root.iterdir()):
            if not folder.is_dir():
                continue
            known = folder.name.startswith(report_id + '-')
            manifest = folder / 'manifest.json'
            metadata = {}
            try:
                metadata = json.loads(manifest.read_text())
                if not isinstance(metadata, dict):
                    raise TypeError('Invalid manifest')
                if not known and metadata.get('report_id') != report_id:
                    continue
                if folder.is_symlink() or manifest.is_symlink():
                    raise ValueError('Symlink acquisition is not supported')
                if metadata.get('report_id') != report_id or any(
                    metadata.get(key) != value for key, value in reports.CATALOG[report_id].items()
                ):
                    raise ValueError('Report catalog provenance mismatch')
                path = folder / 'report.pdf'
                if path.is_symlink():
                    raise ValueError('Symlink source is not supported')
                _source(path, metadata)
                candidates.append((path, metadata))
            except (OSError, ValueError, TypeError) as exc:
                if known or (isinstance(metadata, dict)
                             and metadata.get('report_id') == report_id):
                    raise ValueError(f'Corrupt known report acquisition: {folder.name}') from exc
        if candidates:
            return candidates[-1]
        return reports.fetch_report(report_id)


def _node_id(source_sha256, metadata, text, position):
    """Content/provenance identity independent of paths and random parser UUIDs."""
    return hashlib.sha256(_encoded({'source_sha256': source_sha256,
                                   'metadata': metadata, 'text': text,
                                   'position': position})).hexdigest()


def _read_cache(path, identity, metadata):
    payload = json.loads(path.read_text())
    nodes = payload['nodes']
    if payload['identity'] != identity or payload['nodes_sha256'] != hashlib.sha256(
        _encoded(nodes)
    ).hexdigest():
        raise ValueError('Index integrity mismatch')
    if not isinstance(nodes, list) or not nodes:
        raise ValueError('Empty index')
    restored = []
    for position, node in enumerate(nodes):
        page = node['metadata']['pdf_page']
        if (type(page) is not int or page < 1 or not isinstance(node['text'], str)
                or not node['text'].strip()
                or node['metadata'] != {**metadata, 'pdf_page': page}):
            raise ValueError('Invalid indexed evidence')
        expected_id = _node_id(identity['source_sha256'], node['metadata'],
                               node['text'], position)
        if node['id'] != expected_id:
            raise ValueError('Index node identity mismatch')
        restored.append(TextNode(id_=expected_id, text=node['text'], metadata=node['metadata']))
    return ReportRetriever(restored)


def _publish(path, payload):
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='wb', dir=path.parent, prefix='.index-',
                                         delete=False) as stream:
            name = stream.name
            stream.write(_encoded(payload))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if name is not None and os.path.exists(name):
            os.unlink(name)


def load_or_index(path, metadata, *, chunk_words=350) -> ReportRetriever:
    """Verify the source on every call; rebuild invalid derived artifacts only.

    Cache identity covers the complete metadata, source hash, PDF parser version,
    and page/whitespace chunk algorithm version. Stable node IDs hash the source,
    node metadata (including page), text and ordinal position, and survive reloads.
    No objects are deserialized from
    pickle. The caller must supply a verified source checksum, including for local
    PDFs; load_or_acquire provides one for catalog reports.
    """
    path = Path(path)
    metadata = json.loads(_encoded(metadata))  # Detach caller-owned mutable data.
    if type(chunk_words) is not int or chunk_words < 20:
        raise ValueError('chunk_words must be an integer of at least 20')
    digest = _source(path, metadata)
    identity = {'source_sha256': digest, 'metadata': metadata, 'chunk_words': chunk_words,
                'parser_version': pypdf.__version__, 'chunk_version': 'page-whitespace-v1',
                'node_id_version': 'source-metadata-text-position-v1',
                'schema_version': 1}
    key = hashlib.sha256(_encoded(identity)).hexdigest()
    cache = path.with_name(f'index-v1-{key}.json')
    with _lock(cache.with_suffix('.lock')):
        _source(path, metadata)
        try:
            result = _read_cache(cache, identity, metadata)
        except (OSError, ValueError, KeyError, TypeError):
            result = reports.index_report(path, metadata, chunk_words=chunk_words)
            _source(path, metadata)
            for position, node in enumerate(result.nodes):
                node.id_ = _node_id(digest, node.metadata, node.text, position)
            nodes = [{'id': node.id_, 'text': node.text, 'metadata': node.metadata}
                     for node in result.nodes]
            _publish(cache, {'identity': identity, 'nodes': nodes,
                             'nodes_sha256': hashlib.sha256(_encoded(nodes)).hexdigest()})
        _source(path, metadata)
        return result


def _validate_facts(db, path, metadata):
    from financial_report_rag import facts
    # Explicit scope of the current Apple FY2024 comparative parser.
    for metric in ('revenue', 'net_income'):
        for year in (2022, 2023, 2024):
            _, evidence = facts.lookup(db, metric, year, metadata['published'])
            expected = {**metadata, 'fiscal_period': f'FY{year}',
                        'report_fiscal_period': metadata['fiscal_period'],
                        'source_path': str(path.resolve()), 'pdf_page': 32}
            if any(evidence.get(key) != value for key, value in expected.items()):
                raise ValueError('Cached facts do not match requested source metadata')


def load_or_ingest_facts(path, metadata) -> Path:
    """Reuse a source-validated facts DB, or ingest into a fresh external folder.

    Every return validates both metrics across FY2022–FY2024 through facts.lookup,
    including reparsing source evidence. This saves database creation, not source
    validation. Receipts bind the source path/hash, complete metadata, pypdf version
    and facts module revision; damaged derived DBs are retained, never overwritten.
    """
    import sqlite3

    from financial_report_rag import facts

    path = Path(path)
    metadata = json.loads(_encoded(metadata))
    digest = _source(path, metadata)
    if any(metadata.get(key) != value for key, value in reports.CATALOG['apple-2024'].items()):
        raise ValueError('Unsupported source provenance')
    identity = {'source_sha256': digest, 'source_path': str(path.resolve()),
                'metadata': metadata, 'parser_version': pypdf.__version__,
                'facts_parser_sha256': _sha(Path(facts.__file__)), 'schema_version': 1}
    key = hashlib.sha256(_encoded(identity)).hexdigest()
    receipt = path.with_name(f'facts-v1-{key}.json')
    with _lock(receipt.with_suffix('.lock')):
        _source(path, metadata)
        try:
            payload = json.loads(receipt.read_text())
            if payload['identity'] != identity:
                raise ValueError('Facts cache identity mismatch')
            db = Path(payload['db_path'])
            if _sha(db) != payload['db_sha256']:
                raise ValueError('Facts cache checksum mismatch')
            _validate_facts(db, path, metadata)
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error):
            db = facts.ingest_facts(path, metadata)
            _source(path, metadata)
            _validate_facts(db, path, metadata)
            _publish(receipt, {'identity': identity, 'db_path': str(db.resolve()),
                               'db_sha256': _sha(db)})
        _source(path, metadata)
        return db
