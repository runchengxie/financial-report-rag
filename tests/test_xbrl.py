"""Synthetic companyfacts fixtures; no real disclosure validation."""
import copy

import pytest

from financial_report_rag.xbrl import parse_companyfacts


def payload():
    return {'cik': 320193, 'facts': {'us-gaap': {'Revenues': {'units': {'USD': [
        {'start': '2023-10-01', 'end': '2024-09-28', 'filed': '2024-11-01',
         'form': '10-K', 'accn': '0000320193-24-000123', 'val': 123}
    ]}}}}}


def parse(p, **kwargs):
    return parse_companyfacts(p, cik='0000320193', metric='revenue',
                             period_start='2023-10-01', period_end='2024-09-28',
                             as_of=kwargs.get('as_of', '2024-12-01'))


@pytest.mark.parametrize('field,value', [('start', '2024-01-01'), ('form', '10-Q'),
                                         ('filed', '2025-01-01'), ('accn', '')])
def test_reject_ineligible(field, value):
    p = payload()
    p['facts']['us-gaap']['Revenues']['units']['USD'][0][field] = value
    with pytest.raises(ValueError):
        parse(p)


def test_duplicates_and_competing_tags_rejected():
    p = payload()
    rows = p['facts']['us-gaap']['Revenues']['units']['USD']
    rows.append(copy.deepcopy(rows[0]))
    with pytest.raises(ValueError):
        parse(p)
    p = payload()
    p['facts']['us-gaap']['SalesRevenueNet'] = copy.deepcopy(p['facts']['us-gaap']['Revenues'])
    with pytest.raises(ValueError):
        parse(p)


def test_latest_and_provenance():
    p = payload()
    rows = p['facts']['us-gaap']['Revenues']['units']['USD']
    rows.append({**rows[0], 'filed': '2024-11-15', 'accn': '0000320193-24-000124', 'val': '124.10'})
    fact = parse(p)
    assert fact['value'] == '124.10'
    assert fact['accn'] == '0000320193-24-000124'
    assert fact['tag'] == 'us-gaap:Revenues'
    assert fact['unit'] == 'USD'
    assert fact['period_start'] == '2023-10-01'
    assert parse(p, as_of='2024-11-02')['value'] == '123'
    rows.append({**rows[-1], 'accn': '0000320193-24-000125', 'val': 999})
    with pytest.raises(ValueError):
        parse(p)


def test_identity_unit_and_nonfinite():
    for mutate in ('cik', 'unit', 'amount'):
        p = payload()
        if mutate == 'cik':
            p['cik'] = 789019
        elif mutate == 'unit':
            p['facts']['us-gaap']['Revenues']['units']['EUR'] = p['facts']['us-gaap']['Revenues']['units'].pop('USD')
        else:
            p['facts']['us-gaap']['Revenues']['units']['USD'][0]['val'] = 'NaN'
        with pytest.raises(ValueError):
            parse(p)


def test_net_income_allowlist_and_decimal_precision():
    p = payload()
    p['cik'] = 789019
    p['facts']['us-gaap']['NetIncomeLoss'] = p['facts']['us-gaap'].pop('Revenues')
    row = p['facts']['us-gaap']['NetIncomeLoss']['units']['USD'][0]
    row['val'] = '-12345678901234567890.123456789'
    args = {'cik': 789019, 'metric': 'net_income', 'period_start': row['start'],
                'period_end': row['end'], 'as_of': '2024-12-01'}
    fact = parse_companyfacts(p, **args)
    assert fact['value'] == row['val']
    assert fact['company'] == 'Microsoft Corporation'
    assert fact['filed'] == row['filed']
    assert fact['tag'] == 'us-gaap:NetIncomeLoss'
    for change in ({'metric': 'ebitda'}, {'period_end': '2023-01-01'},
                   {'as_of': 'invalid'}, {'cik': True}):
        with pytest.raises(ValueError):
            parse_companyfacts(p, **(args | change))


@pytest.mark.parametrize('bad', [None, [], True, 'companyfacts', 123])
def test_nonobject_payload_rejected(bad):
    with pytest.raises(ValueError, match='object'):
        parse(bad)


@pytest.mark.parametrize('path', [ ('facts',), ('facts', 'us-gaap'),
    ('facts', 'us-gaap', 'Revenues'), ('facts', 'us-gaap', 'Revenues', 'units')])
def test_nonobject_nested_payload_rejected(path):
    p = payload()
    parent = p
    for key in path[:-1]:
        parent = parent[key]
    parent[path[-1]] = []
    with pytest.raises(ValueError, match='object'):
        parse(p)


@pytest.mark.parametrize('bad', [None, {}, [True], [None]])
def test_invalid_observation_container_rejected(bad):
    p = payload()
    p['facts']['us-gaap']['Revenues']['units']['USD'] = bad
    with pytest.raises(ValueError):
        parse(p)


@pytest.mark.parametrize('field,bad', [('val', True), ('val', False), ('accn', True),
    ('accn', 'not-an-accession'), ('accn', '000032019324000123'),
    ('accn', ' 0000320193-24-000123'), ('accn', '0000320193-24-000123\n')])
def test_boolean_amount_and_invalid_accessions(field, bad):
    p = payload()
    p['facts']['us-gaap']['Revenues']['units']['USD'][0][field] = bad
    with pytest.raises(ValueError):
        parse(p)
