"""Reproduce the small real-document smoke suite; never a benchmark claim."""
import argparse
import json
from pathlib import Path

from financial_report_rag.reports import evaluate_apple_2024, index_report, search_reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    metadata = json.loads(args.manifest.read_text())
    if metadata.get('report_id') != 'apple-2024':
        parser.error('This curated smoke suite only supports apple-2024')
    index = index_report(args.manifest.parent / 'report.pdf', metadata)
    checks = evaluate_apple_2024(index)
    checks.append({'query': 'net income', 'passed': not search_reports(
        index, 'net income', as_of='2024-10-31'), 'kind': 'publication cutoff'})
    checks.append({'query': 'net income', 'passed': not search_reports(
        index, 'net income', as_of='2024-11-01', company='Not Apple'),
        'kind': 'company scope'})
    print(json.dumps({'suite': 'curated real-report smoke, not a benchmark',
                      'sha256': metadata['sha256'], 'checks': checks}, indent=2))
    return 0 if all(check['passed'] for check in checks) else 1


if __name__ == '__main__':
    raise SystemExit(main())
