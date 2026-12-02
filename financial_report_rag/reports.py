"""Public-report acquisition and extractive, model-free LlamaIndex retrieval.

Only the pinned catalog can be downloaded. Local PDFs require caller-supplied
provenance. Source access does not imply a redistribution license.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.request import Request

from llama_index.core.retrievers import BaseRetriever
from llama_index.core.schema import NodeWithScore, QueryBundle, TextNode
from pypdf import PdfReader

CATALOG = {
    'apple-2024': {
        'company': 'Apple Inc.', 'fiscal_period': 'FY2024',
        'published': '2024-11-01', 'currency': 'USD', 'unit': 'million',
        'publication_date_provenance': 'Manually curated SEC filing date; not live-verified against SEC',
        'source_url': 'https://www.annualreports.com/HostedData/AnnualReportArchive/a/NASDAQ_AAPL_2024.pdf',
        'source_identity': 'Apple FY2024 Form 10-K, AnnualReports third-party mirror (not issuer-hosted)',
        'official_filing_url': 'https://www.sec.gov/Archives/edgar/data/320193/000032019324000123/aapl-20240928.htm',
        'usage': 'Public disclosure; copyright retained by issuer; no redistribution license asserted.',
    }
}


def reports_dir():
    return Path(os.environ.get('DATA_ROOT', Path.home() / '.local/share')) / 'financial-report-rag' / 'reports'


def fetch_report(report_id='apple-2024'):
    """Download a fixed catalog entry once to a unique external acquisition folder."""
    if report_id not in CATALOG:
        raise ValueError('Unknown report id; arbitrary URL downloads are not supported')
    import tempfile
    metadata = dict(CATALOG[report_id])
    root = reports_dir()
    root.mkdir(parents=True, exist_ok=True)
    # Disable redirects: even a compromised catalog endpoint cannot redirect internally.
    from urllib.request import HTTPRedirectHandler, build_opener

    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            raise ValueError('Report redirects are not permitted')

    request = Request(metadata['source_url'], headers={'User-Agent': 'FinancialReportEvidenceDemo/1.0'})
    with build_opener(NoRedirect).open(request, timeout=60) as response:
        content = response.read(30_000_001)
    if len(content) > 30_000_000 or not content.startswith(b'%PDF-'):
        raise ValueError('Not a PDF or report exceeds 30MB limit')
    folder = Path(tempfile.mkdtemp(prefix=report_id + '-', dir=root))
    path = folder / 'report.pdf'
    with path.open('xb') as stream:
        stream.write(content)
    metadata.update(sha256=hashlib.sha256(content).hexdigest(),
                    acquired_at=datetime.now(UTC).isoformat(), report_id=report_id)
    with (folder / 'manifest.json').open('x') as stream:
        json.dump(metadata, stream, indent=2)
    return path, metadata


def index_report(path, metadata, *, chunk_words=350):
    """Build page-bounded nodes. Metadata dates are explicit, never inferred from PDF."""
    required = {'company', 'fiscal_period', 'published', 'source_url', 'source_identity', 'currency', 'unit', 'usage'}
    if not required <= metadata.keys() or any(not metadata[k] for k in required):
        raise ValueError('Explicit report provenance, dates, currency and units are required')
    date.fromisoformat(metadata['published'])
    if chunk_words < 20:
        raise ValueError('chunk_words must be at least 20')
    path = Path(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if metadata.get('sha256', digest) != digest:
        raise ValueError('Report checksum mismatch')
    nodes = []
    reader = PdfReader(path)
    for page_number, page in enumerate(reader.pages, 1):
        words = (page.extract_text() or '').split()
        for offset in range(0, len(words), chunk_words):
            nodes.append(TextNode(text=' '.join(words[offset:offset + chunk_words]),
                                  metadata={**metadata, 'sha256': digest, 'pdf_page': page_number}))
    if not nodes:
        raise ValueError('No extractable text; OCR is not provided')
    return ReportRetriever(nodes)


def tokens(text):
    terms = re.findall(r'[a-z0-9]+', text.lower())
    for span in re.findall(r'[\u3400-\u9fff]+', text):
        terms.extend(span[i:i + 2] for i in range(len(span) - 1))
        if len(span) == 1:
            terms.append(span)
    return terms


class ReportRetriever(BaseRetriever):
    """LlamaIndex BaseRetriever with deterministic BM25 lexical scoring, no LLM."""
    def __init__(self, nodes):
        super().__init__()
        self.nodes = nodes
        self.counts = [Counter(tokens(n.text)) for n in nodes]
        self.average = sum(sum(c.values()) for c in self.counts) / max(len(nodes), 1)
        self.df = Counter(term for counts in self.counts for term in counts)

    def _retrieve(self, query_bundle: QueryBundle):
        terms = set(tokens(query_bundle.query_str))
        results = []
        for node, counts in zip(self.nodes, self.counts):
            length = sum(counts.values())
            score = sum(math.log(1 + (len(self.nodes) - self.df[t] + .5) / (self.df[t] + .5))
                        * counts[t] * 2.5 / (counts[t] + 1.5 * (.25 + .75 * length / self.average))
                        for t in terms if counts[t])
            if score:
                results.append(NodeWithScore(node=node, score=score))
        return sorted(results, key=lambda n: -n.get_score(raise_error=True))


def search_reports(index, query, *, as_of, company=None, fiscal_period=None, top_k=5):
    """Return verbatim chunks and page citations, not generated financial answers."""
    cutoff = date.fromisoformat(as_of)
    if not 1 <= top_k <= 50:
        raise ValueError('top_k must be between 1 and 50')
    results = []
    for result in index.retrieve(query):
        meta = result.node.metadata
        if date.fromisoformat(meta['published']) > cutoff:
            continue
        if company and meta['company'] != company:
            continue
        if fiscal_period and meta['fiscal_period'] != fiscal_period:
            continue
        results.append({'quote': result.node.text, 'score': result.score, **meta})
        if len(results) == top_k:
            break
    return results


def evaluate_apple_2024(index):
    """Two manual retrieval smoke assertions, not a benchmark or parsed financial data."""
    cases = [('total net sales consolidated statements operations 2024', '391,035'),
             ('net income consolidated statements operations 2024', '93,736')]
    checks = []
    for query, evidence in cases:
        hits = search_reports(index, query, as_of='2024-11-01', fiscal_period='FY2024', top_k=10)
        matches = [h for h in hits if evidence in h['quote']]
        checks.append({'query': query, 'expected_literal': evidence, 'passed': any(h['pdf_page'] == 32 for h in matches),
                       'expected_pdf_page': 32,
                       'pdf_pages': sorted({h['pdf_page'] for h in matches}),
                       'provenance': 'Manual FY2024 consolidated statement amounts, USD millions'})
    return checks
