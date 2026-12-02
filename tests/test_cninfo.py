"""Synthetic CNINFO responses only; no live network."""

import hashlib
import io
import json
from datetime import datetime
from typing import ClassVar
from urllib.parse import parse_qs

import pytest

from financial_report_rag import cninfo


class Response(io.BytesIO):
    status = 200
    headers: ClassVar[dict] = {}


def row(title="2023年年度报告", id="one", **changes):
    return dict(
        announcementId=id,
        announcementTitle=title,
        secCode="600001",
        secName="合成公司",
        orgId="synthetic-org",
        announcementTime=int(
            datetime.fromisoformat("2024-04-01T00:00:00+08:00").timestamp() * 1000
        ),
        adjunctUrl=f"finalpage/2024-04-01/{id}.PDF",
        adjunctType="PDF",
        **changes,
    )


def network(monkeypatch, payloads):
    calls = []

    class Opener:
        def open(self, request, timeout):
            calls.append(request)
            value = next(payloads)
            if isinstance(value, Exception):
                raise value
            return Response(value if isinstance(value, bytes) else json.dumps(value).encode())

    monkeypatch.setattr(cninfo, "build_opener", lambda *args: Opener())
    return calls


def security():
    return {
        "stockList": [
            {"code": "600001", "zwjc": "合成公司", "orgId": "synthetic-org", "category": "A股"}
        ]
    }


def test_discovery_keeps_variants_and_revision_identity(monkeypatch):
    titles = [
        "2023年年度报告",
        "2023年年度报告（修订版）",
        "2023年年度报告（更正版）",
        "2023年年度报告摘要",
        "2023年年度报告（英文版）",
        "关于2023年年度报告的更正公告",
        "2022年年度报告",
        "H股公告-2023年年度报告",
    ]
    rows = [row(t, str(i)) for i, t in enumerate(titles)]
    calls = network(
        monkeypatch,
        iter(
            [security(), {"totalAnnouncement": len(rows), "announcements": rows, "hasMore": False}]
        ),
    )
    records = cninfo.discover_reports("600001", 2023, as_of="2024-04-01")
    assert {r["kind"] for r in records} == {
        "full",
        "revised",
        "corrected",
        "summary",
        "english",
        "h_share",
    }
    assert len({r["source_identity"] for r in records}) == 6
    assert all(r["complete"] and r["org_id"] == "synthetic-org" for r in records)
    form = parse_qs(calls[1].data.decode(), keep_blank_values=True)
    assert calls[1].method == "POST"
    assert calls[1].full_url == "https://www.cninfo.com.cn/new/hisAnnouncement/query"
    assert form["stock"] == ["600001,synthetic-org"]
    assert form["category"] == ["category_ndbg_szsh"]
    assert form["pageSize"] == ["30"]


@pytest.mark.parametrize(
    "code,year,cutoff",
    [
        ("abc", 2023, "2024-01-01"),
        ("６００００１", 2023, "2024-01-01"),
        ("600001", True, "2024-01-01"),
        ("600001", 2023, "20240101"),
        ("600001", 2023, "2022-12-31"),
    ],
)
def test_invalid_inputs(code, year, cutoff):
    with pytest.raises(ValueError):
        cninfo.discover_reports(code, year, as_of=cutoff)


def test_pagination_failure_never_returns_partial(monkeypatch):
    network(
        monkeypatch,
        iter(
            [
                security(),
                {
                    "totalAnnouncement": 31,
                    "announcements": [row(id=str(i)) for i in range(30)],
                    "hasMore": True,
                },
                OSError("synthetic outage"),
            ]
        ),
    )
    with pytest.raises(cninfo.DiscoveryError, match="incomplete"):
        cninfo.discover_reports("600001", 2023, as_of="2024-12-31")


def test_cutoff_and_issuer_filter(monkeypatch):
    rows = [
        row(),
        {**row(id="future"), "announcementTime": 1735689600000},
        {**row(id="wrong"), "orgId": "other"},
    ]
    network(monkeypatch, iter([security(), {"totalAnnouncement": 3, "announcements": rows}]))
    assert len(cninfo.discover_reports("600001", 2023, as_of="2024-04-01")) == 1


