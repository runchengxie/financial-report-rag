"""Reproducible opt-in framework comparison using existing frozen financial cases."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import time
from collections.abc import Callable
from pathlib import Path

from financial_report_rag.assistant import answer_question
from financial_report_rag.financial_evaluate import evaluate_cases


def compare_cases(cases: list[dict], *, variants: dict[str, Callable]) -> dict:
    """Retain errors/timeouts in denominators, separate model overhead from quality."""
    if not cases or len({c['id'] for c in cases}) != len(cases):
        raise ValueError('Nonempty unique cases required')
    results = {}
    for name, executor in variants.items():
        measurements = []
        def measured(case, executor=executor, measurements=measurements):
            started = time.monotonic()
            value = {}
            try:
                value = executor(case)
                return value
            finally:
                measurements.append({'id': case['id'],
                                     'latency_ms': (time.monotonic()-started)*1000,
                                     'collaboration': (value.get('collaboration', {})
                                                       if isinstance(value, dict) else {})})
        scored = evaluate_cases(cases, executor=measured)
        latencies = sorted(m['latency_ms'] for m in measurements)
        collab = [m['collaboration'] for m in measurements if m['collaboration']]
        results[name] = {**scored, 'case_count': len(cases),
                         'p50_ms': round(latencies[math.ceil(len(latencies)*.5)-1], 3),
                         'p95_ms': round(latencies[math.ceil(len(latencies)*.95)-1], 3),
                         'model_calls': sum(c['model_calls'] for c in collab),
                         'reported_tokens': sum(c['total_tokens'] for c in collab),
                         'usage_complete': all(c['usage_complete'] for c in collab),
                         'runs': measurements}
    digest = hashlib.sha256(json.dumps(cases, sort_keys=True, ensure_ascii=False,
                                      allow_nan=False).encode()).hexdigest()
    return {'schema': 'financial-agent-comparison-v1',
            'provenance': {'case_sha256': digest, 'independent_benchmark': False,
                           'note': 'Caller-supplied cases; engineering comparison, not independent gold.'},
            'variants': results}


def _autogen_client(base_url, model):
    from importlib import import_module

    import httpx

    OpenAIChatCompletionClient = import_module("autogen_ext.models.openai").OpenAIChatCompletionClient

    from financial_report_rag.local_model import _endpoint
    host, port, _ = _endpoint(base_url)
    address = f'[{host}]' if ':' in host else host
    return OpenAIChatCompletionClient(
        model=model, base_url=f'http://{address}:{port}/v1', api_key='local-not-a-secret',
        model_info={'vision': False, 'function_calling': True, 'json_output': True,
                    'structured_output': False, 'family': 'unknown'},
        temperature=0, max_tokens=384, timeout=30, max_retries=0,
        http_client=httpx.AsyncClient(trust_env=False, follow_redirects=False,
                                      limits=httpx.Limits(max_keepalive_connections=0)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', type=Path)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--source-revision', required=True)
    parser.add_argument('--framework', choices=['langchain', 'autogen'], default='langchain')
    parser.add_argument('--base-url', default='http://127.0.0.1:18769')
    parser.add_argument('--model', required=True)
    parser.add_argument('--limit', type=int)
    args = parser.parse_args(argv)
    root = args.output_dir
    checkout = Path(__file__).resolve().parents[2]
    if (not root.is_absolute() or root.resolve().is_relative_to(checkout)
            or not args.source_revision.strip()):
        parser.error('Use a new absolute external output directory and explicit revision')
    raw = args.cases.read_bytes()
    payload = json.loads(raw)
    cases = payload['cases'] if isinstance(payload, dict) else payload
    if args.limit is not None:
        if not 1 <= args.limit <= len(cases):
            parser.error('Invalid case limit')
        cases = cases[:args.limit]
    import re
    if any(type(c.get('id')) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{1,160}', c['id'])
           for c in cases):
        parser.error('Case IDs must be filename-safe identifiers')
    from financial_report_rag.agent_workflow import (
        LangChainReviewer,
        local_chat_model,
        run_collaboration,
    )
    clients = []
    raw_responses: list[dict] = []
    if args.framework == 'langchain':
        worker_model = local_chat_model(base_url=args.base_url, model=args.model)
        verifier_model = local_chat_model(base_url=args.base_url, model=args.model)
        worker = LangChainReviewer(worker_model, audit=raw_responses.append)
        verifier = LangChainReviewer(verifier_model, audit=raw_responses.append)
    else:
        from financial_report_rag.autogen_compare import AutoGenReviewer
        clients = [_autogen_client(args.base_url, args.model) for _ in range(2)]
        worker, verifier = (AutoGenReviewer(client, audit=raw_responses.append) for client in clients)
    def baseline(case):
        return answer_question(case['question'], as_of=case['as_of'], market='a-share')
    def collaboration(case):
        raw_responses.clear()
        result = run_collaboration(case['question'], as_of=case['as_of'], market='a-share',
                                   worker=worker, verifier=verifier)
        with (root/f"responses-{case['id']}.json").open('x') as stream:
            json.dump(raw_responses, stream, ensure_ascii=False, indent=2)
        return result
    root.mkdir(parents=True, exist_ok=False)
    try:
        result = compare_cases(cases, variants={'baseline': baseline,
                                              args.framework: collaboration})
    finally:
        for client in clients:
            asyncio.run(client.close())
    result['provenance'].update(source_revision=args.source_revision,
                                input_sha256=hashlib.sha256(raw).hexdigest(),
                                framework=args.framework, model=args.model,
                                real_model=True, selected_case_ids=[c['id'] for c in cases])
    with (root/'results.json').open('x') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
    print(json.dumps({name: {k: v for k, v in row.items() if k not in ('cases','runs')}
                      for name, row in result['variants'].items()}, indent=2))


if __name__ == '__main__':
    main()
