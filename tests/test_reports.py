"""Offline tests use explicitly synthetic nodes, not real disclosures."""
import pytest
from llama_index.core.schema import TextNode

from financial_report_rag.reports import (
    ReportRetriever,
    fetch_report,
    index_report,
    search_reports,
)


def test_extractive_date_and_company_scope():
    metadata = {'published': '2024-11-01', 'company': 'Synthetic',
                'fiscal_period': 'FY2024', 'pdf_page': 7}
    index = ReportRetriever([TextNode(text='SYNTHETIC net sales 123', metadata=metadata)])
    assert not search_reports(index, 'sales', as_of='2024-10-31')
    assert not search_reports(index, 'sales', as_of='2024-11-01', company='Other')
    hits = search_reports(index, 'sales', as_of='2024-11-01')
    assert hits[0]['quote'] == 'SYNTHETIC net sales 123'
    assert hits[0]['pdf_page'] == 7
    assert not search_reports(index, 'unrelated', as_of='2024-11-01')


def test_no_arbitrary_download():
    with pytest.raises(ValueError, match='arbitrary URL'):
        fetch_report('http://127.0.0.1/private')


def test_local_ingestion_requires_explicit_metadata(tmp_path):
    with pytest.raises(ValueError, match='provenance'):
        index_report(tmp_path / 'missing.pdf', {})


def test_invalid_date_and_limit():
    index = ReportRetriever([])
    with pytest.raises(ValueError):
        search_reports(index, 'sales', as_of='yesterday')
    with pytest.raises(ValueError):
        search_reports(index, 'sales', as_of='2024-11-01', top_k=0)


def test_chinese_lexical_terms_retrieve_original_evidence():
    index = ReportRetriever([TextNode(text='合成公司 营业收入 123', metadata={
        'published': '2024-11-01', 'company': 'Synthetic', 'fiscal_period': 'FY2024',
        'pdf_page': 7})])
    hits = search_reports(index, '营业收入', as_of='2024-11-01')
    assert len(hits) == 1
    assert hits[0]['pdf_page'] == 7
