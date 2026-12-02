"""Synthetic inputs exercising financial calculation boundaries."""
from decimal import Decimal

import pytest

from financial_report_rag import facts


@pytest.mark.parametrize('previous', ['0', '-1', 'NaN', 'Infinity'])
def test_real_workflow_refuses_undefined_or_misleading_growth(monkeypatch, previous):
    evidence = {'sha256': 'synthetic', 'pdf_page': 32}
    monkeypatch.setattr(facts, 'lookup', lambda db, metric, year, cutoff:
                        (Decimal(10) if year == 2024 else Decimal(previous), evidence))
    monkeypatch.setattr(facts, 'search_reports', lambda *args, **kwargs: [evidence])
    with pytest.raises(ValueError, match='base'):
        facts.build_facts_graph('unused', 'synthetic').invoke({
            'metric': 'net_income', 'year': 2024, 'as_of': '2025-01-01',
            'operation': 'growth'})
