"""Pure formatting and shared evidence presentation; no retrieval or model calls."""
from decimal import Decimal, DecimalException, localcontext
from urllib.parse import urlsplit


def format_value(value, unit):
    try:
        with localcontext() as ctx:
            ctx.prec = 80
            number = Decimal(str(value))
            if not number.is_finite():
                return "不可用"
            if unit == "USD million":
                number /= 100
                suffix = "亿美元"
            else:
                suffix = {"percent": "%", "USD": "美元"}.get(unit, str(unit))
            return f"{number:,.2f}{suffix}"
    except (DecimalException, ValueError, TypeError):
        return "不可用"


def safe_url(value):
    try:
        parsed = urlsplit(str(value))
        return str(value) if parsed.scheme in {"https", "http"} and parsed.hostname and not parsed.username else None
    except ValueError:
        return None


def details(st, result):
    with st.expander("技术详情", expanded=False):
        st.json(result)


def evidence_card(st, evidence, label="引用证据"):
    with st.container(border=True):
        st.markdown(f"**{label} · {evidence.get('fiscal_period', '')}**")
        st.caption(f"发布日期：{evidence.get('published', '未提供')} · PDF 页码：{evidence.get('pdf_page', '不适用')}")
        url = safe_url(evidence.get("url", evidence.get("source_url", "")))
        if url:
            st.link_button("查看来源报告", url)
        else:
            st.caption("来源：合成示例" if evidence.get("synthetic") else "来源链接未提供")
        if evidence.get("source_identity"):
            st.text(evidence["source_identity"])
        if evidence.get("publication_date_provenance"):
            st.caption("发布日期依据：人工整理的 SEC 申报日期，未经在线实时核验。")
        if evidence.get("basis"):
            st.caption("比较年度采用 FY2024 报告列示口径，并非原年度首次披露。")
        with st.expander("查看原文摘录", expanded=False):
            st.text(evidence.get("quote", evidence.get("text", "未提供摘录")))


def metric_card(st, answer, synthetic=False):
    st.info("合成数据 · 非真实财务披露" if synthetic else "真实报告 · 受限表格解析结果")
    year = answer.get("year", 2024)
    name = {"revenue": "营业收入", "net_income": "净利润"}.get(answer.get("metric"), "指标")
    growth = answer.get("unit") == "percent"
    st.metric(f"FY{year} {name}" + ("同比增长率" if growth else ""), format_value(answer.get("value"), answer.get("unit", "")))
    if growth:
        st.caption(f"计算：(FY{year} 本期值 − FY{year - 1} 上期值) ÷ FY{year - 1} 上期值 × 100%；两期引用见下方。")
    for citation in answer.get("citations", []):
        amount = citation.get("display_amount", citation.get("value"))
        if amount is not None:
            unit = "USD million" if not synthetic else f"{citation.get('currency', '')} {citation.get('unit', '')}"
            st.caption(f"{citation.get('fiscal_period', '')}：{format_value(amount, unit)}")
        evidence_card(st, citation)
