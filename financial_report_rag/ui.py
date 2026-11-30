"""Chinese-only evidence demo. Run with streamlit run financial_report_rag/ui.py."""
from datetime import date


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
                st.success("报告索引已就绪")
            except Exception:  # noqa: BLE001 -- UI boundary masks backend secrets.
                st.error("报告加载失败；请检查服务端配置与网络。详细错误不在界面展示。")
        query = st.text_input("报告检索问题")
        as_of = st.date_input("证据截止日期", value=date.today())
        if st.button("检索真实报告"):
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
                    for hit in hits:
                        st.json(hit)
                except Exception:  # noqa: BLE001 -- UI boundary masks backend secrets.
                    st.error("检索失败；未生成答案。")
        operation = st.selectbox("真实收入操作", ["value", "growth"])
        if st.button("解析真实收入 / 增长"):
            try:
                from financial_report_rag.facts import build_facts_graph, ingest_facts
                db = ingest_facts(st.session_state["report_path"], st.session_state["report_metadata"])
                result = build_facts_graph(db, st.session_state["report_index"]).invoke({
                    "metric": "revenue", "year": 2024, "as_of": as_of.isoformat(),
                    "operation": operation,
                })
                st.json(result["answer"])
            except Exception:  # noqa: BLE001 -- fail closed at UI boundary.
                st.error("请先索引报告；解析或证据验证失败时不生成答案。")
    with remote:
        st.warning("可选 REST 适配器：仅模拟测试，尚未验证真实 RAGFlow 服务。")
        st.caption("地址、密钥和数据集仅由服务端环境变量配置；界面不接受 URL 或密钥。")
        question = st.text_input("RAGFlow 检索问题")
        if st.button("请求 RAGFlow 证据"):
            from dataclasses import asdict

            from financial_report_rag.ragflow import RAGFlowError, RAGFlowRetriever
            try:
                hits = RAGFlowRetriever.from_env().retrieve(question)
                if not hits:
                    st.info("无证据；不生成答案。")
                for hit in hits:
                    st.json(asdict(hit))
            except RAGFlowError:
                st.error("检索不可用：请检查服务端配置或网络。密钥及原始错误已隐藏。")


def render_synthetic(st):
    from financial_report_rag import bootstrap, build_graph, data_dir

    operation = st.selectbox("合成指标", ["revenue", "growth"],
                             format_func=lambda value: {"revenue": "收入", "growth": "收入增长率"}[value])
    cutoff = st.date_input("合成证据截止日期", value=date(2025, 3, 1))
    if st.button("运行合成工作流"):
        try:
            result = build_graph(bootstrap(data_dir())).invoke({
                "company": "Orbit Widgets", "year": 2024,
                "as_of": cutoff.isoformat(), "operation": operation,
            })
            st.json(result)
        except Exception:  # noqa: BLE001 -- UI boundary masks backend secrets.
            st.error("合成工作流不可用；未生成答案。")


if __name__ == "__main__":
    main()
