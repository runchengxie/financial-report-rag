"""Optional RAGFlow REST retrieval. Mock-tested; not real-server verified."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class RAGFlowError(RuntimeError):
    """Sanitized backend failure (never includes credentials or response bodies)."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@dataclass(frozen=True)
class Citation:
    source_id: str
    document: str
    text: str
    pages: tuple[int, ...] = ()


class RAGFlowRetriever:
    def __init__(self, base_url: str, api_key: str, dataset_id: str, timeout: float = 10):
        parsed = urlsplit(base_url)
        if (parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username or parsed.password or parsed.query or parsed.fragment):
            raise RAGFlowError("Invalid server configuration")
        if not api_key.strip() or not dataset_id.strip() or not 0 < timeout <= 30:
            raise RAGFlowError("Invalid server configuration")
        self._url = base_url.rstrip("/") + "/api/v1/retrieval"
        self._key = api_key
        self._dataset = dataset_id
        self._timeout = timeout

    @classmethod
    def from_env(cls):
        return cls(os.environ.get("RAGFLOW_BASE_URL", ""),
                   os.environ.get("RAGFLOW_API_KEY", ""),
                   os.environ.get("RAGFLOW_DATASET_ID", ""))

    def retrieve(self, question: str) -> list[Citation]:
        if not question.strip() or len(question) > 4000:
            raise RAGFlowError("Question must contain 1–4000 characters")
        request = Request(self._url, data=json.dumps({
            "question": question, "dataset_ids": [self._dataset], "top_k": 5,
        }).encode(), headers={"Authorization": "Bearer " + self._key,
                              "Content-Type": "application/json"}, method="POST")
        try:
            with build_opener(_NoRedirect()).open(request, timeout=self._timeout) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError
            payload = json.loads(raw)
            if payload.get("code") != 0:
                raise ValueError
            chunks = payload["data"]["chunks"]
            if not isinstance(chunks, list):
                raise TypeError
            citations = []
            for chunk in chunks:
                source = chunk.get("document_id")
                text = chunk.get("content")
                if not isinstance(source, str) or not isinstance(text, str):
                    raise TypeError
                pages = chunk.get("page_num_int", [])
                citations.append(Citation(source, str(chunk.get("document_name", source)),
                                          text, tuple(p for p in pages
                                                      if type(p) is int and p > 0)))
            return citations
        except (HTTPError, URLError, TimeoutError, OSError, ValueError,
                KeyError, TypeError, AttributeError):
            raise RAGFlowError("Retrieval unavailable or invalid server response") from None
