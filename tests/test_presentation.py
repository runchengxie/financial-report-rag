import pytest

from financial_report_rag.presentation import format_value, safe_url


@pytest.mark.parametrize(('value', 'unit', 'expected'), [
    ('391035', 'USD million', '3,910.35亿美元'),
    ('-391035', 'USD million', '-3,910.35亿美元'),
    ('0', 'percent', '0.00%'),
    ('NaN', 'USD million', '不可用'),
    ('Infinity', 'USD', '不可用'),
    ('bad', 'USD', '不可用'),
    (None, 'USD', '不可用'),
])
def test_format(value, unit, expected):
    assert format_value(value, unit, "zh-CN") == expected


@pytest.mark.parametrize('url', ['/home/private.pdf', 'file:///tmp/x', 'javascript:alert(1)', 'https://user:secret@host/x'])
def test_unsafe_urls(url):
    assert safe_url(url) is None


def test_https_url():
    assert safe_url('https://example.org/report.pdf') == 'https://example.org/report.pdf'


def test_english_formats_default():
    assert format_value('391035', 'USD million') == '391,035.00 USD million'
    assert format_value('bad', 'USD') == 'N/A'
    assert format_value('1', 'USD', 'invalid') == '1.00 USD'


@pytest.mark.parametrize(('locale', 'expected'), [('en', '123,456,789.00 CNY'), ('zh-CN', '1.23亿元')])
def test_cny_format(locale, expected):
    assert format_value('123456789', 'CNY', locale) == expected


@pytest.mark.parametrize(('metric', 'label'), [
    ('attributable_net_income', '归母净利润'),
    ('adjusted_attributable_net_income', '扣非归母净利润'),
])
def test_a_share_metric_and_citation_units(metric, label):
    from unittest.mock import MagicMock

    from financial_report_rag.presentation import metric_card

    st = MagicMock()
    st.session_state = {'locale': 'zh-CN'}
    metric_card(st, {'metric': metric, 'year': 2023, 'value': '100000000', 'unit': 'CNY',
                     'citations': [{'display_amount': '200000000', 'currency': 'CNY',
                                    'unit': 'CNY', 'fiscal_period': 'FY2022', 'basis': 'comparative'}]})
    st.metric.assert_called_once_with(f'FY2023 {label}', '1.00亿元')
    captions = [call.args[0] for call in st.caption.call_args_list]
    assert 'FY2022，2.00亿元' in captions
    assert any('所选报告' in text for text in captions)
    assert not any('FY2024' in text or '美元' in text for text in captions)


def test_english_citations_follow_fact_units():
    from unittest.mock import MagicMock

    from financial_report_rag.presentation import metric_card

    st = MagicMock()
    st.session_state = {}
    metric_card(st, {'metric': 'revenue', 'year': 2024, 'value': '10', 'unit': 'percent',
                     'citations': [{'display_amount': '100000000', 'currency': 'CNY', 'unit': 'CNY'},
                                   {'display_amount': '391035', 'currency': 'USD', 'unit': 'million'}]})
    captions = [call.args[0] for call in st.caption.call_args_list]
    assert ' · 100,000,000.00 CNY' in captions
    assert ' · 391,035.00 USD million' in captions


@pytest.mark.parametrize('unit', ['元', '千元', '万元'])
@pytest.mark.parametrize('locale', ['en', 'zh-CN'])
def test_original_table_unit_caption(unit, locale):
    from unittest.mock import MagicMock

    from financial_report_rag.presentation import evidence_card

    st = MagicMock()
    st.session_state = {'locale': locale}
    evidence_card(st, {'source_unit': unit})
    expected = (f'The original table uses {unit}. Displayed amounts are converted to CNY.'
                if locale == 'en' else f'原表采用{unit}。展示金额已换算为人民币元，界面以亿元显示。')
    st.caption.assert_any_call(expected)


@pytest.mark.parametrize(('locale', 'prefix'), [
    ('en', 'The original table uses'), ('zh-CN', '原表采用'),
])
def test_original_table_unit_caption_absent_without_source_unit(locale, prefix):
    from unittest.mock import MagicMock

    from financial_report_rag.presentation import evidence_card

    st = MagicMock()
    st.session_state = {'locale': locale}
    evidence_card(st, {})
    assert not any(prefix in call.args[0] for call in st.caption.call_args_list)
