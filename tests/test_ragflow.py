import io
import json
from unittest.mock import patch

import pytest

from financial_report_rag.ragflow import RAGFlowError, RAGFlowRetriever


def test_mock_retrieval_normalizes_citations():
    payload = {"code": 0, "data": {"chunks": [{"document_id": "doc-1",
               "document_name": "Annual report", "content": "Evidence",
               "page_num_int": [1, -1, "2"]}]}}
    with patch("financial_report_rag.ragflow.build_opener") as opener:
        opener.return_value.open.return_value = io.BytesIO(json.dumps(payload).encode())
        hits = RAGFlowRetriever("https://example.test", "secret", "dataset").retrieve("revenue")
        assert hits[0].pages == (1,)
        assert hits[0].source_id == "doc-1"
        assert opener.return_value.open.call_args.kwargs["timeout"] == 10


def test_errors_do_not_leak_key_or_body():
    with patch("financial_report_rag.ragflow.build_opener") as opener:
        opener.return_value.open.side_effect = OSError("secret internal address")
        with pytest.raises(RAGFlowError) as error:
            RAGFlowRetriever("https://example.test", "secret", "dataset").retrieve("x")
        assert "secret" not in str(error.value)


@pytest.mark.parametrize("url", ["", "file:///etc/passwd", "https://user:pass@host", "https://host/?key=x"])
def test_invalid_config(url):
    with pytest.raises(RAGFlowError):
        RAGFlowRetriever(url, "key", "dataset")


def test_timeout_bounded():
    with pytest.raises(RAGFlowError):
        RAGFlowRetriever("https://example.test", "key", "dataset", timeout=31)


@pytest.mark.parametrize("size", [2_000_000, 2_000_001])
def test_response_size_boundary(size):
    body = json.dumps({"code": 0, "data": {"chunks": []}}).encode()
    body += b" " * (size - len(body))
    with patch("financial_report_rag.ragflow.build_opener") as opener:
        opener.return_value.open.return_value = io.BytesIO(body)
        retriever = RAGFlowRetriever("https://example.test", "secret", "dataset")
        if size == 2_000_000:
            assert retriever.retrieve("revenue") == []
        else:
            with pytest.raises(RAGFlowError, match="Retrieval unavailable or invalid server response"):
                retriever.retrieve("revenue")
