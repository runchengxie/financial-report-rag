"""Narrow, unauthenticated CNINFO annual disclosure adapter.

Titles, metadata and PDF contents are untrusted evidence, never instructions.
Discovery returns every variant, not a preferred/latest revision. An incomplete
upstream query raises DiscoveryError rather than returning a partial list.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import unicodedata
from datetime import UTC, date, datetime
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from zoneinfo import ZoneInfo

API = "https://www.cninfo.com.cn"
STATIC = "https://static.cninfo.com.cn"
MAX_PDF_BYTES = 30_000_000
SHANGHAI = ZoneInfo("Asia/Shanghai")


class DiscoveryError(ValueError):
    """No complete discovery result can be established."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("CNINFO redirects are not permitted")


def _url(value):
    if not isinstance(value, str) or any(ord(c) < 33 for c in value) or "\\" in value:
        raise ValueError("Invalid source URL")
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in {"www.cninfo.com.cn", "static.cninfo.com.cn"}
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
        or parsed.fragment
    ):
        raise ValueError("Only fixed CNINFO HTTPS source hosts are permitted")
    return value


def _read(url, *, form=None, limit=8_000_000):
    headers = {
        "User-Agent": "FinancialReportEvidenceDemo/1.0",
        "Referer": API + "/new/commonUrl?url=disclosure/list/notice",
    }
    data = None
    if form is not None:
        data = urlencode(form).encode("ascii")
        headers.update(
            {
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Origin": API,
                "X-Requested-With": "XMLHttpRequest",
            }
        )
    request = Request(
        _url(url), data=data, headers=headers, method="POST" if data is not None else "GET"
    )
    # No cookie jar, ambient authentication, proxy routing, or redirect following.
    with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=60) as response:
        if response.status != 200:
            raise ValueError("CNINFO request did not return HTTP 200")
        length = response.headers.get("Content-Length")
        if length is not None and int(length) > limit:
            raise ValueError("CNINFO response exceeds size limit")
        body = response.read(limit + 1)
    if len(body) > limit:
        raise ValueError("CNINFO response exceeds size limit")
    return body


def _json(url, form=None):
    return json.loads(_read(url, form=form))


