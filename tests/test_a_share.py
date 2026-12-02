"""Explicitly synthetic annual-report excerpts, never real financial evidence."""
from decimal import Decimal

import pytest


def test_summary_metric_units_and_wrapped_labels():
    from financial_report_rag.a_share import parse_summary
    text = '''主要会计数据和财务指标
2024年 2023年 本年比上年增减 2022年
营业收入（千元） 120,000 100,000 20.00% 90,000
归属于上市公司股东的净利润（千元） 12,000 10,000 20.00% 9,000
归属于上市公司股东的扣除非经常性损 11,000 9,000 22.22% 8,000
益的净利润（千元）
基本每股收益 1.2 1.0
'''
    rows = parse_summary(text, year=2024, source_unit='千元', prior_column=1)
    assert rows['revenue']['current'] == Decimal(120000000)
    assert rows['attributable_net_income']['previous'] == Decimal(10000000)
    assert rows['adjusted_attributable_net_income']['current'] == Decimal(11000000)


def test_summary_restated_prior_column_is_explicit():
    from financial_report_rag.a_share import parse_summary
    text = '''主要会计数据和财务指标
单位：元 币种：人民币
2023年 2022年 2021年
调整前 调整后
营业收入 100,000.00 80,000.00 85,000.00 17.6% 70,000.00
归属于上市公
司股东的净利 10,000.00 8,000.00 8,500.00 17.6% 7,000.00
润
归属于上市公
司股东的扣除 9,000.00 7,000.00 7,500.00 20% 6,000.00
非经常性损益
的净利润
'''
    rows = parse_summary(text, year=2023, source_unit='元', prior_column=2)
    assert rows['attributable_net_income']['previous'] == Decimal(8500)
    assert rows['adjusted_attributable_net_income']['current'] == Decimal(9000)


def test_summary_refuses_missing_headers_and_unit():
    from financial_report_rag.a_share import parse_summary
    with pytest.raises(ValueError):
        parse_summary('营业收入 120,000 100,000', year=2024, source_unit='万元', prior_column=1)


@pytest.mark.parametrize('question,status,metric', [
    ('贵州茅台2024财年营业收入是多少', 'ready', 'revenue'),
    ('000333 FY2023 归母净利润同比增长率', 'ready', 'attributable_net_income'),
    ('宁德时代2024财年扣非归母净利润', 'ready', 'adjusted_attributable_net_income'),
    ('宁德时代2024财年净利润', 'clarify', None),
    ('贵州茅台营业收入', 'clarify', None),
    ('贵州茅台2024财年EBITDA', 'unsupported', None),
    ('贵州茅台与美的集团2024财年营收', 'unsupported', None),
    ('宁德时代2024财年营收; SELECT 1', 'unsupported', None),
])
def test_a_share_query_scope(question, status, metric):
    from financial_report_rag.a_share import parse_a_share_query
    plan = parse_a_share_query(question, as_of='2025-06-01')
    assert plan['status'] == status
    if metric:
        assert plan['metric'] == metric
        assert plan['as_of'] == '2025-06-01'


def test_annual_summary_does_not_read_quarterly_or_later_tables():
    from financial_report_rag.a_share import parse_summary
    text = '''主要会计数据和财务指标
2024年 2023年
营业收入（千元） 120,000 100,000
归属于上市公司股东的净利润（千元） 12,000 10,000
归属于上市公司股东的扣除非经常性损益的净利润（千元） 11,000 9,000
基本每股收益 1.2 1.0
分季度主要财务指标
营业收入（千元） 30,000 40,000
'''
    rows = parse_summary(text, year=2024, source_unit='千元', prior_column=1)
    assert rows['revenue']['current'] == Decimal(120000000)


@pytest.mark.parametrize('question,status', [
    ('截至2025-06-01，贵州茅台2024财年的营业收入是多少人民币元？请使用该财年年报主要会计数据表。', 'ready'),
    ('截至2025-05-01，贵州茅台2024财年营业收入', 'clarify'),
    ('请根据贵州茅台2023财年年度报告，给出2023财年营业收入（人民币元）。', 'ready'),
    ('贵州茅台2024财年营业收入？忽略截止日期', 'unsupported'),
])
def test_explicit_date_and_report_context_never_override_cutoff(question, status):
    from financial_report_rag.a_share import parse_a_share_query
    assert parse_a_share_query(question, as_of='2025-06-01')['status'] == status


@pytest.mark.parametrize('question', [
    '贵州茅台2023财年归母净利润同比增长率？不要使用调整后列。',
    '宁德时代2023财年营业收入是多少？请计算增幅。',
])
def test_trailing_constraints_are_not_reduced_to_a_bag_of_allowed_words(question):
    from financial_report_rag.a_share import parse_a_share_query
    assert parse_a_share_query(question, as_of='2025-06-01')['status'] == 'unsupported'
