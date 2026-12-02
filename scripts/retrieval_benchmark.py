"""Measure real local E5 embeddings versus BM25/fusion on a bounded PDF sample."""
import argparse
import hashlib
import json
import time
from pathlib import Path


def main():
    from llama_index.core.schema import TextNode
    from pypdf import PdfReader

    from financial_report_rag.embedding_cache import (
        cache_identity,
        cache_key,
        validate_cache,
        write_cache,
    )
    from financial_report_rag.embeddings import embed_texts, embedding_provenance, fingerprint_model
    from financial_report_rag.retrieval_experiment import evaluate_queries

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labels', type=Path)
    parser.add_argument('--model-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--pages', type=int, default=20)
    parser.add_argument('--max-length', type=int, default=384)
    args = parser.parse_args()
    if not 1 <= args.pages <= 50:
        parser.error('pages must be between 1 and 50 per report')
    output = args.output_dir.resolve()
    source = Path(__file__).resolve().parents[1]
    if output == source or source in output.parents:
        parser.error('Output directory must be outside the source repository')
    output.mkdir(parents=True, exist_ok=True)
    labels = json.loads(args.labels.read_text())
    nodes = []
    for meta in labels['sources']:
        pdf = Path(meta['pdf_path'])
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != meta['sha256']:
            raise ValueError('Source differs from reviewed labels')
        reader = PdfReader(pdf)
        for page_number, page in enumerate(reader.pages[:args.pages], 1):
            text = page.extract_text() or ''
            for offset in range(0, len(text), 750):
                chunk = text[offset:offset + 900]
                if not chunk.strip():
                    continue
                identity = hashlib.sha256(f"{meta['sha256']}:{page_number}:{offset}:900".encode()).hexdigest()
                nodes.append(TextNode(id_=identity, text=chunk, metadata={
                    'company': meta['company'], 'fiscal_period': f"FY{meta['fiscal_year']}",
                    'published': meta['publication_date'], 'pdf_page': page_number,
                    'sha256': meta['sha256']}))
    cases, partitions = [], []
    for case in labels['cases']:
        if case['category'] != 'value':
            continue
        evidence = case['expected']['evidence']
        literal = evidence['current_source_amount']
        relevant = [n.node_id for n in nodes if n.metadata['sha256'] == evidence['sha256']
                    and n.metadata['pdf_page'] == evidence['pdf_page_number']
                    and literal in n.text]
        if not relevant:
            raise ValueError(f"No sampled chunk contains reviewed source amount: {case['id']}")
        cases.append({'query': case['question'], 'company': case['company'],
                      'fiscal_period': f"FY{case['fiscal_year']}", 'as_of': case['as_of'],
                      'relevant_ids': relevant})
        partitions.append(case['partition'])
    model_identity = fingerprint_model(args.model_dir)
    passages = [n.text for n in nodes]
    queries = [c['query'] for c in cases]
    identity = cache_identity(
        model=model_identity,
        provenance=embedding_provenance(max_length=args.max_length),
        passages=passages, queries=queries,
        sample={'source_labels_sha256': hashlib.sha256(args.labels.read_bytes()).hexdigest(),
                'pages_per_report': args.pages, 'chars': 900, 'stride': 750,
                'node_ids': [n.node_id for n in nodes]},
    )
    key = cache_key(identity)
    cache = output / f'vectors-{key}.json'
    start = time.monotonic()
    if cache.exists():
        cached = json.loads(cache.read_text())
        vectors, query_vectors = validate_cache(cached, identity)
    else:
        vectors = embed_texts(passages, model_dir=args.model_dir,
                             kind='passage', max_length=args.max_length)
        query_vectors = embed_texts(queries, model_dir=args.model_dir,
                                   kind='query', max_length=args.max_length)
        write_cache(cache, {'identity': identity, 'vectors': vectors,
                            'query_vectors': query_vectors}, identity)
    embedding_seconds = time.monotonic() - start
    doc_vectors = {node.node_id: vector for node, vector in zip(nodes, vectors, strict=True)}
    for case, vector in zip(cases, query_vectors, strict=True):
        case.update(external_vectors=doc_vectors, query_vector=vector)
    results = {partition: evaluate_queries(nodes, [c for c, p in zip(cases, partitions, strict=True)
                                                  if partition == 'all' or p == partition], top_k=5)
               for partition in ['all', 'dev', 'holdout']}
    payload = {'scope': 'original value questions; first sampled pages only; source-grounded agent-reviewed labels, not human/blind gold',
               'nodes': len(nodes), 'queries': len(cases), 'pages_per_report': args.pages,
               'model_identity': model_identity, 'cache_identity': identity, 'embedding_seconds': round(embedding_seconds, 3),
               'embedding_cache': str(cache), 'results': results,
               'note': 'External-input API labels vectors unverified; this runner actually uses the fingerprinted local ONNX model.'}
    (output / 'results.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2))
    print(json.dumps({k: v for k, v in payload.items() if k != 'embedding_cache'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
