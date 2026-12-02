"""Deterministic offline intent parser, not a model or financial evidence validator.

Only explicit fiscal years 1900–2099, one company and one metric are accepted.
Growth means year-over-year growth for the selected fiscal year; evidence lookup
must independently establish both periods. No SQL, code, retrieval or execution.
"""
from __future__ import annotations

import re
from datetime import date

COMPANIES = {'Apple Inc.', 'Microsoft Corporation'}
SLOTS = {'company', 'year', 'metric', 'operation'}
_ALIASES = {
    'Apple Inc.': r'(?<![a-z])(?:apple(?: inc\.?)?|aapl)(?![a-z])|苹果(?:公司)?',
    'Microsoft Corporation': r'(?<![a-z])(?:microsoft(?: corporation)?|msft)(?![a-z])|微软(?:公司)?',
}
_METRICS = {
    'revenue': r'(?<![a-z_])(?:revenue|net sales)(?![a-z_])|营业收入|营收|收入',
    'net_income': r'(?<![a-z_])(?:net income|net_income)(?![a-z_])|净利润|净利',
}
_YEAR = r'(?<![a-z0-9])(?:fy\s*|fiscal\s+year\s+)(19\d{2}|20\d{2})(?!\d)|(19\d{2}|20\d{2})\s*财年'
_GROWTH = r'(?<![a-z])(?:year.over.year growth(?: rate)?|yoy growth(?: rate)?|growth(?: rate)?)(?![a-z])|同比增长率|同比增长|增长率|增长'
_FILLER = (
    r"(?<![a-z])(?:what|was|is|the|in|for|of|how|much|did|please|show|me|"
    r"tell|value|amount|and)(?![a-z])|是多少|多少|的|请问|请|查询|查看|为"
)
_MESSAGES = {
    'invalid_as_of': 'Provide a valid caller cutoff date in YYYY-MM-DD format.',
    'unsafe_input': 'Instructions, SQL and code are not supported.',
    'comparison': 'Comparisons are not supported; ask for one fiscal-year value or growth.',
    'multiple_companies': 'Ask about exactly one company: Apple or Microsoft.',
    'multiple_years': 'Ask about exactly one explicit fiscal year.',
    'multiple_metrics': 'Ask about one metric: revenue or net income.',
    'ambiguous_period': 'Use an explicit fiscal year (for example FY2024), without other dates.',
    'unsupported_query': 'Supported intent: Apple/Microsoft, explicit fiscal year, revenue/net income, value/YoY growth.',
    'missing_company': 'Which company: Apple or Microsoft?',
    'missing_year': 'Which fiscal year (for example FY2024)?',
    'missing_metric': 'Which metric: revenue or net income?',
    'invalid_plan': 'Plan must contain only canonical company, integer fiscal year, metric and operation.',
}


def _reject(code: str, status: str = 'unsupported') -> dict:
    return {'status': status, 'code': code, 'message': _MESSAGES[code]}


def _valid_cutoff(value) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _ready(company, year, metric, operation, as_of) -> dict:
    return {'status': 'ready', 'company': company, 'year': year, 'metric': metric,
                'operation': operation, 'as_of': as_of,
                'search_query': f'{company} FY{year} consolidated statements {metric}'}


def validate_plan(payload, *, as_of: str) -> dict:
    """Validate an optional untrusted model plan; never call a provider.

    Exact input schema: company, year, metric, operation. No coercion, aliases,
    lists, extra keys, question text, search text or model-supplied cutoff.
    Absent company/year/metric requests clarification; other schema errors refuse.
    This validates intent scope only, not corpus coverage or financial evidence.
    """
    if not _valid_cutoff(as_of):
        return _reject('invalid_as_of')
    if type(payload) is not dict or any(type(k) is not str for k in payload):
        return _reject('invalid_plan')
    if set(payload) - SLOTS:
        return _reject('invalid_plan')
    allowed = {'company': COMPANIES, 'metric': {'revenue', 'net_income'},
               'operation': {'value', 'growth'}}
    for key, values in allowed.items():
        if key in payload and (type(payload[key]) is not str or payload[key] not in values):
            return _reject('invalid_plan')
    if 'year' in payload and (type(payload['year']) is not int
                              or not 1900 <= payload['year'] <= 2099):
        return _reject('invalid_plan')
    for slot in ('company', 'year', 'metric'):
        if slot not in payload:
            return _reject(f'missing_{slot}', 'clarify')
    if 'operation' not in payload:
        return _reject('invalid_plan')
    return _ready(**payload, as_of=as_of)


def parse_query(question: str, *, as_of: str) -> dict:
    """Parse a bounded bilingual query offline, refusing any unconsumed wording.

    Caller supplies a required ISO cutoff; dates inside the question are refused.
    Canonical company output does not imply that a corpus supports that company.
    """
    if not _valid_cutoff(as_of):
        return _reject('invalid_as_of')
    if not isinstance(question, str) or len(question) > 1000:
        return _reject('unsupported_query')
    text = question.lower().strip()
    if re.search(r'\b(select|insert|update|delete|drop|exec|eval|print|import|ignore|'
                 r'instructions?|system|prompt|override|execute)\b|[;`{}=]|--|/\*|'
                 r'忽略|指令|执行|代码|提示词', text):
        return _reject('unsafe_input')
    if re.search(r'\b(compare|comparison|versus|vs|higher|lower|difference|between)\b|'
                 r'比较|对比|相比|高于|低于|相差', text):
        return _reject('comparison')
    companies = [name for name, pattern in _ALIASES.items() if re.search(pattern, text)]
    if len(companies) > 1:
        return _reject('multiple_companies')
    for pattern in _ALIASES.values():
        text = re.sub(pattern, ' ', text)
    years = [int(a or b) for a, b in re.findall(_YEAR, text)]
    if len(years) > 1:
        return _reject('multiple_years')
    text = re.sub(_YEAR, ' ', text)
    if re.search(r'\d|calendar|自然年|日历年', text):
        return _reject('ambiguous_period', 'clarify')
    metrics = [name for name, pattern in _METRICS.items() if re.search(pattern, text)]
    if len(metrics) > 1:
        return _reject('multiple_metrics')
    for pattern in _METRICS.values():
        text = re.sub(pattern, ' ', text)
    operation = 'growth' if re.search(_GROWTH, text) else 'value'
    text = re.sub(_GROWTH, ' ', text)
    text = re.sub(_FILLER, ' ', text)
    text = re.sub(r"[\s?？,.，。:：'’]+", '', text)
    if text:
        return _reject('unsupported_query')
    if not companies:
        return _reject('missing_company', 'clarify')
    if not years:
        return _reject('missing_year', 'clarify')
    if not metrics:
        return _reject('missing_metric', 'clarify')
    return _ready(companies[0], years[0], metrics[0], operation, as_of)
