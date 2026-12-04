"""Synthetic annual-brief rendering cases; no issuer financial disclosures."""
from copy import deepcopy

import pytest


def synthetic_brief():
    def fact(value, period, source_id):
        return {'value': value, 'source_value': value, 'source_unit': '元', 'currency': 'CNY',
                'period': period, 'period_type': 'annual', 'definition': 'revenue',
                'source_id': source_id, 'evidence_label': 'fact_source_reported',
                'basis': 'annual_as_presented'}
    return {
        'schema_version': 'annual-brief.v1', 'company': 'Synthetic Example',
        'stock_code': 'SYNTHETIC', 'current_period': 'FY2024', 'previous_period': 'FY2023',
        'as_of': '2025-04-03', 'status': 'ready',
        'metrics': [{'metric': 'revenue', 'current': fact('125', 'FY2024', 'S2'),
                     'previous': fact('100', 'FY2023', 'S2'),
                     'original_previous': fact('100', 'FY2023', 'S1'),
                     'comparison_status': 'comparable',
                     'change': {'value': '25', 'unit': 'CNY', 'formula': 'current - previous',
                                'source_ids': ['S2'], 'evidence_label': 'derived_calculation'},
                     'growth_pct': {'value': '25', 'unit': 'percent',
                                    'formula': '(current - previous) / previous * 100',
                                    'source_ids': ['S2'], 'evidence_label': 'derived_calculation'},
                     'growth_reason': None}],
        'checks': [{'code': 'original_previous_matches', 'status': 'passed',
                    'metric': 'revenue', 'source_ids': ['S1', 'S2']}],
        'sources': [{'source_id': 'S1', 'title': 'Synthetic original report',
                     'published': '2024-04-03', 'sha256': 'b' * 64, 'pdf_page': 4,
                     'source_url': 'https://example.test/original.pdf',
                     'report_fiscal_period': 'FY2023', 'retrieved_at': '2026-12-04T00:00:00Z',
                     'evidence_label': 'fact_source_reported'},
                    {'source_id': 'S2', 'title': 'Synthetic current report',
                     'published': '2025-04-03', 'sha256': 'a' * 64, 'pdf_page': 5,
                     'source_url': 'https://example.test/current.pdf',
                     'report_fiscal_period': 'FY2024', 'retrieved_at': '2026-12-04T00:00:00Z',
                     'evidence_label': 'fact_source_reported'}],
        'limitations': ['no_causal_evidence'], 'questions': ['check_growth_drivers'],
    }


@pytest.mark.parametrize(('locale', 'reported', 'derived', 'prior'), [
    ('en', 'Reported fact', 'Calculated result', 'Original prior-year disclosure'),
    ('zh-CN', '披露事实', '计算结果', '上年原始披露'),
])
def test_report_distinguishes_fact_calculation_and_original_basis(locale, reported, derived, prior):
    from financial_report_rag.brief_presentation import render_annual_brief

    html = render_annual_brief(synthetic_brief(), locale)
    assert f'<html lang="{locale}">' in html
    assert reported in html and derived in html and prior in html
    assert '125' in html and '25%' in html
    assert '(current - previous) / previous * 100' in html
    assert '2025-04-03' in html and '2026-12-04T00:00:00Z' in html
    assert 'https://example.test/current.pdf' in html
    assert 'S1' in html and 'S2' in html
    assert 'a' * 64 in html
    assert 'no_causal_evidence' not in html


def test_unknown_locale_and_missing_values_preserve_unavailability():
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    brief['metrics'][0].update(growth_pct=None, growth_reason='nonpositive_base',
                               comparison_status='unknown', original_previous=None)
    html = render_annual_brief(brief, 'fr')
    assert '<html lang="en">' in html
    assert 'Not available' in html
    assert 'zero or negative' in html
    assert '25%' not in html
    assert 'Unknown comparability' in html


def test_renderer_escapes_all_data_and_drops_unsafe_source_links_without_mutating_input():
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    brief['company'] = '<script>alert(1)</script>'
    brief['sources'][0]['title'] = '<img src=x onerror=alert(1)>'
    brief['sources'][0]['source_url'] = 'javascript:alert(1)'
    brief['metrics'][0]['change']['formula'] = '<svg/onload=alert(1)>'
    before = deepcopy(brief)
    html = render_annual_brief(brief)
    assert '<script>' not in html and '<img' not in html and '<svg' not in html
    assert '&lt;script&gt;' in html and '&lt;img' in html
    assert 'javascript:' not in html
    assert brief == before


def test_currency_precision_is_preserved_and_percentage_rounding_is_disclosed():
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    brief['metrics'][0]['current']['value'] = '9007199254740993.01'
    brief['metrics'][0]['current']['source_value'] = '9007199254740993.01'
    brief['metrics'][0]['growth_pct']['value'] = '33.33333333333333333333333333'
    html = render_annual_brief(brief)
    assert '9,007,199,254,740,993.01' in html
    assert '33.33%' in html
    assert 'two decimal places' in html
    assert brief['metrics'][0]['growth_pct']['value'] == '33.33333333333333333333333333'


