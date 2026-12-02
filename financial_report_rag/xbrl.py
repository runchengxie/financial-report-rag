"""Pure, scoped SEC companyfacts import. No download or PDF verification."""
import re
from collections.abc import Mapping
from datetime import date
from decimal import Decimal, InvalidOperation

METRIC_TAGS = {
    'revenue': ('RevenueFromContractWithCustomerExcludingAssessedTax',
                'RevenueFromContractWithCustomerIncludingAssessedTax',
                'Revenues', 'SalesRevenueNet'),
    'net_income': ('NetIncomeLoss',),
}
COMPANIES = {'0000320193': 'Apple Inc.', '0000789019': 'Microsoft Corporation'}


def _object(value):
    if not isinstance(value, Mapping):
        raise ValueError('Expected a JSON object')  # noqa: TRY004
    return value


def _cik(value):
    text = str(value)
    if not text.isascii() or not text.isdigit() or not 1 <= len(text) <= 10:
        raise ValueError('Invalid CIK')
    return text.zfill(10)


def parse_companyfacts(payload, *, cik, metric, period_start, period_end, as_of) -> dict:
    """Select one latest eligible 10-K duration fact, retaining base-USD provenance.

    Accepts a decoded companyfacts object. Duplicate latest observations (even
    identical), tied filing versions, and competing eligible tags are errors.
    Numeric strings/integers/finite floats are converted through Decimal(str(val));
    pass JSON decoded with parse_float=Decimal to preserve original precision.
    """
    payload = _object(payload)
    identity = _cik(cik)
    if _cik(payload.get('cik', '')) != identity:
        raise ValueError('Company CIK mismatch')
    if metric not in METRIC_TAGS:
        raise ValueError('Unsupported metric')
    start, end, cutoff = map(date.fromisoformat, (period_start, period_end, as_of))
    if start >= end or end > cutoff:
        raise ValueError('Invalid duration or cutoff')
    candidates = []
    for tag in METRIC_TAGS[metric]:
        facts = _object(_object(payload.get('facts', {})).get('us-gaap', {}))
        units = _object(_object(facts.get(tag, {})).get('units', {}))
        rows = units.get('USD', [])
        if not isinstance(rows, list):
            raise ValueError('USD observations must be a JSON array')  # noqa: TRY004
        eligible = []
        for row in rows:
            row = _object(row)
            if (row.get('start') != period_start or row.get('end') != period_end
                    or row.get('form') != '10-K'):
                continue
            try:
                filed = date.fromisoformat(row.get('filed', ''))
            except (TypeError, ValueError) as exc:
                raise ValueError('Missing or invalid filing date') from exc
            if filed > cutoff:
                continue
            if (filed < end or not isinstance(row.get('accn'), str)
                    or not re.fullmatch(r'[0-9]{10}-[0-9]{2}-[0-9]{6}', row['accn'])):
                raise ValueError('Invalid filing provenance')
            eligible.append(row)
        if eligible:
            latest = max(row['filed'] for row in eligible)
            latest_rows = [row for row in eligible if row['filed'] == latest]
            if len(latest_rows) != 1:
                raise ValueError('Duplicate or conflicting latest filing versions')
            candidates.append((tag, latest_rows[0]))
    if len(candidates) != 1:
        raise ValueError('No unique eligible metric tag')
    tag, row = candidates[0]
    if isinstance(row.get('val'), bool):
        raise ValueError('Boolean amount is not a financial value')  # noqa: TRY004
    try:
        value = Decimal(str(row.get('val')))
    except InvalidOperation as exc:
        raise ValueError('Invalid amount') from exc
    if not value.is_finite():
        raise ValueError('Nonfinite amount')
    return {'cik': identity, 'company': COMPANIES.get(identity, identity),
            'metric': metric, 'value': str(value), 'tag': 'us-gaap:' + tag,
            'unit': 'USD', 'currency': 'USD', 'accn': row['accn'], 'form': '10-K',
            'period_start': period_start, 'period_end': period_end,
            'filed': row['filed'], 'as_of': as_of,
            'source': 'SEC companyfacts caller-supplied payload',
            'validation': 'Scoped companyfacts parsing only; no PDF validation'}