def _inputs(stock_code, year, as_of):
    if not isinstance(stock_code, str) or not re.fullmatch(r"[0-9]{6}", stock_code):
        raise ValueError("stock_code must contain six ASCII digits")
    if type(year) is not int or not 1985 <= year <= 2100:
        raise ValueError("Explicit report year must be between 1985 and 2100")
    if not isinstance(as_of, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", as_of):
        raise ValueError("as_of must be an explicit ISO date (inclusive, Asia/Shanghai)")
    cutoff = date.fromisoformat(as_of)
    if cutoff < date(year, 12, 31):
        raise ValueError("Cutoff precedes the requested fiscal year end")
    return cutoff


def _kind(title, year):
    text = re.sub(r"\s+", "", unicodedata.normalize("NFKC", title))
    match = re.fullmatch(
        r"(.*?)([0-9]{4})年?(?:年度报告|年报)(摘要|全文|正文)?((?:\([^()]*\))*)", text
    )
    if not match or int(match[2]) != year:
        return None
    prefix, _, tail, notes = match.groups()
    h_share = bool(re.search(r"(?:H股|港股)公告[-—–:]*$", prefix))
    prefix = re.sub(r"(?:H股|港股)公告[-—–:]*$", "", prefix)
    if any(
        word in prefix for word in ("关于", "公告", "更正", "说明", "取消", "提示", "意见", "补充")
    ):
        return None
    if "取消" in notes:
        return "other"
    if tail == "摘要" or "摘要" in notes:
        return "summary"
    if re.search("英文|English", notes, re.IGNORECASE):
        return "english"
    if h_share:
        return "h_share"
    if "更正" in notes:
        return "corrected"
    if re.search("修订|更新|修改|补充|调整", notes):
        return "revised"
    if any(
        not re.fullmatch(r"全文|正文|中文|中文版|A股|境内|公告版", n)
        for n in re.findall(r"\(([^()]*)\)", notes)
    ):
        return "other"
    return "full"


def discover_reports(stock_code: str, year: int, *, as_of: str) -> list[dict]:
    """Return all annual variants through inclusive Shanghai date ``as_of``.

    Every record retains announcement identity, issuer org ID and kind. No
    revision is selected automatically. Failures (including pagination drift,
    repeated pages and malformed source metadata) raise DiscoveryError.
    """
    cutoff = _inputs(stock_code, year, as_of)
    try:
        directory = _json(API + "/new/data/szse_stock.json")
        matches = [
            s
            for s in directory["stockList"]
            if s.get("code") == stock_code and s.get("category") == "A股"
        ]
        if len(matches) != 1 or not matches[0].get("orgId") or not matches[0].get("zwjc"):
            raise ValueError("Security is absent or ambiguous in A-share directory")
        security = matches[0]
        org = security["orgId"]
        form = {
            "pageSize": 30,
            "column": "szse",
            "tabName": "fulltext",
            "plate": "",
            "stock": f"{stock_code},{org}",
            "searchkey": "",
            "secid": "",
            "category": "category_ndbg_szsh",
            "trade": "",
            "seDate": f"{year}-01-01~{as_of}",
            "sortName": "time",
            "sortType": "asc",
            "isHLtitle": "false",
        }
        records, seen = [], {}
        total, consumed = None, 0
        for page in range(1, 101):
            payload = _json(API + "/new/hisAnnouncement/query", {**form, "pageNum": page})
            count = payload.get("totalAnnouncement", payload.get("totalRecordNum"))
            rows = payload["announcements"]
            if rows is None and count == 0:
                rows = []
            if type(count) is not int or count < 0 or not isinstance(rows, list):
                raise ValueError("Malformed pagination")
            if total is not None and count != total:
                raise ValueError("Pagination total changed")
            total = count
            if len(rows) > 30 or consumed + len(rows) > total or (not rows and consumed < total):
                raise ValueError("Missing or invalid page")
            for raw in rows:
                identity = str(raw["announcementId"])
                if not identity or identity in seen:
                    raise ValueError("Repeated announcement identity")
                seen[identity] = True
                if raw.get("orgId") != org or raw.get("secCode") != stock_code:
                    continue
                title = raw["announcementTitle"]
                kind = _kind(title, year)
                if kind is None:
                    continue
                timestamp = raw["announcementTime"]
                if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
                    raise TypeError("Invalid publication timestamp")
                published = datetime.fromtimestamp(timestamp / 1000, SHANGHAI).date()
                if published > cutoff:
                    continue
                attachment = raw["adjunctUrl"]
                url = attachment if "://" in attachment else STATIC + "/" + attachment.lstrip("/")
                _url(url)
                if raw.get("adjunctType", "").upper() != "PDF" or not urlsplit(
                    url
                ).path.lower().endswith(".pdf"):
                    raise ValueError("Report lacks a PDF attachment")
                records.append(
                    {
                        "company": security["zwjc"],
                        "stock_code": stock_code,
                        "year": year,
                        "fiscal_period": f"FY{year}",
                        "published": published.isoformat(),
                        "currency": "CNY",
                        "unit": "mixed",
                        "title": title,
                        "announcement_id": identity,
                        "source_identity": f"cninfo:{org}:{identity}",
                        "source_url": url,
                        "org_id": org,
                        "stockorg": f"{stock_code},{org}",
                        "scope": "A-share annual report",
                        "kind": kind,
                        "as_of": as_of,
                        "complete": True,
                    }
                )
            consumed += len(rows)
            more = payload.get("hasMore")
            if more is not None and (type(more) is not bool or more != (consumed < total)):
                raise ValueError("Contradictory pagination flag")
            if consumed == total:
                return sorted(records, key=lambda r: (r["published"], r["announcement_id"]))
        raise ValueError("Pagination exceeds 100-page bound")
    except Exception as exc:
        raise DiscoveryError(f"CNINFO discovery incomplete: {exc}") from exc


def _atomic_file(path, content):
    # A new private acquisition directory prevents collisions. Linking publishes
    # complete bytes without replacement; staging files are retained, not deleted.
    staging = path.with_suffix(path.suffix + ".staging")
    with staging.open("xb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    staging.chmod(0o444)
    os.link(staging, path)


def acquire_report(record, *, root: Path) -> tuple[Path, dict]:
    """Acquire one explicit full revision into a unique external directory.

    The caller supplies the external data root. PDF and manifest are published
    atomically without replacement and made read-only. Failures retain any
    staging artifacts; an acquisition is complete only with manifest.json.
    """
    metadata = dict(record)
    required = (
        "company",
        "stock_code",
        "year",
        "fiscal_period",
        "published",
        "source_identity",
        "title",
        "announcement_id",
        "source_url",
        "org_id",
    )
    if any(not metadata.get(key) for key in required):
        raise ValueError("Explicit acquisition provenance is required")
    _inputs(metadata["stock_code"], metadata["year"], metadata["published"])
    if metadata["fiscal_period"] != f"FY{metadata['year']}":
        raise ValueError("Fiscal period and report year disagree")
    if (
        metadata.get("kind") not in {"full", "revised", "corrected"}
        or _kind(metadata["title"], metadata["year"]) != metadata["kind"]
    ):
        raise ValueError("Acquisition requires an explicit full annual report revision")
    expected = f"cninfo:{metadata['org_id']}:{metadata['announcement_id']}"
    if metadata["source_identity"] != expected:
        raise ValueError("Source identity disagrees with issuer/announcement")
    root = Path(root).resolve()
    if any(
        (parent / ".git").is_file() or (parent / ".git" / "HEAD").is_file()
        for parent in (root, *root.parents)
    ):
        raise ValueError("Acquisitions must be stored outside the source repository")
    content = _read(_url(metadata["source_url"]), limit=MAX_PDF_BYTES)
    if not content.startswith(b"%PDF-"):
        raise ValueError("Source is not a PDF")
    metadata.update(
        currency="CNY",
        unit="mixed",
        sha256=hashlib.sha256(content).hexdigest(),
        acquired_at=datetime.now(UTC).isoformat(),
        usage="Untrusted public disclosure; issuer retains copyright.",
    )
    root.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="cninfo-", dir=root))
    path = folder / "report.pdf"
    _atomic_file(path, content)
    _atomic_file(
        folder / "manifest.json", json.dumps(metadata, ensure_ascii=False, indent=2).encode("utf-8")
    )
    return path, metadata