@pytest.mark.parametrize('comparison_status', ['unknown', 'not_comparable'])
def test_unresolved_comparability_hides_stale_calculations_but_retains_reported_facts(
        comparison_status):
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    row = brief['metrics'][0]
    row['comparison_status'] = comparison_status
    row['change']['value'] = '777777.77'
    row['growth_pct']['value'] = '123.45'
    html = render_annual_brief(brief)
    assert '777,777.77' not in html and '123.45%' not in html
    assert '125 CNY' in html and '100 CNY' in html
    assert 'No comparable numerical change' in html


def test_nonpositive_base_hides_stale_growth_while_preserving_absolute_change():
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    row = brief['metrics'][0]
    row['previous'].update(value='0', source_value='0')
    row['original_previous'].update(value='0', source_value='0')
    row['change']['value'] = '125'
    row['growth_reason'] = 'nonpositive_base'
    row['growth_pct']['value'] = '123.45'
    html = render_annual_brief(brief)
    assert '123.45%' not in html
    assert '125 CNY' in html and '0 CNY' in html
    assert 'zero or negative' in html


@pytest.mark.parametrize('status', ['blocked', 'unknown', None])
def test_whole_brief_readiness_blocks_stale_comparable_calculations(status):
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    brief['status'] = status
    brief['metrics'][0]['change']['value'] = '777777.77'
    brief['metrics'][0]['growth_pct']['value'] = '123.45'
    html = render_annual_brief(brief)
    assert '777,777.77' not in html and '123.45%' not in html
    assert '125 CNY' in html
    assert 'No comparable numerical change' in html


@pytest.mark.parametrize('missing_original', [None, {}, {'value': '100', 'source_id': ''}])
def test_missing_original_disclosure_support_blocks_stale_comparable_calculations(missing_original):
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    brief['metrics'][0]['original_previous'] = missing_original
    brief['metrics'][0]['change']['value'] = '777777.77'
    brief['metrics'][0]['growth_pct']['value'] = '123.45'
    html = render_annual_brief(brief)
    assert '777,777.77' not in html and '123.45%' not in html
    assert '125 CNY' in html
    assert 'No comparable numerical change' in html


@pytest.mark.parametrize('growth_reason', ['fact_metadata_mismatch', 'prior_value_changed'])
def test_conflict_reason_overrides_stale_comparable_flag(growth_reason):
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    brief['metrics'][0]['growth_reason'] = growth_reason
    brief['metrics'][0]['change']['value'] = '777777.77'
    brief['metrics'][0]['growth_pct']['value'] = '123.45'
    html = render_annual_brief(brief)
    assert '777,777.77' not in html and '123.45%' not in html
    assert '125 CNY' in html


@pytest.mark.parametrize(('field', 'value'), [
    ('value', '99'),
    ('source_id', 'S2'),
    ('source_id', 'NOT-REGISTERED'),
    ('definition', 'attributable_net_income'),
    ('period', 'FY2022'),
    ('period_type', 'quarterly'),
    ('currency', 'USD'),
    ('source_value', '99'),
    ('source_unit', '千元'),
    ('evidence_label', 'analyst_interpretation'),
    ('basis', 'unsupported_basis'),
])
def test_original_fact_integrity_cannot_be_bypassed_by_a_stale_comparable_flag(field, value):
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    brief['metrics'][0]['original_previous'][field] = value
    brief['metrics'][0]['change']['value'] = '777777.77'
    brief['metrics'][0]['growth_pct']['value'] = '123.45'
    html = render_annual_brief(brief)
    assert '777,777.77' not in html and '123.45%' not in html
    assert '125 CNY' in html
    assert 'No comparable numerical change' in html


@pytest.mark.parametrize('mutation', ['missing_original_source', 'duplicate_original_source',
                                      'late_original_source', 'wrong_original_report_period'])
def test_original_source_register_controls_comparison_readiness(mutation):
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    original_source = brief['sources'][0]
    if mutation == 'missing_original_source':
        brief['sources'] = brief['sources'][1:]
    elif mutation == 'duplicate_original_source':
        brief['sources'].append(deepcopy(original_source))
    elif mutation == 'late_original_source':
        original_source['published'] = '2026-01-01'
    else:
        original_source['report_fiscal_period'] = 'FY2024'
    brief['metrics'][0]['growth_pct']['value'] = '123.45'
    html = render_annual_brief(brief)
    assert '123.45%' not in html
    assert 'No comparable numerical change' in html


def test_percentage_display_rounds_half_up_consistently_with_the_website():
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    brief['metrics'][0]['current'].update(value='101.005', source_value='101.005')
    brief['metrics'][0]['change']['value'] = '1.005'
    brief['metrics'][0]['growth_pct']['value'] = '1.005'
    html = render_annual_brief(brief)
    assert '1.01%' in html


def test_differing_valid_original_amount_requires_an_explicit_comparability_bridge():
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    brief['metrics'][0]['original_previous'].update(value='99', source_value='99')
    brief['metrics'][0]['growth_pct']['value'] = '123.45'
    html = render_annual_brief(brief)
    assert '123.45%' not in html
    assert '99 CNY' in html and '100 CNY' in html
    assert 'No comparable numerical change' in html


def test_current_and_original_cannot_be_the_same_registered_report():
    from financial_report_rag.brief_presentation import render_annual_brief

    brief = synthetic_brief()
    brief['metrics'][0]['original_previous']['source_id'] = 'S2'
    brief['metrics'][0]['growth_pct']['value'] = '123.45'
    html = render_annual_brief(brief)
    assert '123.45%' not in html
    assert 'No comparable numerical change' in html
