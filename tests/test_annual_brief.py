"""Synthetic financial rows: independently chosen amounts, not public disclosures."""
from copy import deepcopy
from decimal import Decimal

import pytest

from financial_report_rag import annual_brief as brief


def snapshot(year=2024, unit='元', current='120,000.10', previous='100,000.00'):
    scale = {'元': Decimal(1), '千元': Decimal(1000)}[unit]
    source_id = f'synthetic:{year}'
    def fact(raw, period):
        return {'value': str(Decimal(raw.replace(',', '')) * scale),
                'source_value': raw.replace(',', ''), 'source_unit': unit, 'currency': 'CNY',
                'period': f'FY{period}', 'period_type': 'annual', 'definition': 'revenue',
                'source_id': source_id, 'basis': 'annual_as_presented',
                'evidence_label': 'fact_source_reported'}
    return {'company': 'Synthetic Issuer', 'stock_code': 'SYNTH', 'year': year,
            'source': {'source_id': source_id, 'title': 'Synthetic annual report',
                       'published': f'{year+1}-03-01', 'sha256': 'a'*64,
                       'pdf_page': 1, 'source_url': 'https://example.com/synthetic.pdf',
                       'report_fiscal_period': f'FY{year}',
                       'retrieved_at': '2026-12-04T00:00:00+00:00',
                       'evidence_label': 'fact_source_reported'},
            'facts': {'revenue': {'current': fact(current, year),
                                  'previous': fact(previous, year-1)}}}


def pair():
    return snapshot(), snapshot(2023, current='100,000.00', previous='80,000.00')


def test_exact_change_and_growth_use_latest_comparative_with_original_tieout():
    current, original = pair()
    result = brief.compose_annual_brief(current, original, as_of='2025-06-01')
    row = result['metrics'][0]
    assert row['change']['value'] == '20000.10'
    assert row['growth_pct']['value'] == '20.000100'
    assert row['comparison_status'] == 'comparable'
    assert row['current']['evidence_label'] == 'fact_source_reported'
    assert row['growth_pct']['evidence_label'] == 'derived_calculation'
    assert row['original_previous']['source_id'] == 'synthetic:2023'
    assert result['status'] == 'ready_with_caveats'  # other supported metrics missing
    assert result['questions'] and 'no_causal_evidence' in result['limitations']


def test_different_source_scales_normalize_without_false_conflict():
    current = snapshot(current='120,000.00', previous='100,000.00')
    original = snapshot(2023, unit='千元', current='100.00', previous='80.00')
    row = brief.compose_annual_brief(current, original, as_of='2025-06-01')['metrics'][0]
    assert row['comparison_status'] == 'comparable'
    assert Decimal(row['growth_pct']['value']) == Decimal(20)


@pytest.mark.parametrize('field,value', [('definition','net_income'), ('currency','USD'),
    ('period','FY2022'), ('period_type','quarterly'), ('source_id',''),
    ('evidence_label','issuer_management_claim'), ('value','NaN'),
    ('source_value','999'), ('basis','unknown')])
def test_incompatible_or_untrusted_comparative_never_publishes_change(field,value):
    current, original = pair()
    current['facts']['revenue']['previous'][field] = value
    row = brief.compose_annual_brief(current, original, as_of='2025-06-01')['metrics'][0]
    assert row['comparison_status'] == 'not_comparable'
    assert row['growth_pct'] is None and row['change'] is None


def test_changed_original_is_retained_but_not_used_as_growth_base():
    current, original = pair()
    original['facts']['revenue']['current'].update(value='95000.00',source_value='95000.00')
    row = brief.compose_annual_brief(current, original, as_of='2025-06-01')['metrics'][0]
    assert row['original_previous']['value'] == '95000.00'
    assert row['previous']['value'] == '100000.00'
    assert row['comparison_status'] == 'not_comparable'
    assert row['growth_pct'] is None
    assert row['growth_reason'] == 'prior_value_changed'


def test_missing_original_preserves_facts_but_blocks_comparison():
    current, _ = pair()
    result = brief.compose_annual_brief(current, None, as_of='2025-06-01')
    row = result['metrics'][0]
    assert row['current']['value'] == '120000.10'
    assert row['comparison_status'] == 'unknown'
    assert row['change'] is None and row['growth_pct'] is None
    assert result['status'] == 'blocked'


@pytest.mark.parametrize('base', ['0', '-100'])
def test_nonpositive_base_keeps_absolute_change_without_percentage(base):
    current, original = pair()
    for fact in [current['facts']['revenue']['previous'],original['facts']['revenue']['current']]:
        fact.update(value=base,source_value=base)
    row = brief.compose_annual_brief(current, original, as_of='2025-06-01')['metrics'][0]
    assert row['comparison_status'] == 'comparable'
    assert row['growth_pct'] is None and row['change'] is not None
    assert row['growth_reason'] == 'nonpositive_base'


@pytest.mark.parametrize('mutation', ['issuer','date','hash','duplicate_identity'])
def test_invalid_source_bundle_never_leaks_financial_rows(mutation):
    current, original = pair()
    if mutation=='issuer':original['stock_code']='OTHER'
    if mutation=='date':current['source']['published']='invalid'
    if mutation=='hash':current['source']['sha256']='missing'
    if mutation=='duplicate_identity':original['source']['source_id']=current['source']['source_id']
    result = brief.compose_annual_brief(current, original, as_of='2025-06-01')
    assert result['status']=='blocked' and not result['metrics']


def test_early_cutoff_removes_unavailable_facts_and_sources():
    current, original = pair()
    result = brief.compose_annual_brief(current, original, as_of='2024-06-01')
    assert result['status']=='blocked' and not result['metrics'] and not result['sources']
    assert any(c['code']=='cutoff_unavailable' for c in result['checks'])


