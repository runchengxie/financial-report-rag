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
