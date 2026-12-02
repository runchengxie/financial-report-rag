"""Bounded question execution; rule plans are not LLM-generated answers."""
from __future__ import annotations


def answer_question(question, *, as_of, report_path=None, report_metadata=None,
                    report_index=None):
    """Plan first, then execute only the explicitly supported verified PDF workflow.

    Recognizing a company/period is not a claim that its data exists. No caller-
    supplied plan, generated SQL or generated code enters the financial engine.
    Backend failures are intentionally reduced to a stable public refusal.
    """
    from financial_report_rag.query import parse_query

    plan = parse_query(question, as_of=as_of)
    provenance = {'planner': 'offline-rules-v1'}
    if plan['status'] != 'ready':
        return {**plan, **provenance}
    if plan['company'] != 'Apple Inc.' or plan['year'] != 2024:
        return {**provenance, 'status': 'unsupported', 'code': 'unsupported_corpus',
                'message': 'Only Apple FY2024 numerical execution is currently verified.'}
    if report_path is None or report_metadata is None or report_index is None:
        return {**provenance, 'status': 'needs_report', 'code': 'needs_report',
                'message': 'Load and index the supported report first.'}
    try:
        from financial_report_rag.facts import build_facts_graph, lookup
        from financial_report_rag.library import load_or_ingest_facts

        db = load_or_ingest_facts(report_path, report_metadata)
        result = build_facts_graph(db, report_index).invoke({
            'metric': plan['metric'], 'year': plan['year'],
            'as_of': plan['as_of'], 'operation': plan['operation'],
        })
        answer = result['answer']
        if plan['operation'] == 'growth':
            for citation in answer['citations']:
                amount, _ = lookup(db, plan['metric'], int(citation['fiscal_period'][2:]),
                                   plan['as_of'])
                citation['display_amount'] = str(amount)
        return {**provenance, 'status': 'answered', 'answer': answer,
                'plan': plan, 'source_kind': 'verified-apple-pdf'}
    except Exception:  # noqa: BLE001 -- public boundary must not expose private paths/secrets.
        return {**provenance, 'status': 'refused', 'code': 'evidence_unavailable',
                'message': 'Evidence is unavailable, inconsistent, or outside the cutoff.'}
