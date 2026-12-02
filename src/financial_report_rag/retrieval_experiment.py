"""Offline BM25 versus caller-supplied, unverified vectors/scores; no models."""
import math
from datetime import date

from financial_report_rag.reports import ReportRetriever


def _number(value):
    if isinstance(value, bool):
        raise ValueError('Boolean score/vector component')  # noqa: TRY004
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('Invalid numeric input') from exc
    if not math.isfinite(value):
        raise ValueError('Nonfinite numeric input')
    return value


def _vector(values):
    vector = tuple(_number(value) for value in values)
    norm = math.hypot(*vector)
    if not vector or not math.isfinite(norm) or norm == 0:
        raise ValueError('Vector must have finite positive norm')
    return tuple(value / norm for value in vector)


def compare_retrieval(nodes, query, *, company, as_of, fiscal_period, top_k=5,
                      external_vectors=None, query_vector=None, external_scores=None,
                      rrf_constant=60):
    """Return stable node-ID rankings for BM25, optional external input, and RRF.

    Scope is applied before BM25 statistics and each top-k candidate selection.
    External maps may cover a subset of nodes; absent nodes have no external rank.
    RRF sums 1/(rrf_constant + one-based rank) over top-k candidates.
    """
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError('top_k must be a positive integer')
    if not company or not fiscal_period:
        raise ValueError('Explicit company and fiscal period required')
    constant = _number(rrf_constant)
    if constant <= 0:
        raise ValueError('rrf_constant must be positive')
    cutoff = date.fromisoformat(as_of)
    nodes = list(nodes)
    ids = [node.node_id for node in nodes]
    if any(not identity for identity in ids) or len(set(ids)) != len(ids):
        raise ValueError('Unique stable node identities required')
    supplied = external_vectors is not None or external_scores is not None
    if external_scores is not None and (external_vectors is not None or query_vector is not None):
        raise ValueError('Supply vectors or scores, not both')
    if (external_vectors is None) != (query_vector is None):
        raise ValueError('Both document and query vectors required')
    scores = {}
    if external_scores is not None:
        scores = {identity: _number(value) for identity, value in external_scores.items()}
    if external_vectors is not None:
        q = _vector(query_vector)
        for identity, values in external_vectors.items():
            vector = _vector(values)
            if len(vector) != len(q):
                raise ValueError('Vector dimensions differ')
            scores[identity] = sum(a * b for a, b in zip(vector, q, strict=True))
    if not set(scores) <= set(ids):
        raise ValueError('External input contains unknown node identities')
    scoped = sorted((node for node in nodes
                     if node.metadata.get('company') == company
                     and node.metadata.get('fiscal_period') == fiscal_period
                     and date.fromisoformat(node.metadata['published']) <= cutoff),
                    key=lambda node: node.node_id)
    hits = ReportRetriever(scoped).retrieve(query) if scoped else []
    lexical = [hit.node.node_id for hit in sorted(
        hits, key=lambda hit: (-hit.get_score(raise_error=True), hit.node.node_id))][:top_k]
    allowed = {node.node_id for node in scoped}
    external = sorted(allowed & scores.keys(), key=lambda identity: (-scores[identity], identity))[:top_k]
    fused = {}
    for ranking in (lexical, external):
        for rank, identity in enumerate(ranking, 1):
            fused[identity] = fused.get(identity, 0) + 1 / (constant + rank)
    return {'lexical': lexical, 'external': external,
            'fusion': sorted(fused, key=lambda identity: (-fused[identity], identity))[:top_k],
            'external_input_status': 'unverified input' if supplied else 'not supplied'}


def evaluate_queries(nodes, queries, *, top_k=5):
    """Macro recall@k and truncated MRR on caller-provided nonempty relevant_ids.

    Each case supplies query/company/as_of/fiscal_period and optional external
    inputs as accepted by compare_retrieval. Labels must reference existing nodes
    in the case scope, regardless of whether they occur in the top-k results.
    Label relevance remains a caller assertion.
    """
    nodes, queries = list(nodes), list(queries)
    if not queries:
        raise ValueError('Labeled queries required')
    totals = {name: {'recall@k': 0.0, 'mrr': 0.0}
              for name in ('lexical', 'external', 'fusion')}
    statuses = set()
    for case in queries:
        args = dict(case)
        labels = args.pop('relevant_ids', None)
        if (not isinstance(labels, (list, tuple, set, frozenset)) or not labels
                or any(not isinstance(identity, str) or not identity for identity in labels)):
            raise ValueError('Nonempty collection of string relevance IDs required')
        relevant = set(labels)
        ranking = compare_retrieval(nodes, top_k=top_k, **args)
        cutoff = date.fromisoformat(args['as_of'])
        allowed = {node.node_id for node in nodes
                   if node.metadata.get('company') == args['company']
                   and node.metadata.get('fiscal_period') == args['fiscal_period']
                   and date.fromisoformat(node.metadata['published']) <= cutoff}
        if not relevant <= allowed:
            raise ValueError('Relevance IDs must exist and match company, period and cutoff scope')
        statuses.add(ranking['external_input_status'])
        for name, metrics in totals.items():
            hits = ranking[name]
            metrics['recall@k'] += len(relevant.intersection(hits)) / len(relevant)
            metrics['mrr'] += next((1 / rank for rank, identity in enumerate(hits, 1)
                                    if identity in relevant), 0)
    return {**{name: {key: value / len(queries) for key, value in metrics.items()}
               for name, metrics in totals.items()},
            'external_input_status': ('unverified input' if 'unverified input' in statuses
                                      else 'not supplied'),
            'query_count': len(queries), 'k': top_k,
            'labels': 'caller-provided; not independently verified'}