def record():
    return {
        "company": "合成公司",
        "stock_code": "600001",
        "year": 2023,
        "fiscal_period": "FY2023",
        "published": "2024-04-01",
        "title": "2023年年度报告",
        "announcement_id": "one",
        "source_identity": "cninfo:synthetic-org:one",
        "org_id": "synthetic-org",
        "source_url": "https://static.cninfo.com.cn/finalpage/one.PDF",
        "kind": "full",
    }


def test_acquisition_is_unique_and_preserves_mixed_units(monkeypatch, tmp_path):
    pdf = b"%PDF-1.7\nsynthetic fixture"
    network(monkeypatch, iter([pdf, pdf]))
    p, manifest = cninfo.acquire_report(record(), root=tmp_path)
    q, _ = cninfo.acquire_report(record(), root=tmp_path)
    assert p != q and p.read_bytes() == pdf
    assert manifest["unit"] == "mixed" and manifest["currency"] == "CNY"
    assert manifest["sha256"] == hashlib.sha256(pdf).hexdigest()
    assert json.loads(p.with_name("manifest.json").read_text()) == manifest


@pytest.mark.parametrize(
    "url",
    [
        "http://static.cninfo.com.cn/a.pdf",
        "https://evil.test/a.pdf",
        "https://www.cninfo.com.cn@evil.test/a.pdf",
        "https://static.cninfo.com.cn:444/a.pdf",
    ],
)
def test_acquisition_rejects_unsafe_url(url, tmp_path):
    with pytest.raises(ValueError):
        cninfo.acquire_report({**record(), "source_url": url}, root=tmp_path)


@pytest.mark.parametrize("body", [b"<html>blocked</html>", b"%PDF-" + b"x" * 30_000_000])
def test_pdf_bounds(monkeypatch, tmp_path, body):
    network(monkeypatch, iter([body]))
    with pytest.raises(ValueError):
        cninfo.acquire_report(record(), root=tmp_path)
    assert not list(tmp_path.iterdir())


def test_redirect_handler_rejects_redirect():
    with pytest.raises(ValueError):
        cninfo.NoRedirect().redirect_request(None, None, 302, "", {}, "https://evil.test")


def test_complete_second_page(monkeypatch):
    calls = network(
        monkeypatch,
        iter(
            [
                security(),
                {
                    "totalAnnouncement": 31,
                    "announcements": [row(id=str(i)) for i in range(30)],
                    "hasMore": True,
                },
                {"totalAnnouncement": 31, "announcements": [row(id="last")], "hasMore": False},
            ]
        ),
    )
    results = cninfo.discover_reports("600001", 2023, as_of="2024-12-31")
    assert len(results) == 31
    assert parse_qs(calls[-1].data.decode())["pageNum"] == ["2"]


@pytest.mark.parametrize(
    "payload",
    [
        {"totalAnnouncement": 2, "announcements": [row()], "hasMore": False},
        {"totalAnnouncement": 1, "announcements": []},
        {"announcements": [row()]},
        {"totalAnnouncement": 2, "announcements": [row(), row()]},
    ],
)
def test_inconsistent_pages_fail_closed(monkeypatch, payload):
    network(monkeypatch, iter([security(), payload]))
    with pytest.raises(cninfo.DiscoveryError):
        cninfo.discover_reports("600001", 2023, as_of="2024-12-31")


def test_acquisition_rejects_summary(tmp_path):
    with pytest.raises(ValueError):
        cninfo.acquire_report({**record(), "kind": "summary"}, root=tmp_path)


def test_ambiguous_security_fails(monkeypatch):
    payload = security()
    payload["stockList"].append({**payload["stockList"][0], "orgId": "another-org"})
    network(monkeypatch, iter([payload]))
    with pytest.raises(cninfo.DiscoveryError):
        cninfo.discover_reports("600001", 2023, as_of="2024-12-31")


@pytest.mark.parametrize('git_marker', ['directory', 'worktree-file'])
def test_acquisition_rejects_repository_tree_before_network(tmp_path, monkeypatch, git_marker):
    repository = tmp_path / 'repository'
    repository.mkdir()
    marker = repository / '.git'
    if git_marker == 'directory':
        marker.mkdir()
        (marker / 'HEAD').write_text('ref: refs/heads/main')
    else:
        marker.write_text('gitdir: /synthetic/worktree')
    monkeypatch.setattr(cninfo, '_read', lambda *a, **k: pytest.fail('network before path guard'))
    with pytest.raises(ValueError, match='outside the source repository'):
        cninfo.acquire_report(record(), root=repository / 'data' / 'reports')
