"""Bounded annual comparisons; facts and formulas never originate from a model.

The public builder reads pinned PDFs. ``compose_annual_brief`` is the internal
pure composition boundary for verified snapshots, not a JSON ingestion endpoint.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
from datetime import UTC, date, datetime
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from pypdf import PdfReader

from financial_report_rag.a_share import METRICS, load_report, parse_summary
from financial_report_rag.a_share_catalog import PROFILES

SCHEMA_VERSION = 'annual-brief.v1'
SCALES = {'元': Decimal(1), '千元': Decimal(1000), '万元': Decimal(10000)}
LIMITATIONS = ['bounded_annual_metrics', 'no_causal_evidence', 'no_market_consensus',
               'no_transcript']
QUESTIONS = ['check_growth_drivers', 'check_profit_quality', 'check_comparability_disclosures']
SOURCE_FIELDS = ('source_id', 'title', 'published', 'sha256', 'pdf_page', 'source_url',
                 'report_fiscal_period', 'retrieved_at', 'evidence_label')


def _date(value: str) -> date:
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError('Use an ISO calendar date')
    return parsed


def _number(value: Any) -> Decimal:
    if not isinstance(value, str) or not re.fullmatch(r'-?\d{1,30}(?:\.\d{1,12})?', value):
        raise ValueError('Unsupported financial amount')
    return Decimal(value)


def _check(code, status, metric=None, source_ids=()):
    return {'code': code, 'status': status, 'metric': metric, 'source_ids': list(source_ids)}


def _empty(company, stock_code, year, as_of):
    return {'schema_version': SCHEMA_VERSION, 'company': company, 'stock_code': stock_code,
            'current_period': f'FY{year}', 'previous_period': f'FY{year-1}', 'as_of': as_of,
            'status': 'blocked', 'metrics': [], 'checks': [], 'sources': [],
            'limitations': list(LIMITATIONS), 'questions': list(QUESTIONS)}


def _blocked(result, code):
    return {**result, 'status': 'blocked', 'metrics': [], 'sources': [],
            'checks': [_check(code, 'failed')]}


def _source(snapshot):
    source = {key: snapshot['source'][key] for key in SOURCE_FIELDS}
    url = urlsplit(source['source_url'])
    if (not re.fullmatch(r'[A-Za-z0-9:_-]{1,200}', source['source_id'])
            or not re.fullmatch(r'[a-f0-9]{64}', source['sha256'])
            or type(source['pdf_page']) is not int or source['pdf_page'] < 1
            or source['report_fiscal_period'] != f"FY{snapshot['year']}"
            or source['evidence_label'] != 'fact_source_reported'
            or url.scheme != 'https' or not url.hostname or url.username or url.password):
        raise ValueError('Invalid source bundle')
    _date(source['published'])
    datetime.fromisoformat(source['retrieved_at'])
    return source


def _fact(fact, *, metric, year, source):
    if (fact['definition'] != metric or fact['period'] != f'FY{year}'
            or fact['period_type'] != 'annual' or fact['currency'] != 'CNY'
            or fact['basis'] != 'annual_as_presented'
            or fact['evidence_label'] != 'fact_source_reported'
            or fact['source_id'] != source['source_id']
            or fact['source_unit'] not in SCALES):
        raise ValueError('Incompatible fact metadata')
    value = _number(fact['value'])
    with localcontext() as ctx:
        ctx.prec = 60
        if _number(fact['source_value']) * SCALES[fact['source_unit']] != value:
            raise ValueError('Source amount and normalized amount differ')
    fields = ('value', 'source_value', 'source_unit', 'currency', 'period', 'period_type',
              'definition', 'source_id', 'evidence_label', 'basis')
    return {key: fact[key] for key in fields}


def _derived(value, unit, formula, sources):
    return {'value': str(value), 'unit': unit, 'formula': formula,
            'source_ids': list(dict.fromkeys(sources)), 'evidence_label': 'derived_calculation'}


def compose_annual_brief(current, original, *, as_of):
    """Reconcile annual snapshots, preserving original and later comparative amounts.

    An unexplained change to a prior-year number fails the affected comparison.
    No numerical difference is treated as proof of a valid restatement bridge.
    """
    result = _empty(current['company'], current['stock_code'], current['year'], as_of)
    try:
        cutoff = _date(as_of)
        current_source = _source(current)
        original_source = _source(original) if original is not None else None
        if original is not None and (
                original['company'] != current['company']
                or original['stock_code'] != current['stock_code']
                or original['year'] != current['year'] - 1
                or original_source is None
                or original_source['source_id'] == current_source['source_id']):
            return _blocked(result, 'invalid_source_bundle')
        sources = [s for s in (current_source, original_source) if s is not None]
        if any(_date(s['published']) > cutoff for s in sources):
            return _blocked(result, 'cutoff_unavailable')
    except (KeyError, ValueError, TypeError, AttributeError):
        return _blocked(result, 'invalid_source_bundle')
    result['sources'] = sources
    result['checks'] = [_check('source_verified', 'passed', source_ids=[s['source_id']])
                        for s in sources]
    usable = 0
    complete = True
    for metric in METRICS:
        row: dict[str, Any] = {'metric': metric, 'current': None, 'previous': None, 'original_previous': None,
               'comparison_status': 'unknown', 'change': None, 'growth_pct': None,
               'growth_reason': None}
        result['metrics'].append(row)
        source_ids = [s['source_id'] for s in sources]
        try:
            entries = current['facts'].get(metric)
            if entries is None:
                row['growth_reason'] = 'metric_missing'
            else:
                for key, year in [('current', current['year']), ('previous', current['year']-1)]:
                    row[key] = _fact(entries[key], metric=metric, year=year,
                                     source=current_source)
                if original is None or original_source is None:
                    row['growth_reason'] = 'original_source_missing'
                elif metric not in original['facts']:
                    row['growth_reason'] = 'metric_missing'
                else:
                    row['original_previous'] = _fact(original['facts'][metric]['current'],
                        metric=metric, year=current['year']-1, source=original_source)
                    prior_fact = row['previous']
                    original_fact = row['original_previous']
                    if prior_fact is None or original_fact is None:
                        raise ValueError('Missing comparison facts')
                    if _number(prior_fact['value']) != _number(original_fact['value']):
                        row['comparison_status'] = 'not_comparable'
                        row['growth_reason'] = 'prior_value_changed'
                    else:
                        row['comparison_status'] = 'comparable'
        except (KeyError, ValueError, TypeError):
            row['comparison_status'] = 'not_comparable'
            row['growth_reason'] = 'fact_metadata_mismatch'
        if row['growth_reason'] is not None:
            complete = False
            result['checks'].append(_check(row['growth_reason'], 'failed', metric, source_ids))
            continue
        result['checks'].append(_check('comparative_tieout', 'passed', metric, source_ids))
        usable += 1
        with localcontext() as ctx:
            ctx.prec = 60
            current_fact, previous_fact = row['current'], row['previous']
            if current_fact is None or previous_fact is None:
                raise ValueError('Missing calculation facts')
            now, previous = _number(current_fact['value']), _number(previous_fact['value'])
            calculation_sources = [current_fact['source_id'], previous_fact['source_id']]
            row['change'] = _derived(now-previous, 'CNY', 'current - previous', calculation_sources)
            if previous <= 0:
                row['growth_reason'] = 'nonpositive_base'
                complete = False
                result['checks'].append(_check('nonpositive_base', 'warning', metric,
                                               calculation_sources))
            else:
                row['growth_pct'] = _derived((now-previous)/previous*Decimal(100), 'percent',
                    '(current - previous) / previous * 100', calculation_sources)
                result['checks'].append(_check('growth_calculated', 'passed', metric,
                                               calculation_sources))
    result['status'] = 'ready' if complete else ('ready_with_caveats' if usable else 'blocked')
    return result


def _snapshot(stock_code, year, *, root=None):
    profile = PROFILES[f'{stock_code}-{year}']
    path, _metadata = load_report(stock_code, year, root=root, acquire=False)
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != profile['sha256']:
        raise ValueError('Source integrity failure')
    text = PdfReader(io.BytesIO(raw)).pages[profile['pdf_page']-1].extract_text(
        extraction_mode='layout') or ''
    rows = {}
    for metric in METRICS:
        try:
            rows.update(parse_summary(text, year=year, source_unit=profile['source_unit'],
                prior_column=profile['prior_column'], requested_metrics={metric}))
        except ValueError:
            # A missing, duplicate or malformed metric is never synthesized.
            # Other uniquely supported rows retain their own readiness checks.
            continue
    source = {'source_id': profile['source_identity'], 'title': profile['title'],
              'published': profile['published'], 'sha256': profile['sha256'],
              'pdf_page': profile['pdf_page'], 'source_url': profile['source_url'],
              'report_fiscal_period': profile['fiscal_period'],
              'retrieved_at': datetime.now(UTC).isoformat(), 'evidence_label': 'fact_source_reported'}
    facts = {}
    for metric, row in rows.items():
        facts[metric] = {}
        for key, period in [('current', year), ('previous', year-1)]:
            facts[metric][key] = {'value': str(row[key]), 'source_value': row[f'source_{key}'],
                'source_unit': row['source_unit'], 'currency': profile['currency'],
                'period': f'FY{period}', 'period_type': 'annual', 'definition': metric,
                'source_id': source['source_id'], 'evidence_label': 'fact_source_reported',
                'basis': 'annual_as_presented'}
    return {'company': profile['company'], 'stock_code': stock_code, 'year': year,
            'source': source, 'facts': facts}


def build_annual_brief(stock_code: str, year: int, *, as_of: str, root: Path | None = None) -> dict:
    """Read existing pinned reports only. Never acquire implicitly or leak errors."""
    valid_year = type(year) is int
    profile = PROFILES.get(f'{stock_code}-{year}') if valid_year else None
    result = _empty(profile['company'] if profile else '', stock_code, year if valid_year else 0, as_of)
    try:
        cutoff = _date(as_of)
    except (ValueError, TypeError):
        return _blocked(result, 'invalid_request')
    if profile is None or f'{stock_code}-{year-1}' not in PROFILES:
        return _blocked(result, 'unsupported_pair')
    if _date(profile['published']) > cutoff:
        return _blocked(result, 'cutoff_unavailable')
    try:
        current = _snapshot(stock_code, year, root=root)
        try:
            original = _snapshot(stock_code, year-1, root=root)
        except FileNotFoundError:
            original = None
        return compose_annual_brief(current, original, as_of=as_of)
    except Exception:  # noqa: BLE001 -- public output must not reveal paths or transport details.
        return _blocked(result, 'source_unavailable')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stock-code', default='600519', choices=['600519', '000333', '300750'])
    parser.add_argument('--year', type=int, default=2024, choices=[2024])
    parser.add_argument('--as-of', required=True)
    parser.add_argument('--corpus-root', type=Path)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--locale', default='en', choices=['en', 'zh-CN'])
    args = parser.parse_args(argv)
    from financial_report_rag.brief_presentation import render_annual_brief

    output = args.output_dir.resolve()
    # Generated briefs contain source-derived data; do not write them into this checkout.
    repo = Path(__file__).resolve().parents[2]
    if output.is_relative_to(repo):
        parser.error('Choose an external output directory under DATA_ROOT')
    output.mkdir(parents=True, exist_ok=True)
    result = build_annual_brief(args.stock_code, args.year, as_of=args.as_of, root=args.corpus_root)
    (output/'annual-brief.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    (output/'annual-brief.html').write_text(render_annual_brief(result, args.locale))
    print(json.dumps({'status': result['status'], 'schema_version': SCHEMA_VERSION}))
    return 2 if result['status'] == 'blocked' else 0


if __name__ == '__main__':
    raise SystemExit(main())
