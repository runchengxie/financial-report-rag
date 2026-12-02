"""Narrow Apple statement parser; real evidence only, no generated SQL or code."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import tempfile
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import TypedDict, cast

from langgraph.graph import END, START, StateGraph
from pypdf import PdfReader

from financial_report_rag.reports import CATALOG, search_reports


def parse_operations(text):
    """Parse only the bounded, explicitly labelled consolidated operations table."""
    start = 'CONSOLIDATED STATEMENTS OF OPERATIONS'
    end = 'Earnings per share:'
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError('Ambiguous statement boundaries')
    table = text.split(start)[1].split(end)[0]
    if '(In millions, except number of shares' not in table or 'Years ended' not in table:
        raise ValueError('Missing units or annual header')
    header, body = table.split('Net sales:', 1)
    years = re.findall(r'^\s*(20\d{2})\s*$', header, re.MULTILINE)
    if len(years) != 3 or len(set(years)) != 3:
        raise ValueError('Ambiguous year columns')
    facts = []
    for metric, label in [('revenue', 'Total net sales'), ('net_income', 'Net income')]:
        rows = [line for line in body.splitlines() if line.strip().startswith(label)]
        if len(rows) != 1:
            raise ValueError('Missing or duplicate metric row')
        row = rows[0]
        values = row.strip()[len(label):].replace('$', '').split()
        if len(values) != len(years) or any(not re.fullmatch(r'\d{1,3}(?:,\d{3})*', v) for v in values):
            raise ValueError('Malformed amount columns')
        for year, value in zip(years, values, strict=True):
            facts.append({'metric': metric, 'year': int(year), 'value': value.replace(',', ''),
                          'quote': text[text.index(start):text.index(end)]})
    return facts


def ingest_facts(path, metadata):
    """Verify pinned provenance and PDF hash; create a fresh, separate real-facts DB."""
    path = Path(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if metadata.get('sha256') != digest:
        raise ValueError('Source checksum mismatch')
    if any(metadata.get(k) != v for k, v in CATALOG['apple-2024'].items()
           if k != 'publication_date_provenance'):
        raise ValueError('Unsupported source provenance')
    text = PdfReader(path).pages[31].extract_text() or ''
    facts = parse_operations(text)
    root = Path(os.environ.get('DATA_ROOT', Path.home() / '.local/share')) / 'financial-report-rag' / 'real-facts'
    root.mkdir(parents=True, exist_ok=True)
    db = Path(tempfile.mkdtemp(prefix='apple-', dir=root)) / 'facts.sqlite'
    with sqlite3.connect(db) as con:
        con.execute('CREATE TABLE facts (metric TEXT, year INTEGER, value TEXT, evidence TEXT, PRIMARY KEY(metric,year))')
        for fact in facts:
            evidence = {**metadata,
                        'publication_date_provenance': CATALOG['apple-2024']['publication_date_provenance'],
                        'sha256': digest, 'pdf_page': 32, 'quote': fact['quote'],
                        'source_path': str(path.resolve()), 'fiscal_period': f"FY{fact['year']}",
                        'report_fiscal_period': metadata['fiscal_period'],
                        'basis': 'Comparative as presented in FY2024 report; not original-year publication'}
            con.execute('INSERT INTO facts VALUES (?,?,?,?)',
                        (fact['metric'], fact['year'], fact['value'], json.dumps(evidence)))
    return db


def lookup(db, metric, year, as_of):
    date.fromisoformat(as_of)
    if metric not in {'revenue', 'net_income'}:
        raise ValueError('Unsupported metric')
    with sqlite3.connect(Path(db).resolve().as_uri() + '?mode=ro', uri=True) as con:
        rows = con.execute('SELECT value,evidence FROM facts WHERE metric=? AND year=?', (metric, year)).fetchall()
    if len(rows) != 1:
        raise ValueError('No unique fact')
    value, raw = rows[0]
    evidence = json.loads(raw)
    if evidence['published'] > as_of:
        raise ValueError('Source published after cutoff')
    if hashlib.sha256(Path(evidence['source_path']).read_bytes()).hexdigest() != evidence['sha256']:
        raise ValueError('Source integrity failure')
    expected = {**CATALOG['apple-2024'], 'fiscal_period': f'FY{year}',
                'report_fiscal_period': 'FY2024', 'pdf_page': 32}
    if any(evidence.get(k) != v for k, v in expected.items()):
        raise ValueError('Source metadata integrity failure')
    text = PdfReader(evidence['source_path']).pages[31].extract_text() or ''
    matches = [f for f in parse_operations(text) if f['metric'] == metric and f['year'] == year]
    if len(matches) != 1 or matches[0]['value'] != value or matches[0]['quote'] != evidence.get('quote'):
        raise ValueError('Stored fact does not match source statement')
    return Decimal(value), evidence


class FactState(TypedDict, total=False):
    metric: str
    year: int
    as_of: str
    operation: str
    hits: list
    answer: dict


def build_facts_graph(db, index):
    """Explicit search → parameterized lookup → allowlisted Decimal calculation."""
    def search(state):
        if state['operation'] not in {'value', 'growth'}:
            raise ValueError('Unsupported operation')
        return {'hits': search_reports(index, 'consolidated statements operations ' + state['metric'],
                                       as_of=state['as_of'], top_k=10)}

    def calculate(state):
        value, evidence = lookup(db, state['metric'], state['year'], state['as_of'])
        if not any(h['sha256'] == evidence['sha256'] and h['pdf_page'] == 32 for h in state['hits']):
            raise ValueError('No matching retrieved statement evidence')
        citations = [evidence]
        if state['operation'] == 'growth':
            previous, prior_evidence = lookup(db, state['metric'], state['year'] - 1, state['as_of'])
            if not value.is_finite() or not previous.is_finite() or previous <= 0:
                raise ValueError('Nonfinite value or non-positive growth base')
            value = (value - previous) / previous * Decimal(100)
            citations.append(prior_evidence)
        return {'answer': {'value': str(value), 'unit': 'percent' if state['operation'] == 'growth' else 'USD million',
                           'metric': state['metric'], 'year': state['year'], 'citations': citations}}

    # LangGraph 1.2.24 accepts this TypedDict schema at runtime. ty 1.0.0
    # rejects its StateLike bound, which models class key metadata as instance
    # attributes. Narrow only this third-party constructor typing boundary.
    # Keep the actual schema class and StateGraph runtime call unchanged.
    graph_factory = cast(Callable[[type[FactState]], StateGraph], StateGraph)
    graph = graph_factory(FactState)
    graph.add_node('search', search)
    graph.add_node('calculate', calculate)
    graph.add_edge(START, 'search')
    graph.add_edge('search', 'calculate')
    graph.add_edge('calculate', END)
    return graph.compile()
