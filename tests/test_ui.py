from unittest.mock import MagicMock

from financial_report_rag.ui import render_synthetic


def test_synthetic_workflow_uses_explicit_fixture(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_ROOT", str(tmp_path))
    st = MagicMock()
    st.selectbox.return_value = "growth"
    from datetime import date
    st.date_input.return_value = date(2025, 3, 1)
    st.button.return_value = True
    render_synthetic(st)
    st.error.assert_not_called()
    result = st.json.call_args.args[0]
    assert result["answer"]
    assert result["evidence"]
