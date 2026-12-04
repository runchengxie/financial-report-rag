"""Pinned Chinese annual-summary facts; no arbitrary PDF or model calculations."""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

from financial_report_rag.a_share_catalog import PROFILES

COMPANIES = {'贵州茅台': ['茅台', '600519'], '美的集团': ['美的', '000333'],
             '宁德时代': ['宁德', '300750']}
METRICS = {'revenue': '营业收入', 'attributable_net_income': '归母净利润',
           'adjusted_attributable_net_income': '扣非归母净利润'}
_AMOUNT = re.compile(r'(?<![\d,])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?(?![\d,])')


def parse_summary(text, *, year, source_unit, prior_column, requested_metrics=None):
    """Parse only an explicitly profiled annual accounting-summary table.

    Layout columns may include both before/after restatement. The pinned profile
    selects the prior as-presented column; no generic table/period inference.
    The default requires every metric. An explicit subset lets the annual brief
    isolate a failed metric while preserving unrelated, uniquely parsed rows.
    """
    required = set(METRICS) if requested_metrics is None else set(requested_metrics)
    if not required or not required <= set(METRICS):
        raise ValueError('Unsupported requested metrics')
    compact = re.sub(r'\s+', '', text)
    if ('主要会计数据' not in compact or f'{year}年' not in compact
            or f'{year - 1}年' not in compact or source_unit not in {'元', '千元', '万元'}
            or type(prior_column) is not int or prior_column not in {1, 2}):
        raise ValueError('Unsupported summary headers or unit')
    scales = {'元': Decimal(1), '千元': Decimal(1000), '万元': Decimal(10000)}
    # Annual summary ends before per-share/quarterly/asset narrative tables.
    text = re.split(r'基本每股收益|[（(]二[）)]\s*主要财务指标|分季度主要财务指标', text, maxsplit=1)[0]
    lines = text.splitlines()
    numeric = [(i, list(_AMOUNT.finditer(line))) for i, line in enumerate(lines)
               if _AMOUNT.search(line)]
    result = {}
    for pos, (i, amounts) in enumerate(numeric):
        if len(amounts) <= prior_column:
            continue
        before = numeric[pos - 1][0] + 1 if pos else 0
        after = numeric[pos + 1][0] if pos + 1 < len(numeric) else len(lines)
        prefix = lines[before:i] + [lines[i][:amounts[0].start()]]
        starts = [j for j, value in enumerate(prefix)
                  if re.match(r'\s*(营业收入|归属于上市公|经营活动|基本每股)', value)]
        if not starts:
            continue
        label = ''.join(prefix[starts[-1]:])
        quote_start = before + starts[-1]
        quote_end = i + 1
        for j in range(i + 1, after):
            if re.match(r'\s*(营业收入|归属于上市公|经营活动|基本每股)', lines[j]):
                break
            label += lines[j]
            quote_end = j + 1
        label = re.sub(r'\s+', '', label)
        if label.startswith('营业收入'):
            metric = 'revenue'
        elif '归属于上市公司股东的' in label and '净利润' in label:
            metric = ('adjusted_attributable_net_income' if '扣除非经常性损益' in label
                      else 'attributable_net_income')
        else:
            continue
        if metric not in required:
            continue
        if (source_unit == '元' and '单位：元' not in compact
                or source_unit != '元' and f'（{source_unit}）' not in label
                and f'({source_unit})' not in label):
            raise ValueError('Financial row unit not established')
        if metric in result:
            raise ValueError('Duplicate summary metric')
        values = [Decimal(a.group().replace(',', '')) for a in amounts]
        result[metric] = {'current': values[0] * scales[source_unit],
                          'previous': values[prior_column] * scales[source_unit],
                          'source_current': str(values[0]),
                          'source_previous': str(values[prior_column]),
                          'source_unit': source_unit,
                          'quote': '\n'.join(lines[quote_start:quote_end]).strip()}
    if set(result) != required:
        raise ValueError('Missing unique summary metrics')
    return result


