"""Chinese-only evidence demo. Run with streamlit run financial_report_rag/ui.py."""
from datetime import date

from financial_report_rag.presentation import details, evidence_card, metric_card


def main():
    import streamlit as st

    st.set_page_config(page_title="财报证据演示", layout="wide")
    st.title("财报证据演示")
    st.warning("研究演示，非投资建议。合成数据与真实报告检索严格分开。")
    synthetic, reports, remote = st.tabs(["合成收入 / 增长", "真实报告证据", "可选 RAGFlow"])
    with synthetic:
        st.warning("合成数据 · 非真实财务披露 · 非真实 SQL 财务事实")
        st.caption("仅验证离线收入与增长计算工作流。")
        render_synthetic(st)
    with reports:
        st.info("真实报告证据与受限财务表解析；比较年度按本报告发布日期可见。")
        st.caption("首次加载将下载固定目录中的 Apple 2024 报告，保存于 DATA_ROOT。")
        if st.button("下载并索引固定报告"):
            try:
                from financial_report_rag.reports import fetch_report, index_report
                path, metadata = fetch_report("apple-2024")
                st.session_state["report_index"] = index_report(path, metadata)
                st.session_state["report_path"] = path
                st.session_state["report_metadata"] = metadata
                st.session_state.pop("fact_result", None)
                st.session_state.pop("search_hits", None)
                st.success("报告索引已就绪")
            except Exception:  # noqa: BLE001 -- UI boundary masks backend secrets.
                st.error("报告加载失败；请检查服务端配置与网络。详细错误不在界面展示。")
        query = st.text_input("报告检索问题")
        as_of = st.date_input("证据截止日期", value=date.today())
        search_key = (query, as_of.isoformat())
        if st.session_state.get("search_key") != search_key:
            st.session_state.pop("search_hits", None)
        if st.button("检索真实报告"):
            st.session_state.pop("search_hits", None)
            if "report_index" not in st.session_state:
                st.warning("请先下载并索引报告。")
            elif not query.strip():
                st.warning("请输入检索问题。")
            else:
                try:
                    from financial_report_rag.reports import search_reports
                    hits = search_reports(st.session_state["report_index"], query,
                                          as_of=as_of.isoformat())
                    if not hits:
                        st.info("无符合截止日期的证据；不生成答案。")
                    st.session_state["search_key"] = search_key
                    st.session_state["search_hits"] = hits
                except Exception:  # noqa: BLE001 -- UI boundary masks backend secrets.
                    st.error("检索失败；未生成答案。")
        for hit in st.session_state.get("search_hits", []):
            evidence_card(st, hit)
            details(st, hit)
        metric = st.selectbox("真实财务指标", ["revenue", "net_income"],
                              format_func=lambda x: {"revenue": "营业收入", "net_income": "净利润"}[x])
        operation = st.selectbox("财务分析方式", ["value", "growth"],
                                 format_func=lambda x: {"value": "查询数值", "growth": "同比增长"}[x])
        fact_key = (metric, operation, as_of.isoformat())
        if st.session_state.get("fact_key") != fact_key:
            st.session_state.pop("fact_result", None)
        if st.button("查询 / 计算真实财务指标"):
            st.session_state.pop("fact_result", None)
            try:
                from financial_report_rag.facts import build_facts_graph, ingest_facts
                db = ingest_facts(st.session_state["report_path"], st.session_state["report_metadata"])
                result = build_facts_graph(db, st.session_state["report_index"]).invoke({
                    "metric": metric, "year": 2024, "as_of": as_of.isoformat(),
                    "operation": operation,
                })
                if operation == "growth":
                    from financial_report_rag.facts import lookup

                    for citation in result["answer"]["citations"]:
                        year = int(citation["fiscal_period"][2:])
                        amount, _ = lookup(db, metric, year, as_of.isoformat())
                        citation["display_amount"] = str(amount)
                st.session_state["fact_key"] = fact_key
                st.session_state["fact_result"] = result
            except Exception:  # noqa: BLE001 -- fail closed at UI boundary.
                st.error("请先索引报告；解析或证据验证失败时不生成答案。")
        if "fact_result" in st.session_state:
            metric_card(st, st.session_state["fact_result"]["answer"])
            details(st, st.session_state["fact_result"])
    with remote:
        st.warning("可选 REST 适配器：仅模拟测试，尚未验证真实 RAGFlow 服务。")
        st.caption("地址、密钥和数据集仅由服务端环境变量配置；界面不接受 URL 或密钥。")
        question = st.text_input("RAGFlow 检索问题")
        if st.session_state.get("remote_question") != question:
            st.session_state.pop("remote_hits", None)
        if st.button("请求 RAGFlow 证据"):
            st.session_state.pop("remote_hits", None)
            from dataclasses import asdict

            from financial_report_rag.ragflow import RAGFlowRetriever
            try:
                hits = RAGFlowRetriever.from_env().retrieve(question)
                if not hits:
                    st.info("无证据；不生成答案。")
                st.session_state["remote_question"] = question
                st.session_state["remote_hits"] = [asdict(hit) for hit in hits]
            except Exception:  # noqa: BLE001 -- never expose transport secrets.
                st.error("检索不可用：请检查服务端配置或网络。密钥及原始错误已隐藏。")

        for hit in st.session_state.get("remote_hits", []):
            evidence_card(st, hit, "模拟适配器证据 · 未验证真实服务")
            details(st, hit)


def render_synthetic(st):
    from financial_report_rag import bootstrap, build_graph, data_dir

    operation = st.selectbox("合成指标", ["revenue", "growth"],
                             format_func=lambda value: {"revenue": "收入", "growth": "收入增长率"}[value])
    cutoff = st.date_input("合成证据截止日期", value=date(2025, 3, 1))
    key = (operation, cutoff.isoformat())
    if st.session_state.get("synthetic_key") != key:
        st.session_state.pop("synthetic_result", None)
    if st.button("运行合成工作流"):
        st.session_state.pop("synthetic_result", None)
        try:
            result = build_graph(bootstrap(data_dir())).invoke({
                "company": "Orbit Widgets", "year": 2024,
                "as_of": cutoff.isoformat(), "operation": operation,
            })
            st.session_state["synthetic_key"] = key
            st.session_state["synthetic_result"] = result
        except Exception:  # noqa: BLE001 -- UI boundary masks backend secrets.
            st.error("合成工作流不可用；未生成答案。")

    if "synthetic_result" in st.session_state:
        result = st.session_state["synthetic_result"]
        if result.get("error"):
            st.warning("证据不足或校验失败；未生成结果。")
        else:
            facts = result["facts"]
            current = facts[-1]
            value = current["value"]
            unit = current["currency"] + " " + current["unit"]
            if operation == "growth":
                from financial_report_rag import growth
                value, unit = growth(facts), "percent"
            citations = [dict(f, synthetic=True, fiscal_period=f"FY{f['year']}",
                              quote=result["evidence"][i]) for i, f in enumerate(facts)]
            metric_card(st, {"value": str(value), "unit": unit,
                             "metric": "revenue", "year": 2024,
                             "citations": citations}, synthetic=True)
        details(st, result)


if __name__ == "__main__":
    main()
