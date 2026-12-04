"""Localized offline evidence demo."""
from datetime import date

from financial_report_rag.i18n import CATALOGS, get_locale, translate
from financial_report_rag.presentation import details, evidence_card, metric_card


def main():
    import streamlit as st

    locale = get_locale(st.session_state)
    def t(key):
        return translate(key, locale)

    st.set_page_config(page_title=t("app.title"), layout="wide")
    if st.session_state.get("locale") not in {"en", "zh-CN"}:
        st.session_state["locale"] = "en"
    st.selectbox(t("language.label"), ["en", "zh-CN"], key="locale",
                 index=["en", "zh-CN"].index(locale),
                 format_func=lambda value: t(f"language.{value}"))
    locale = get_locale(st.session_state)
    st.title(t("app.title"))
    st.warning(t("app.warning"))
    synthetic, reports, question_tab, brief_tab, remote = st.tabs([
        t("tabs.synthetic"), t("tabs.reports"), t("tabs.question"),
        t("tabs.brief"), t("tabs.remote"),
    ])
    with synthetic:
        st.warning(t("synthetic.warning"))
        st.caption(t("synthetic.caption"))
        render_synthetic(st)
    with reports:
        st.info(t("reports.notice"))
        st.caption(t("reports.caption"))
        if st.button(t("reports.load")):
            for key in ("report_index", "report_path", "report_metadata",
                        "fact_result", "search_hits", "question_result"):
                st.session_state.pop(key, None)
            try:
                from financial_report_rag.library import load_or_acquire, load_or_index
                path, metadata = load_or_acquire("apple-2024")
                index = load_or_index(path, metadata)
                st.session_state["report_index"] = index
                st.session_state["report_path"] = path
                st.session_state["report_metadata"] = metadata
                st.success(t("reports.ready"))
            except Exception:  # noqa: BLE001 -- UI boundary masks backend secrets.
                st.error(t("reports.error"))
        query = st.text_input(t("reports.query"))
        as_of = st.date_input(t("reports.cutoff"), value=date.today())
        search_key = (query, as_of.isoformat())
        if st.session_state.get("search_key") != search_key:
            st.session_state.pop("search_hits", None)
        if st.button(t("reports.search")):
            st.session_state.pop("search_hits", None)
            if "report_index" not in st.session_state:
                st.warning(t("status.needs_report"))
            elif not query.strip():
                st.warning(t("reports.empty_query"))
            else:
                try:
                    from financial_report_rag.reports import search_reports
                    hits = search_reports(st.session_state["report_index"], query,
                                          as_of=as_of.isoformat())
                    if not hits:
                        st.info(t("reports.no_hits"))
                    st.session_state["search_key"] = search_key
                    st.session_state["search_hits"] = hits
                except Exception:  # noqa: BLE001 -- UI boundary masks backend secrets.
                    st.error(t("reports.search_error"))
        for hit in st.session_state.get("search_hits", []):
            evidence_card(st, hit)
            details(st, hit)
        metric = st.selectbox(t("facts.metric"), ["revenue", "net_income"],
                              format_func=lambda x: {"revenue": t("metric.revenue"), "net_income": t("metric.net_income")}[x])
        operation = st.selectbox(t("facts.operation"), ["value", "growth"],
                                 format_func=lambda x: {"value": t("operation.value"), "growth": t("operation.growth")}[x])
        fact_key = (metric, operation, as_of.isoformat())
        if st.session_state.get("fact_key") != fact_key:
            st.session_state.pop("fact_result", None)
        if st.button(t("facts.run")):
            st.session_state.pop("fact_result", None)
            try:
                from financial_report_rag.facts import build_facts_graph
                from financial_report_rag.library import load_or_ingest_facts
                db = load_or_ingest_facts(st.session_state["report_path"], st.session_state["report_metadata"])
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
                st.error(t("facts.error"))
        if "fact_result" in st.session_state:
            metric_card(st, st.session_state["fact_result"]["answer"])
            details(st, st.session_state["fact_result"])
    with question_tab:
        render_question(st)
    with brief_tab:
        from financial_report_rag.brief_ui import render_annual_brief_ui

        render_annual_brief_ui(st)
    with remote:
        st.warning(t("remote.warning"))
        st.caption(t("remote.caption"))
        question = st.text_input(t("remote.question"))
        if st.session_state.get("remote_question") != question:
            st.session_state.pop("remote_hits", None)
        if st.button(t("remote.run")):
            st.session_state.pop("remote_hits", None)
            from dataclasses import asdict

            from financial_report_rag.ragflow import RAGFlowRetriever
            try:
                hits = RAGFlowRetriever.from_env().retrieve(question)
                if not hits:
                    st.info(t("remote.no_hits"))
                st.session_state["remote_question"] = question
                st.session_state["remote_hits"] = [asdict(hit) for hit in hits]
            except Exception:  # noqa: BLE001 -- never expose transport secrets.
                st.error(t("remote.error"))

        for hit in st.session_state.get("remote_hits", []):
            evidence_card(st, hit, t("remote.evidence"))
            details(st, hit)