def parse_a_share_query(question, *, as_of):
    from financial_report_rag.query import parse_query

    if not isinstance(question, str) or len(question) > 1000:
        return {'status': 'unsupported', 'code': 'unsupported_query'}
    text = question
    dates = re.findall(r'截至([0-9]{4}-[0-9]{2}-[0-9]{2})', text)
    if any(value != as_of for value in dates):
        return {'status': 'clarify', 'code': 'cutoff_conflict'}
    text = re.sub(r'截至[0-9]{4}-[0-9]{2}-[0-9]{2}[，,]?', '', text)
    parts = re.split(r'[？?]', text, maxsplit=1)
    if len(parts) == 2 and parts[1].strip():
        tail = re.sub(r'\s+', '', parts[1]).rstrip('。.')
        source_only = re.fullmatch(r'请(?:仅)?使用该财年年报主要会计数据表', tail)
        growth_basis = re.fullmatch(
            r'请用同一份(20[0-9]{2})财年年报主要会计数据表中的当期与上年比较金额计算，'
            r'若有调整前后列则用调整后列，不要直接抄表内四舍五入的增幅', tail)
        ask_year = tail == '请先确认我需要的财年'
        if not (source_only or growth_basis or ask_year):
            return {'status': 'unsupported', 'code': 'unsupported_query'}
        if growth_basis and not re.search(r'同比|增长率|growth', parts[0], re.IGNORECASE):
            return {'status': 'unsupported', 'code': 'unsupported_query'}
        if ask_year and re.search(r'20[0-9]{2}财年|fy\s*20[0-9]{2}', parts[0], re.IGNORECASE):
            return {'status': 'clarify', 'code': 'missing_year'}
        refs = re.findall(r'(20[0-9]{2})财年', text)
        if len(set(refs)) > 1:
            return {'status': 'unsupported', 'code': 'multiple_years'}
        text = parts[0]
    text = re.sub(r'请根据|给出|年度报告|年报|主要会计数据表|人民币元|人民币|[（）()]', '', text)
    refs = re.findall(r'(20[0-9]{2})财年', text)
    if len(refs) > 1 and len(set(refs)) == 1:
        first = True
        def reference(match):
            nonlocal first
            if first:
                first = False
                return match[0]
            return ''
        text = re.sub(r'20[0-9]{2}财年', reference, text)
    matches = []
    for company, aliases in COMPANIES.items():
        if any(alias in text for alias in [company, *aliases]):
            matches.append(company)
    if len(matches) != 1:
        return {'status': 'unsupported', 'code': 'multiple_companies' if matches
                else 'unsupported_corpus'}
    company = matches[0]
    for alias in sorted([company, *COMPANIES[company]], key=len, reverse=True):
        text = text.replace(alias, 'Apple')
    metric = None
    for phrase in ['归属于上市公司股东的扣除非经常性损益的净利润', '扣非归母净利润']:
        if phrase in text:
            text = text.replace(phrase, 'net income')
            metric = 'adjusted_attributable_net_income'
    for phrase in ['归属于上市公司股东的净利润', '归母净利润']:
        if phrase in text:
            text = text.replace(phrase, 'net income')
            if metric is not None:
                return {'status': 'unsupported', 'code': 'multiple_metrics'}
            metric = 'attributable_net_income'
    if '净利润' in text:
        return {'status': 'clarify', 'code': 'ambiguous_profit'}
    plan = parse_query(text, as_of=as_of)
    if plan['status'] == 'ready':
        if plan['metric'] == 'net_income' and metric is None:
            return {'status': 'clarify', 'code': 'ambiguous_profit'}
        plan.update(company=company, metric=metric or plan['metric'])
        plan['search_query'] = METRICS[plan['metric']]
    return plan


def corpus_root():
    from financial_report_rag import data_dir
    return Path(os.environ.get('CNINFO_CORPUS_ROOT', data_dir() / 'cninfo'))


