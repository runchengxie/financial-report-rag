"""Deterministic, synthetic-only evidence workflow; no models or embeddings."""
import argparse
import json
import os
import sqlite3
from collections.abc import Callable
from datetime import date
from decimal import Decimal, DecimalException
from pathlib import Path
from typing import TypedDict, cast

from langgraph.graph import END, START, StateGraph
from llama_index.core.retrievers import BaseRetriever
from llama_index.core.schema import NodeWithScore, QueryBundle, TextNode


class Refusal(ValueError):
    """Unsupported or insufficient evidence."""


def data_dir():
    return Path(os.environ.get('DATA_ROOT', Path.home() / '.local/share')) / 'financial-report-rag'


def bootstrap(root: Path):
    """Create explicitly fictional fixtures once, outside the source checkout."""
    root.mkdir(parents=True, exist_ok=True)
    db = root / 'synthetic.sqlite3'
    with sqlite3.connect(db) as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS facts (company TEXT, year INTEGER, '
                     'published TEXT, metric TEXT, value TEXT, currency TEXT, unit TEXT, '
                     'source TEXT, PRIMARY KEY(company,year,metric))')
        for year, value, published in [(2023, '100', '2024-03-01'),
                                        (2024, '125', '2025-03-01')]:
            source = f'fictional-orbit-{year}.txt'
            text = (f'SYNTHETIC FICTIONAL Orbit Widgets annual report. Fiscal year {year}. '
                    f'Published {published}. Revenue {value} USD million. Source {source}.')
            try:
                with (root / source).open('x', encoding='utf-8') as report:
                    report.write(text)
            except FileExistsError:
                pass  # Preserve existing evidence, including evidence that must be refused.
            conn.execute('INSERT OR IGNORE INTO facts VALUES (?,?,?,?,?,?,?,?)',
                         ('Orbit Widgets', year, published, 'revenue', value,
                          'USD', 'million', source))
    return db


class KeywordRetriever(BaseRetriever):
    def __init__(self, nodes):
        super().__init__()
        self.nodes = nodes

    def _retrieve(self, query_bundle: QueryBundle):
        words = set(query_bundle.query_str.lower().split())
        results = []
        for node in self.nodes:
            score = len(words & set(node.text.lower().split()))
            if score:
                results.append(NodeWithScore(node=node, score=float(score)))
        return sorted(results, key=lambda item: -item.get_score(raise_error=True))


def lookup(db, company, year, cutoff):
    date.fromisoformat(cutoff)
    with sqlite3.connect(Path(db).resolve().as_uri() + '?mode=ro', uri=True) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA query_only=ON')
        rows = conn.execute('SELECT * FROM facts WHERE company=? AND year=? '
                            'AND metric=? AND published<=?',
                            (company, year, 'revenue', cutoff)).fetchall()
    if len(rows) != 1:
        raise Refusal(f'Missing unique revenue evidence for fiscal year {year} at cutoff {cutoff}')
    return dict(rows[0])


def growth(facts):
    previous, current = facts
    if (previous['currency'], previous['unit']) != (current['currency'], current['unit']):
        raise Refusal('Currency or unit mismatch')
    base, value = Decimal(previous['value']), Decimal(current['value'])
    if not base.is_finite() or not value.is_finite() or base <= 0:
        raise Refusal('Non-finite value or non-positive base')
    return (value - base) / base * Decimal(100)


class State(TypedDict, total=False):
    company: str
    year: int
    as_of: str
    operation: str
    facts: list
    evidence: list
    answer: str
    error: str
    trace: list


def build_graph(db: Path):
    def retrieve(state):
        try:
            cutoff = date.fromisoformat(state['as_of']).isoformat()
            if state['operation'] not in ('revenue', 'growth'):
                raise Refusal('Unsupported operation')
            years = ([state['year'] - 1, state['year']] if state['operation'] == 'growth'
                     else [state['year']])
            facts = [lookup(db, state['company'], y, cutoff) for y in years]
            nodes = []
            for fact in facts:
                text = (db.parent / fact['source']).read_text(encoding='utf-8')
                expected = (f"SYNTHETIC FICTIONAL {fact['company']} annual report. "
                            f"Fiscal year {fact['year']}. Published {fact['published']}. "
                            f"Revenue {fact['value']} {fact['currency']} {fact['unit']}. "
                            f"Source {fact['source']}.")
                if text != expected or not Decimal(fact['value']).is_finite():
                    raise Refusal('Report and structured evidence disagree or invalid value')
                nodes.append(TextNode(text=text, id_=fact['source'], metadata=fact))
            hits = KeywordRetriever(nodes).retrieve('revenue')
            if len(hits) != len(facts):
                raise Refusal('Missing report evidence')
            return {'facts': facts, 'evidence': [h.node.get_content() for h in hits],
                    'trace': ['retrieve', 'parameterized_lookup']}
        except (ValueError, OSError, DecimalException) as exc:
            return {'error': str(exc), 'trace': ['retrieve', 'parameterized_lookup']}

    def calculate(state):
        try:
            facts = state['facts']
            result = (f"{growth(facts):.2f}% revenue growth" if state['operation'] == 'growth'
                      else f"{Decimal(facts[0]['value'])} {facts[0]['currency']} "
                           f"{facts[0]['unit']} revenue")
            citations = '; '.join(f"[{f['source']}; FY{f['year']}; published {f['published']}; "
                                  f"{f['value']} {f['currency']} {f['unit']}]" for f in facts)
            return {'answer': f'SYNTHETIC FICTIONAL {state["company"]}: {result}. {citations}',
                    'trace': state['trace'] + ['calculate', 'answer']}
        except (ValueError, DecimalException) as exc:
            return {'error': str(exc)}

    def refuse(state):
        return {'answer': 'REFUSED: ' + state['error'],
                'trace': state.get('trace', []) + ['refuse']}

    # LangGraph 1.2.24 accepts this TypedDict schema at runtime. ty 1.0.0
    # rejects its StateLike bound, which models class key metadata as instance
    # attributes. Narrow only this third-party constructor typing boundary.
    # Keep the actual schema class and StateGraph runtime call unchanged.
    graph_factory = cast(Callable[[type[State]], StateGraph], StateGraph)
    graph = graph_factory(State)
    graph.add_node('retrieve', retrieve)
    graph.add_node('calculate', calculate)
    graph.add_node('refuse', refuse)
    graph.add_edge(START, 'retrieve')
    graph.add_conditional_edges('retrieve', lambda s: 'refuse' if s.get('error') else 'calculate')
    graph.add_conditional_edges('calculate', lambda s: 'refuse' if s.get('error') else END)
    graph.add_edge('refuse', END)
    return graph.compile()


def main():
    parser = argparse.ArgumentParser(description='Offline SYNTHETIC fictional evidence only')
    parser.add_argument('operation', choices=['demo', 'revenue', 'growth'])
    parser.add_argument('--company', default='Orbit Widgets')
    parser.add_argument('--year', type=int, default=2024)
    parser.add_argument('--as-of', default='2025-03-01')
    args = parser.parse_args()
    db = bootstrap(data_dir())
    result = build_graph(db).invoke({'company': args.company, 'year': args.year,
                                    'as_of': args.as_of,
                                    'operation': 'growth' if args.operation == 'demo'
                                    else args.operation})
    print(json.dumps(result, indent=2))
    return 2 if result.get('error') else 0
