from datetime import date
from pathlib import Path
from unittest.mock import MagicMock

from streamlit.testing.v1 import AppTest

from financial_report_rag.ui import render_synthetic

UI = Path(__file__).parents[1] / "financial_report_rag" / "ui.py"


def test_synthetic_workflow_uses_explicit_fixture(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_ROOT", str(tmp_path))
    st = MagicMock()
    st.session_state = {}
    st.selectbox.return_value = "growth"
    st.date_input.return_value = date(2025, 3, 1)
    st.button.return_value = True
    render_synthetic(st)
    st.error.assert_not_called()
    result = st.json.call_args.args[0]
    assert result["answer"]
    assert result["evidence"]
    st.metric.assert_called_once()


def test_app_renders_and_invalidates_synthetic(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_ROOT", str(tmp_path))
    app = AppTest.from_file(str(UI)).run(timeout=30)
    assert not app.exception
    next(b for b in app.button if b.label == "运行合成工作流").click().run(timeout=30)
    assert not app.exception
    assert len(app.metric) == 1
    assert "FY2024" in app.metric[0].label
    assert any("合成数据" in item.value for item in app.info)
    assert all(not item.proto.expanded for item in app.expander)
    app.run()
    assert len(app.metric) == 1
    app.selectbox[0].select("growth").run()
    assert not app.metric


def test_real_metric_cards_without_download(monkeypatch):
    from financial_report_rag import facts

    monkeypatch.setattr(facts, "ingest_facts", lambda *args: "fake-db")
    graph = MagicMock()
    graph.invoke.return_value = {"answer": {
        "value": "391035", "unit": "USD million", "metric": "revenue", "year": 2024,
        "citations": [{"fiscal_period": "FY2024", "published": "2024-11-01",
                       "pdf_page": 32, "source_url": "https://example.org/report.pdf",
                       "quote": "Total net sales 391,035"}],
    }}
    monkeypatch.setattr(facts, "build_facts_graph", lambda *args: graph)
    app = AppTest.from_file(str(UI)).run()
    app.session_state["report_path"] = "unused"
    app.session_state["report_metadata"] = {}
    app.session_state["report_index"] = "unused"
    next(b for b in app.button if b.label == "查询 / 计算真实财务指标").click().run()
    assert not app.exception
    assert app.metric[0].value == "3,910.35亿美元"
    assert any("Total net sales" in item.value for item in app.text)
    app.run()
    assert app.metric
    next(s for s in app.selectbox if s.label == "真实财务指标").select("net_income").run()
    assert not app.metric


def test_error_does_not_expose_paths(monkeypatch):
    import financial_report_rag

    def fail(*args):
        raise RuntimeError("/private/secret credential")

    monkeypatch.setattr(financial_report_rag, "bootstrap", fail)
    app = AppTest.from_file(str(UI)).run()
    next(b for b in app.button if b.label == "运行合成工作流").click().run()
    assert not app.exception
    assert "secret" not in str([item.value for item in app.error])
    assert not app.metric