def load_report(stock_code, year, *, root=None, acquire=True):
    """Reuse one pinned report or acquire its explicit catalog revision."""
    from financial_report_rag.cninfo import acquire_report

    profile = PROFILES.get(f'{stock_code}-{year}')
    if profile is None:
        raise ValueError('Unsupported pinned annual report')
    root = Path(root) if root is not None else corpus_root()
    root.mkdir(parents=True, exist_ok=True)
    candidates = []
    for manifest in sorted(root.glob('*/manifest.json')):
        meta = json.loads(manifest.read_text())
        if meta.get('source_identity') != profile['source_identity']:
            continue
        path = manifest.parent / 'report.pdf'
        verify_report(path, meta, profile)
        candidates.append((path, meta))
    if candidates:
        return candidates[0]
    if not acquire:
        raise FileNotFoundError('Load the selected annual report first')
    path, metadata = acquire_report(profile, root=root)
    verify_report(path, metadata, profile)
    return path, metadata


def verify_report(path, metadata, profile):
    required = ['company', 'stock_code', 'year', 'fiscal_period', 'published', 'source_identity',
                'source_url', 'sha256', 'currency', 'unit', 'kind', 'announcement_id', 'org_id']
    if any(metadata.get(key) != profile[key] for key in required):
        raise ValueError('Unrecognized report provenance')
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != profile['sha256']:
        raise ValueError('Report checksum differs from pinned disclosure')


def answer_plan(plan, *, root=None):
    """Execute validated slots using source-verified, as-presented annual facts."""
    from pypdf import PdfReader

    from financial_report_rag.library import load_or_index
    from financial_report_rag.reports import search_reports

    if plan.get('status') != 'ready':
        return plan
    profiles = [p for p in PROFILES.values()
                if p['company'] == plan.get('company') and p['year'] == plan.get('year')]
    if (len(profiles) != 1 or plan.get('metric') not in METRICS
            or plan.get('operation') not in {'value', 'growth'}):
        return {'status': 'unsupported', 'code': 'unsupported_corpus'}
    profile = profiles[0]
    cutoff = date.fromisoformat(plan['as_of'])
    if date.fromisoformat(profile['published']) > cutoff:
        return {'status': 'refused', 'code': 'evidence_unavailable'}
    path, metadata = load_report(profile['stock_code'], profile['year'], root=root, acquire=False)
    text = PdfReader(path).pages[profile['pdf_page'] - 1].extract_text(extraction_mode='layout') or ''
    rows = parse_summary(text, year=profile['year'], source_unit=profile['source_unit'],
                         prior_column=profile['prior_column'])
    index_metadata = {**metadata, 'usage': metadata.get('usage', profile['usage'])}
    index = load_or_index(path, index_metadata)
    hits = search_reports(index, METRICS[plan['metric']], as_of=plan['as_of'],
                          company=profile['company'], fiscal_period=profile['fiscal_period'],
                          top_k=50)
    if not any(h['pdf_page'] == profile['pdf_page'] for h in hits):
        raise ValueError('No retrieved summary evidence')
    row = rows[plan['metric']]
    citations = []
    for offset, key in [(0, 'current'), (1, 'previous')]:
        if offset and plan['operation'] != 'growth':
            break
        citations.append({**metadata, 'pdf_page': profile['pdf_page'], 'quote': row['quote'],
                          'unit': 'CNY', 'display_amount': str(row[key]),
                          'fiscal_period': f"FY{profile['year'] - offset}",
                          'basis': 'Comparative as presented in the selected annual report',
                          'source_unit': row['source_unit'], 'report_fiscal_period': profile['fiscal_period']})
    value = row['current']
    if plan['operation'] == 'growth':
        if row['previous'] <= 0:
            return {'status': 'refused', 'code': 'nonpositive_base'}
        value = (value - row['previous']) / row['previous'] * Decimal(100)
    return {'status': 'answered', 'planner': plan.get('planner', 'offline-a-share-rules-v1'),
            'answer': {'value': str(value), 'unit': 'percent' if plan['operation'] == 'growth' else 'CNY',
                       'metric': plan['metric'], 'year': profile['year'], 'citations': citations},
            'plan': plan, 'source_kind': 'pinned-cninfo-annual-summary'}