def test_partial_failure_does_not_erase_other_valid_rows():
    current, original = pair()
    for snap in (current,original):
        snap['facts']['attributable_net_income']=deepcopy(snap['facts']['revenue'])
        for fact in snap['facts']['attributable_net_income'].values():fact['definition']='attributable_net_income'
    original['facts']['attributable_net_income']['current'].update(value='999',source_value='999')
    result=brief.compose_annual_brief(current,original,as_of='2025-06-01')
    assert result['status']=='ready_with_caveats'
    assert result['metrics'][0]['growth_pct']['value']=='20.000100'
    assert result['metrics'][1]['growth_pct'] is None


def test_public_builder_masks_source_failures_and_does_not_acquire(monkeypatch):
    def fail(*args,**kwargs):
        assert kwargs['acquire'] is False
        raise ValueError('/private/token=secret')
    monkeypatch.setattr(brief,'load_report',fail)
    result=brief.build_annual_brief('600519',2024,as_of='2025-06-01')
    assert result['status']=='blocked'
    assert 'secret' not in str(result) and '/private' not in str(result)


def test_invalid_date_and_unsupported_pair_do_not_read_sources(monkeypatch):
    def fail(*args,**kwargs):raise AssertionError('unexpected source read')
    monkeypatch.setattr(brief,'load_report',fail)
    assert brief.build_annual_brief('600519',2024,as_of='not-date')['status']=='blocked'
    assert brief.build_annual_brief('600519',2023,as_of='2025-06-01')['status']=='blocked'


def test_cli_writes_bilingual_safe_artifacts_without_altering_source_payload(monkeypatch, tmp_path):
    import json

    current, original = pair()
    payload = brief.compose_annual_brief(current, original, as_of='2025-06-01')
    monkeypatch.setattr(brief, 'build_annual_brief', lambda *args, **kwargs: payload)
    target = tmp_path/'export'
    assert brief.main(['--as-of','2025-06-01','--output-dir',str(target),
                       '--locale','zh-CN']) == 0
    assert json.loads((target/'annual-brief.json').read_text()) == payload
    html = (target/'annual-brief.html').read_text()
    assert '<html lang="zh-CN">' in html
    assert 'Synthetic Issuer' in html
    assert '20000.10' in (target/'annual-brief.json').read_text()


def test_cli_refusal_has_nonzero_status_and_explicit_missing_data(monkeypatch, tmp_path):
    current, original = pair()
    payload = brief.compose_annual_brief(current, original, as_of='2024-06-01')
    monkeypatch.setattr(brief, 'build_annual_brief', lambda *args, **kwargs: payload)
    assert brief.main(['--as-of','2024-06-01','--output-dir',str(tmp_path)]) == 2
    assert 'blocked' in (tmp_path/'annual-brief.json').read_text()
    assert '0.00%' not in (tmp_path/'annual-brief.html').read_text()


def test_cli_rejects_generated_output_in_source_tree_before_writing(monkeypatch):
    from pathlib import Path

    def unexpected(*args, **kwargs):raise AssertionError('should reject before source access')
    monkeypatch.setattr(brief, 'build_annual_brief', unexpected)
    target=Path(brief.__file__).resolve().parents[2]/'annual-brief-do-not-create'
    with pytest.raises(SystemExit) as error:
        brief.main(['--as-of','2025-06-01','--output-dir',str(target)])
    assert error.value.code == 2
    assert not target.exists()


@pytest.mark.parametrize('bad_row', ['missing', 'duplicate'])
def test_public_snapshot_keeps_other_metrics_when_one_row_cannot_be_parsed(monkeypatch,tmp_path,bad_row):
    import hashlib
    from types import SimpleNamespace

    from financial_report_rag.a_share_catalog import PROFILES

    raw=b'explicitly synthetic PDF transport fixture'
    path=tmp_path/'synthetic.pdf';path.write_bytes(raw)
    profiles={}
    for year in (2023,2024):
        profile={**PROFILES[f'600519-{year}'],'sha256':hashlib.sha256(raw).hexdigest()}
        monkeypatch.setitem(PROFILES,f'600519-{year}',profile);profiles[year]=profile
    # Only the external PDF text extraction seam is substituted; the real row
    # parser, unit normalization, hash guard and public composition all execute.
    year=2024
    def load(code,selected_year,**kwargs):
        nonlocal year
        year=selected_year
        return path,profiles[selected_year]
    def text(**kwargs):
        now,prior=('120,000.00','100,000.00') if year==2024 else ('100,000.00','80,000.00')
        revenue=(f'营业收入 {now} {prior}\n' if bad_row=='duplicate' or year==2023 else '')
        if bad_row=='duplicate' and year==2024:revenue*=2
        return (f'主要会计数据\n单位：元\n{year}年 {year-1}年\n'+revenue+
            f'归属于上市公司股东的净利润 {now} {prior}\n'+
            f'归属于上市公司股东的扣除非经常性损益的净利润 {now} {prior}\n基本每股收益')
    monkeypatch.setattr(brief,'load_report',load)
    monkeypatch.setattr(brief,'PdfReader',lambda data:SimpleNamespace(
        pages=[SimpleNamespace(extract_text=text)]*5))
    result=brief.build_annual_brief('600519',2024,as_of='2025-06-01',root=tmp_path)
    assert result['status']=='ready_with_caveats'
    assert result['metrics'][0]['current'] is None
    assert result['metrics'][1]['growth_pct']['value']=='20.0'
    assert result['metrics'][2]['comparison_status']=='comparable'
