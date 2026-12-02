"""Synthetic ranking tests, not real embedding model results."""
import pytest
from llama_index.core.schema import TextNode

from financial_report_rag.retrieval_experiment import compare_retrieval, evaluate_queries


def node(identity, company='Apple', published='2024-01-01', period='FY2023'):
    return TextNode(id_=identity, text='revenue', metadata={
        'company': company, 'published': published, 'fiscal_period': period})


def test_scope_before_candidates_and_stable_ties():
    nodes = [node('z'), node('wrong', company='Other'), node('future', published='2025-01-01'),
             node('period', period='FY2022'), node('a')]
    args = {'company': 'Apple', 'as_of': '2024-12-01', 'fiscal_period': 'FY2023', 'top_k': 1,
                'external_scores': {'wrong': 100, 'future': 99, 'period': 98, 'a': 1, 'z': 1}}
    result = compare_retrieval(nodes, 'revenue', **args)
    assert result['lexical'] == ['a']
    assert result['external'] == ['a']
    assert result['fusion'] == ['a']
    assert result['external_input_status'] == 'unverified input'
    assert compare_retrieval(list(reversed(nodes)), 'revenue', **args) == result


def test_vectors_and_metrics():
    nodes = [node('a'), node('b')]
    case = {'query': 'revenue', 'company': 'Apple', 'as_of': '2024-12-01',
                'fiscal_period': 'FY2023', 'relevant_ids': ['b'],
                'external_vectors': {'a': [1, 0], 'b': [0, 1]}, 'query_vector': [0, 1]}
    result = evaluate_queries(nodes, [case], top_k=2)
    assert result['external']['recall@k'] == 1
    assert result['external']['mrr'] == 1
    assert result['lexical']['mrr'] == .5
    assert result['external_input_status'] == 'unverified input'


def test_invalid_inputs():
    args = {'company': 'Apple', 'as_of': '2024-12-01', 'fiscal_period': 'FY2023'}
    for options in ({'external_scores': {'a': float('nan')}},
                    {'external_vectors': {'a': [0, 0]}, 'query_vector': [1, 0]},
                    {'external_vectors': {'a': [1]}, 'query_vector': [1, 0]}):
        with pytest.raises(ValueError):
            compare_retrieval([node('a')], 'revenue', **args, **options)
    with pytest.raises(ValueError):
        compare_retrieval([node('a'), node('a')], 'revenue', **args)


def test_recall_multiple_labels_and_absent_external_input():
    case = {'query': 'revenue', 'company': 'Apple', 'as_of': '2024-12-01',
                'fiscal_period': 'FY2023', 'relevant_ids': ['a', 'b']}
    result = evaluate_queries([node('a'), node('b')], [case], top_k=1)
    assert result['lexical'] == {'recall@k': .5, 'mrr': 1}
    assert result['external_input_status'] == 'not supplied'
    assert result['external'] == {'recall@k': 0, 'mrr': 0}
    for cases in ([], [{**case, 'relevant_ids': []}]):
        with pytest.raises(ValueError):
            evaluate_queries([node('a')], cases)


def test_invalid_scope_and_external_contract():
    args = {'company': 'Apple', 'as_of': '2024-12-01', 'fiscal_period': 'FY2023'}
    for change in ({'top_k': 0}, {'company': ''}, {'rrf_constant': 0},
                   {'query_vector': [1]}, {'external_scores': {'unknown': 1}},
                   {'external_scores': {}, 'external_vectors': {}, 'query_vector': [1]}):
        with pytest.raises(ValueError):
            compare_retrieval([node('a')], 'revenue', **(args | change))


@pytest.mark.parametrize('relevant', [['missing'], ['other'], ['future'], ['period'],
                                     ['a', 'missing'], 'a', [True], [None], [[]]])
def test_labels_must_reference_existing_in_scope_nodes(relevant):
    nodes = [node('a'), node('other', company='Other'),
             node('future', published='2025-01-01'), node('period', period='FY2022')]
    case = {'query': 'revenue', 'company': 'Apple', 'as_of': '2024-12-01',
            'fiscal_period': 'FY2023', 'relevant_ids': relevant}
    with pytest.raises(ValueError):
        evaluate_queries(nodes, [case])


def test_missing_retrieval_score_is_rejected(monkeypatch):
    from llama_index.core.schema import NodeWithScore

    from financial_report_rag.reports import ReportRetriever

    evidence = node('a')
    monkeypatch.setattr(ReportRetriever, 'retrieve',
                        lambda self, query: [NodeWithScore(node=evidence)])
    with pytest.raises(ValueError, match='Score not set'):
        compare_retrieval([evidence], 'revenue', company='Apple',
                          as_of='2024-12-01', fiscal_period='FY2023')
