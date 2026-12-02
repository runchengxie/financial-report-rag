"""Bounded question execution; rule plans are not LLM-generated answers."""
from __future__ import annotations

import os
import re


def answer_question(question, *, as_of, report_path=None, report_metadata=None,
                    report_index=None, market="apple", planner="rules", a_share_selection=None):
    """Plan first, then execute only the explicitly supported verified PDF workflow.

    Recognizing a company/period is not a claim that its data exists. No caller-
    supplied plan, generated SQL or generated code enters the financial engine.
    Backend failures are intentionally reduced to a stable public refusal.
    """
    from financial_report_rag.a_share import COMPANIES, answer_plan, parse_a_share_query
    from financial_report_rag.query import parse_query

    if market not in {'apple', 'a-share'} or planner not in {'rules', 'local-model'}:
        return {'status': 'unsupported', 'code': 'unsupported_query'}
    rule = (parse_a_share_query(question, as_of=as_of) if market == 'a-share'
            else parse_query(question, as_of=as_of))
    plan = rule
    provenance = {'planner': 'offline-a-share-rules-v1' if market == 'a-share'
                  else 'offline-rules-v1'}
    if planner == 'local-model':
        # Experimental model confirmation cannot broaden executable rule scope.
        if rule['status'] != 'ready' or rule.get('code') in {
                'unsafe_input', 'multiple_companies', 'multiple_years', 'multiple_metrics',
                'comparison', 'invalid_as_of'}:
            return {**rule, **provenance}
        if not isinstance(question, str) or re.search(r'不要|不是|\bnot\b', question.lower()):
            return {'status': 'unsupported', 'code': 'unsupported_query', **provenance}
        years = re.findall(r'(?:fy\s*|fiscal\s+year\s+)(20\d{2})|(20\d{2})\s*财年',
                           question.lower())
        if len({a or b for a, b in years}) != 1:
            return {'status': 'clarify', 'code': 'missing_year', **provenance}
        if re.search(r'EBITDA|ROE|毛利率|现金流|预测|forecast', question, re.IGNORECASE):
            return {'status': 'unsupported', 'code': 'unsupported_metric', **provenance}
        from financial_report_rag.local_model import plan_with_local_model
        catalog = COMPANIES if market == 'a-share' else {
            'Apple Inc.': ['Apple', 'AAPL', '苹果'],
            'Microsoft Corporation': ['Microsoft', 'MSFT', '微软']}
        explicit_companies = [name for name, aliases in catalog.items()
                              if any(alias.lower() in question.lower()
                                     for alias in [name, *aliases])]
        if len(explicit_companies) != 1:
            return {'status': 'clarify', 'code': 'missing_company', **provenance}
        plan = plan_with_local_model(
            question, as_of=as_of, base_url=os.environ.get('LOCAL_MODEL_BASE_URL',
                                                          'http://127.0.0.1:18745'),
            model=os.environ.get('LOCAL_MODEL_NAME', 'qwen2.5-0.5b-local'), companies=catalog)
        provenance = {'planner': 'experimental-local-model',
                      'model_run': {k: plan[k] for k in ('model', 'usage', 'latency_ms') if k in plan}}
        if plan['status'] == 'ready':
            explicit_year = int(years[0][0] or years[0][1])
            fields = ('company', 'year', 'metric', 'operation')
            if (plan.get('as_of') != as_of or plan.get('year') != explicit_year
                    or plan.get('company') != explicit_companies[0]
                    or rule['status'] == 'ready'
                    and any(plan.get(key) != rule.get(key) for key in fields)):
                return {'status': 'refused', 'code': 'model_plan_conflict', **provenance}
    if plan['status'] != 'ready':
        return {**plan, **provenance}
    if market == 'a-share':
        if a_share_selection is not None:
            from financial_report_rag.a_share_catalog import PROFILES
            if not isinstance(a_share_selection, (tuple, list)) or len(a_share_selection) != 2:
                return {'status': 'unsupported', 'code': 'selected_report_mismatch', **provenance}
            profile = PROFILES.get(f'{a_share_selection[0]}-{a_share_selection[1]}')
            if not profile or profile['company'] != plan['company'] or profile['year'] != plan['year']:
                return {'status': 'unsupported', 'code': 'selected_report_mismatch', **provenance}
        try:
            return {**answer_plan({**plan, **provenance}), **provenance}
        except FileNotFoundError:
            return {'status': 'needs_report', 'code': 'needs_report', **provenance}
        except Exception:  # noqa: BLE001 -- public boundary hides paths/transport errors.
            return {'status': 'refused', 'code': 'evidence_unavailable', **provenance}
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
