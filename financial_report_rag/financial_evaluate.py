"""Separate source-grounded engine and natural-question evaluations; no gold generation."""
import argparse
import json
import time
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path


def _checked_result(result):
    """Discard malformed executor payloads before recording evaluation metrics."""
    if (not isinstance(result, dict) or type(result.get('status')) is not str
            or result['status'] not in {'answered', 'refused', 'unsupported', 'clarify'}):
        raise ValueError
    if result.get('code') is not None and type(result['code']) is not str:
        raise ValueError
    json.dumps(result, allow_nan=False)
    if result['status'] != 'answered' and 'answer' in result:
        # Preserve refusal denominators and the contradictory-answer marker.
        return {'status': result['status'], 'answer': {}}
    if result['status'] == 'answered':
        answer = result.get('answer')
        if (not isinstance(answer, dict) or type(answer.get('value')) not in (str, int, float)
                or type(answer.get('unit')) is not str
                or not Decimal(answer['value']).is_finite()
                or not isinstance(answer.get('citations'), list)):
            raise ValueError
        for citation in answer['citations']:
            if (not isinstance(citation, dict) or type(citation.get('sha256')) is not str
                    or type(citation.get('pdf_page')) is not int or citation['pdf_page'] < 1
                    or type(citation.get('published')) is not str
                    or date.fromisoformat(citation['published']).isoformat()
                    != citation['published']):
                raise ValueError
    return result


def evaluate_cases(cases, *, executor):
    rows = []
    numeric_count = numeric_correct = citation_correct = 0
    expected_refusals = actual_refusals = correct_refusals = action_correct = 0
    seen = set()
    for case in cases:
        if case['id'] in seen:
            raise ValueError('Duplicate case id')
        seen.add(case['id'])
        start = time.monotonic()
        try:
            result = _checked_result(executor(case))
        except Exception:  # noqa: BLE001 -- evaluation records failure, not private exception data.
            result = {'status': 'error'}
        expected = case['expected']
        status = result.get('status')
        action = {'answered': 'answer', 'refused': 'refuse', 'unsupported': 'refuse',
                  'clarify': 'clarify'}.get(status, 'error')
        correct_action = action == expected['action']
        action_correct += correct_action
        expected_refusals += expected['action'] == 'refuse'
        actual_refusals += action == 'refuse'
        correct_refusals += action == expected['action'] == 'refuse' and 'answer' not in result
        row = {'id': case['id'], 'category': case['category'], 'partition': case['partition'],
               'status': status, 'code': result.get('code'), 'action_correct': correct_action,
               'latency_ms': round((time.monotonic() - start) * 1000, 3)}
        if 'model_run' in result:
            row['model_run'] = result['model_run']
        if expected['action'] == 'answer':
            numeric_count += 1
            answer_payload = result.get('answer', {})
            answer = answer_payload if isinstance(answer_payload, dict) else {}
            valid = False
            try:
                actual, target = Decimal(answer.get('value', 'NaN')), Decimal(expected['value'])
                tolerance = Decimal(expected.get('absolute_tolerance_percentage_points', '0'))
                valid = (status == 'answered' and actual.is_finite() and target.is_finite()
                         and tolerance.is_finite() and tolerance >= 0
                         and answer.get('unit') == expected['unit']
                         and abs(actual - target) <= tolerance)
            except (InvalidOperation, TypeError, ValueError):
                pass
            numeric_correct += valid
            evidence = expected['evidence']
            citations = answer.get('citations', [])
            required = 2 if case['category'] == 'growth' else 1
            supported = (status == 'answered' and len(citations) == required and all(
                c.get('sha256') == evidence['sha256']
                and c.get('pdf_page') == evidence['pdf_page_number']
                and c.get('published', '') <= case['as_of'] for c in citations))
            citation_correct += supported
            row.update(numeric_correct=valid, citation_correct=supported,
                       actual_value=answer.get('value'), expected_value=expected['value'])
        elif 'answer' in result:
            row['action_correct'] = False
            action_correct -= correct_action
        rows.append(row)
    ratio = lambda n, d: n / d if d else None
    return {'count': len(rows), 'action_correct': action_correct,
            'action_accuracy': ratio(action_correct, len(rows)),
            'numeric': {'count': numeric_count, 'correct': numeric_correct,
                        'accuracy': ratio(numeric_correct, numeric_count)},
            'citation': {'count': numeric_count, 'correct': citation_correct,
                         'accuracy': ratio(citation_correct, numeric_count),
                         'scope': 'source-hash/page/cutoff metadata check, not entailment grading'},
            'refusal': {'expected_count': expected_refusals, 'actual_count': actual_refusals,
                        'correct': correct_refusals, 'precision': ratio(correct_refusals, actual_refusals),
                        'recall': ratio(correct_refusals, expected_refusals)}, 'cases': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labels', type=Path)
    parser.add_argument('--mode', choices=['engine', 'rules', 'local-model'], default='engine')
    parser.add_argument('--partition', choices=['all', 'dev', 'holdout'], default='all')
    args = parser.parse_args()
    payload = json.loads(args.labels.read_text())
    cases = payload['cases']
    groups = {}
    for case in cases:
        group = case.get('company_group')
        if group in groups and groups[group] != case['partition']:
            raise ValueError('Company group leaks across partitions')
        groups[group] = case['partition']
    cases = [c for c in cases if args.partition == 'all' or c['partition'] == args.partition]
    if args.mode == 'engine':
        from financial_report_rag.a_share import answer_plan
        cases = [c for c in cases if c['category'] in {'value', 'growth', 'pre_publication'}]
        def execute(case):
            return answer_plan({'status': 'ready', 'company': case['company'],
                                'year': case['fiscal_year'], 'metric': case.get('metric', 'revenue'),
                                'operation': 'growth' if case['category'] == 'growth' else 'value',
                                'as_of': case['as_of']})
    else:
        from financial_report_rag.assistant import answer_question
        def execute(case):
            return answer_question(case['question'], as_of=case['as_of'], market='a-share',
                                   planner='rules' if args.mode == 'rules' else 'local-model')
    result = evaluate_cases(cases, executor=execute)
    result.update(mode=args.mode, partition=args.partition,
                  label_provenance=payload.get('label_provenance'),
                  review_status=payload.get('review_status'),
                  scope='engine uses labelled slots; natural modes use original questions unchanged')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    complete = (result['count'] > 0 and result['action_correct'] == result['count']
                and all(result[key]['correct'] == result[key]['count']
                        for key in ('numeric', 'citation')))
    return 0 if complete else 1


if __name__ == '__main__':
    raise SystemExit(main())
