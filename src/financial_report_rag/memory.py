"""Bounded session intent persisted by a SQLite LangGraph checkpointer.

No answers, documents or evidence are reused. Every resolved turn executes the
existing engine with the caller's current cutoff and evidence arguments.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from pathlib import Path
from threading import RLock
from typing import TypedDict, cast

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from financial_report_rag.assistant import answer_question


class _State(TypedDict, total=False):
    context: dict


def _parser(market):
    from financial_report_rag.a_share import parse_a_share_query
    from financial_report_rag.query import parse_query
    return parse_a_share_query if market == 'a-share' else parse_query


def _render(context, market):
    from financial_report_rag.a_share import METRICS
    metrics = METRICS if market == 'a-share' else {'revenue': '营业收入', 'net_income': '净利润'}
    return (f"{context['company']} {context['year']}财年 {metrics[context['metric']]}"
            + (' 同比增长' if context['operation'] == 'growth' else ''))


def _resolve(question, context, market, as_of):
    parse = _parser(market)
    direct = parse(question, as_of=as_of)
    if direct['status'] == 'ready' or direct.get('code') == 'invalid_as_of':
        return direct
    if not isinstance(question, str) or not question or len(question) > 1000:
        return direct
    # Entire utterance must match a slot-token sequence plus optional terminal
    # question marker. Never discard unknown language to salvage an intent.
    from financial_report_rag.a_share import COMPANIES, METRICS
    companies = ({alias: company for company, aliases in COMPANIES.items()
                  for alias in [company, *aliases]} if market == 'a-share' else
                 {'Apple': 'Apple Inc.', '苹果': 'Apple Inc.', 'AAPL': 'Apple Inc.',
                  'Microsoft': 'Microsoft Corporation', '微软': 'Microsoft Corporation',
                  'MSFT': 'Microsoft Corporation'})
    metrics = ({v: k for k, v in METRICS.items()} if market == 'a-share' else
               {'营业收入': 'revenue', '收入': 'revenue', '净利润': 'net_income',
                'revenue': 'revenue', 'net income': 'net_income'})
    if market == 'a-share':
        metrics.update({phrase: 'ambiguous_profit'
                        for phrase in ('净利润', '净利', 'net income', 'net_income')})
    tokens = {**{k: ('company', v) for k, v in companies.items()},
              **{k: ('metric', v) for k, v in metrics.items()},
              '同比': ('operation', 'growth'), '同比增长': ('operation', 'growth'),
              '同比增长率': ('operation', 'growth'), '金额': ('operation', 'value')}
    pattern = '|'.join(re.escape(t) for t in sorted(tokens, key=len, reverse=True))
    text = re.sub(r'(?:呢|是多少)?[？?]?$', '', question.strip()).strip()
    updates = {}
    while text:
        year = re.match(r'(?:FY\s*(19\d{2}|20\d{2})|(19\d{2}|20\d{2})财年)', text, re.IGNORECASE)
        match = re.match(pattern, text)
        if year:
            key, value, end = 'year', int(year[1] or year[2]), year.end()
        elif match:
            key, value = tokens[match[0]]
            end = match.end()
        else:
            return direct
        if key in updates:
            return direct
        updates[key] = value
        text = text[end:].lstrip()
    if not updates:
        return direct
    if updates.get('metric') == 'ambiguous_profit':
        return {'status': 'clarify', 'code': 'ambiguous_profit'}
    merged = {**context, **updates}
    merged.setdefault('operation', 'value')
    if not all(k in merged for k in ('company', 'year', 'metric')):
        return {'status': 'clarify', 'code': 'missing_context'}
    return parse(_render(merged, market), as_of=as_of)


class MemoryAssistant:
    """Persistent bounded slots, isolated by the exact user/session/market tuple.

    Serialize calls sharing a database externally across processes. This instance
    serializes its own calls. Store the private checkpoint file outside Git.
    """

    def __init__(self, db_path, answer_fn=answer_question):
        self.db_path = str(Path(db_path))
        self.answer_fn = answer_fn
        self._lock = RLock()

    def ask(self, question, *, user_id, session_id, as_of, market='a-share',
            reset=False, **answer_kwargs):
        if any(not isinstance(v, str) or not v for v in (user_id, session_id)):
            raise ValueError('user_id and session_id must be nonempty strings')
        if market not in {'apple', 'a-share'}:
            return {'status': 'unsupported', 'code': 'unsupported_query'}
        identity = json.dumps([user_id, session_id, market], ensure_ascii=False)
        config: RunnableConfig = {'configurable': {'thread_id': hashlib.sha256(identity.encode()).hexdigest()}}
        with self._lock, SqliteSaver.from_conn_string(self.db_path) as saver:
            # Match the existing facts graph: ty cannot infer LangGraph's
            # TypedDictLike bound, though this schema is supported at runtime.
            graph_factory = cast(Callable[[type[_State]], StateGraph], StateGraph)
            workflow = graph_factory(_State)
            result = {}
            def turn(state):
                context = {} if reset else state.get('context', {})
                plan = _resolve(question, context, market, as_of)
                if plan['status'] == 'ready':
                    context = {k: plan[k] for k in ('company', 'year', 'metric', 'operation')}
                    result.update(self.answer_fn(_render(context, market), as_of=as_of,
                                               market=market, **answer_kwargs))
                else:
                    result.update(plan)
                result['memory'] = {'context': context.copy(), 'reset': reset}
                return {'context': context}
            workflow.add_node('resolve_and_answer', turn)
            workflow.add_edge(START, 'resolve_and_answer')
            workflow.add_edge('resolve_and_answer', END)
            graph = workflow.compile(checkpointer=saver)
            graph.invoke({}, config=config)
            return result