def render_synthetic(st):
    locale = get_locale(st.session_state)
    def t(key):
        return translate(key, locale)

    from financial_report_rag import bootstrap, build_graph, data_dir

    operation = st.selectbox(t("synthetic.metric"), ["revenue", "growth"],
                             format_func=lambda value: {"revenue": t("synthetic.revenue"), "growth": t("synthetic.growth")}[value])
    cutoff = st.date_input(t("synthetic.cutoff"), value=date(2025, 3, 1))
    key = (operation, cutoff.isoformat())
    if st.session_state.get("synthetic_key") != key:
        st.session_state.pop("synthetic_result", None)
    if st.button(t("synthetic.run")):
        st.session_state.pop("synthetic_result", None)
        try:
            result = build_graph(bootstrap(data_dir())).invoke({
                "company": "Orbit Widgets", "year": 2024,
                "as_of": cutoff.isoformat(), "operation": operation,
            })
            st.session_state["synthetic_key"] = key
            st.session_state["synthetic_result"] = result
        except Exception:  # noqa: BLE001 -- UI boundary masks backend secrets.
            st.error(t("synthetic.error"))

    if "synthetic_result" in st.session_state:
        result = st.session_state["synthetic_result"]
        if result.get("error"):
            st.warning(t("synthetic.insufficient"))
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


def render_question(st):
    """Dispatch questions using server-configured planners and cached reports."""
    locale = get_locale(st.session_state)
    def t(key):
        return translate(key, locale)

    market = st.selectbox(t("question.market"), ["apple", "a-share"],
                          key="question_market", format_func=lambda x: t(f"market.{x}"))
    planner = st.selectbox(t("question.planner"), ["rules", "local-model"],
                           key="question_planner", format_func=lambda x: t(f"planner.{x}"))
    st.info(t("question.model_notice" if planner == "local-model" else f"question.notice.{market}"))
    selection = None
    if market == "a-share":
        st.caption(t("question.a_share_notice"))
        companies = {"600519": "贵州茅台", "000333": "美的集团", "300750": "宁德时代"}
        stock_code = st.selectbox(t("question.company"), list(companies),
                                  key="a_share_stock_code",
                                  format_func=lambda code: f"{companies[code]} ({code})")
        year = st.selectbox(t("question.year"), [2024, 2023], key="a_share_year")
        selection = (stock_code, year)
        if st.button(t("question.load_a_share"), key="a_share_load"):
            for key in ("question_result", "a_share_loaded", "a_share_corpus"):
                st.session_state.pop(key, None)
            try:
                from financial_report_rag import a_share

                a_share.load_report(stock_code, year)
                st.session_state["a_share_corpus"] = str(a_share.corpus_root())
                st.session_state["a_share_loaded"] = selection
                st.success(t("question.a_share_ready"))
            except Exception:  # noqa: BLE001 -- never expose server paths or transport secrets.
                st.error(t("reports.error"))
    question = st.text_input(t("question.input"), key="question_input")
    cutoff = st.date_input(t("question.cutoff"), value=date.today(), key="question_cutoff")
    query_key = (question, cutoff.isoformat(), market, planner, selection)
    if st.session_state.get("question_key") != query_key:
        st.session_state.pop("question_result", None)
    if st.button(t("question.submit"), key="question_submit"):
        st.session_state.pop("question_result", None)
        try:
            from financial_report_rag.assistant import answer_question

            result = answer_question(
                question, as_of=cutoff.isoformat(), market=market, planner=planner,
                a_share_selection=selection,
                report_path=st.session_state.get("report_path"),
                report_metadata=st.session_state.get("report_metadata"),
                report_index=st.session_state.get("report_index"),
            )
        except Exception:  # noqa: BLE001 -- mask backend failures at the public boundary.
            st.error(t("question.error"))
        else:
            st.session_state["question_key"] = query_key
            st.session_state["question_result"] = result
    result = st.session_state.get("question_result")
    if result:
        if result.get("status") == "answered":
            metric_card(st, result["answer"])
        else:
            status = result.get("status")
            key = f"status.{status}" if status in {"clarify", "unsupported", "refused", "needs_report"} else "status.unknown"
            code_key = f"query.code.{result.get('code')}"
            st.warning(t(code_key if code_key in CATALOGS["en"] else key))


if __name__ == "__main__":
    main()
