"""Pinned CNINFO source profiles; no financial amounts or credentials."""

from typing import TypedDict


class ReportProfile(TypedDict):
    announcement_id: str
    company: str
    currency: str
    fiscal_period: str
    kind: str
    org_id: str
    pdf_page: int
    prior_column: int
    published: str
    sha256: str
    source_identity: str
    source_unit: str
    source_url: str
    stock_code: str
    title: str
    unit: str
    usage: str
    year: int


PROFILES: dict[str, ReportProfile] = {'000333-2023': {'announcement_id': '1219429374',
                 'company': '美的集团',
                 'currency': 'CNY',
                 'fiscal_period': 'FY2023',
                 'kind': 'full',
                 'org_id': '9900005965',
                 'pdf_page': 10,
                 'prior_column': 1,
                 'published': '2024-03-28',
                 'sha256': '22f4915d91ada74a37eab8d074aef4c15420f3b1a8b5f5bd5777c00f97d58b86',
                 'source_identity': 'cninfo:9900005965:1219429374',
                 'source_unit': '千元',
                 'source_url': 'https://static.cninfo.com.cn/finalpage/2024-03-28/1219429374.PDF',
                 'stock_code': '000333',
                 'title': '2023年年度报告',
                 'unit': 'mixed',
                 'usage': 'Public disclosure; issuer retains copyright; no redistribution '
                          'license asserted.',
                 'year': 2023},
 '000333-2024': {'announcement_id': '1222951181',
                 'company': '美的集团',
                 'currency': 'CNY',
                 'fiscal_period': 'FY2024',
                 'kind': 'full',
                 'org_id': '9900005965',
                 'pdf_page': 9,
                 'prior_column': 1,
                 'published': '2025-03-29',
                 'sha256': 'b17a9b9b84bca1d2a4e4a3cadc5dd5ba5c85e3f1fd2d758acd3315b5b040ecd9',
                 'source_identity': 'cninfo:9900005965:1222951181',
                 'source_unit': '千元',
                 'source_url': 'https://static.cninfo.com.cn/finalpage/2025-03-29/1222951181.PDF',
                 'stock_code': '000333',
                 'title': '2024年年度报告',
                 'unit': 'mixed',
                 'usage': 'Public disclosure; issuer retains copyright; no redistribution '
                          'license asserted.',
                 'year': 2024},
 '300750-2023': {'announcement_id': '1219313047',
                 'company': '宁德时代',
                 'currency': 'CNY',
                 'fiscal_period': 'FY2023',
                 'kind': 'full',
                 'org_id': 'GD165627',
                 'pdf_page': 7,
                 'prior_column': 2,
                 'published': '2024-03-16',
                 'sha256': '6081f0377617dddb82f900569d6458c278a7ab26697b34c87684188eac083471',
                 'source_identity': 'cninfo:GD165627:1219313047',
                 'source_unit': '万元',
                 'source_url': 'https://static.cninfo.com.cn/finalpage/2024-03-16/1219313047.PDF',
                 'stock_code': '300750',
                 'title': '2023年年度报告',
                 'unit': 'mixed',
                 'usage': 'Public disclosure; issuer retains copyright; no redistribution '
                          'license asserted.',
                 'year': 2023},
 '300750-2024': {'announcement_id': '1222806982',
                 'company': '宁德时代',
                 'currency': 'CNY',
                 'fiscal_period': 'FY2024',
                 'kind': 'full',
                 'org_id': 'GD165627',
                 'pdf_page': 9,
                 'prior_column': 1,
                 'published': '2025-03-15',
                 'sha256': 'b4f1713d7b821eb076c102711d177fe942ccc2bc8dd171ae5d7a95799a65b0ad',
                 'source_identity': 'cninfo:GD165627:1222806982',
                 'source_unit': '千元',
                 'source_url': 'https://static.cninfo.com.cn/finalpage/2025-03-15/1222806982.PDF',
                 'stock_code': '300750',
                 'title': '2024年年度报告',
                 'unit': 'mixed',
                 'usage': 'Public disclosure; issuer retains copyright; no redistribution '
                          'license asserted.',
                 'year': 2024},
 '600519-2023': {'announcement_id': '1219506510',
                 'company': '贵州茅台',
                 'currency': 'CNY',
                 'fiscal_period': 'FY2023',
                 'kind': 'full',
                 'org_id': 'gssh0600519',
                 'pdf_page': 5,
                 'prior_column': 1,
                 'published': '2024-04-03',
                 'sha256': '2125ff97a452ea79b0d784e2432f7d224b6aecc330b644b593477d69e22f4ed1',
                 'source_identity': 'cninfo:gssh0600519:1219506510',
                 'source_unit': '元',
                 'source_url': 'https://static.cninfo.com.cn/finalpage/2024-04-03/1219506510.PDF',
                 'stock_code': '600519',
                 'title': '贵州茅台2023年年度报告',
                 'unit': 'mixed',
                 'usage': 'Public disclosure; issuer retains copyright; no redistribution '
                          'license asserted.',
                 'year': 2023},
 '600519-2024': {'announcement_id': '1222993920',
                 'company': '贵州茅台',
                 'currency': 'CNY',
                 'fiscal_period': 'FY2024',
                 'kind': 'full',
                 'org_id': 'gssh0600519',
                 'pdf_page': 5,
                 'prior_column': 1,
                 'published': '2025-04-03',
                 'sha256': '5299f4940e2ce4e91084b73dc457d558b9d335fa76fbfee6227e4254eb7f4a30',
                 'source_identity': 'cninfo:gssh0600519:1222993920',
                 'source_unit': '元',
                 'source_url': 'https://static.cninfo.com.cn/finalpage/2025-04-03/1222993920.PDF',
                 'stock_code': '600519',
                 'title': '贵州茅台2024年年度报告',
                 'unit': 'mixed',
                 'usage': 'Public disclosure; issuer retains copyright; no redistribution '
                          'license asserted.',
                 'year': 2024}}
