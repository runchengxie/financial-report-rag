"""Explicit local-data experiment entry points; prints JSON, never downloads."""
import argparse
import json
from decimal import Decimal
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    sec = commands.add_parser('xbrl', help='Parse caller-supplied SEC companyfacts JSON')
    sec.add_argument('payload', type=Path)
    sec.add_argument('--cik', required=True)
    sec.add_argument('--metric', choices=['revenue', 'net_income'], required=True)
    sec.add_argument('--start', required=True)
    sec.add_argument('--end', required=True)
    sec.add_argument('--as-of', required=True)
    retrieval = commands.add_parser('retrieval', help='Evaluate labeled queries on one local PDF')
    retrieval.add_argument('manifest', type=Path)
    retrieval.add_argument('labels', type=Path,
                           help='JSON list of query/company/as_of/fiscal_period/relevant_ids cases')
    args = parser.parse_args()
    if args.command == 'xbrl':
        from financial_report_rag.xbrl import parse_companyfacts
        result = parse_companyfacts(json.loads(args.payload.read_text(), parse_float=Decimal),
                                    cik=args.cik, metric=args.metric, period_start=args.start,
                                    period_end=args.end, as_of=args.as_of)
    else:
        from financial_report_rag.library import load_or_index
        from financial_report_rag.retrieval_experiment import evaluate_queries
        metadata = json.loads(args.manifest.read_text())
        index = load_or_index(args.manifest.parent / 'report.pdf', metadata)
        result = evaluate_queries(index.nodes, json.loads(args.labels.read_text()))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
