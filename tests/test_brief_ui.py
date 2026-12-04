"""Local UI state and error boundaries with explicitly synthetic brief output."""
from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest
from test_brief_presentation import synthetic_brief

from financial_report_rag import ui

UI = Path(ui.__file__)


def install_backend(monkeypatch, *, fail=False):
    def build(stock_code, year, *, as_of, root=None):
        if fail:
            raise RuntimeError('/private/secret-token')
        result = synthetic_brief()
        result.update(stock_code=stock_code, as_of=as_of)
        return result
    from financial_report_rag import annual_brief

    monkeypatch.setattr(annual_brief, 'build_annual_brief', build)


def test_ui_no_implicit_acquisition_and_generates_downloads(monkeypatch):
    from financial_report_rag import a_share

    def unexpected(*args, **kwargs):
        raise AssertionError('Rendering must not acquire reports')
    monkeypatch.setattr(a_share, 'load_report', unexpected)
    install_backend(monkeypatch)
    app = AppTest.from_file(str(UI)).run()
    assert any(tab.label == 'Annual comparison brief' for tab in app.tabs)
    assert not app.exception
    app.button(key='brief_generate').click().run()
    assert not app.exception
    assert 'brief_result' in app.session_state
    assert len(app.get('download_button')) == 2
    assert any('Ready' in item.value for item in app.success)


def test_ui_selection_date_and_locale_invalidate_old_results(monkeypatch):
    install_backend(monkeypatch)
    app = AppTest.from_file(str(UI)).run()
    app.button(key='brief_generate').click().run()
    app.selectbox(key='brief_stock_code').select('000333').run()
    assert 'brief_result' not in app.session_state
    app.button(key='brief_generate').click().run()
    app.date_input(key='brief_cutoff').set_value(date(2024, 1, 1)).run()
    assert 'brief_result' not in app.session_state
    app.button(key='brief_generate').click().run()
    app.selectbox(key='locale').select('zh-CN').run()
    assert 'brief_result' not in app.session_state
    assert any(tab.label == '年度财报对比简报' for tab in app.tabs)


def test_explicit_load_gets_both_report_years_and_clears_stale_results_on_failure(monkeypatch):
    from financial_report_rag import a_share

    loaded = []
    def load(code, year):
        loaded.append((code, year))
        if year == 2023:
            raise RuntimeError('/private/secret-token')
        return Path('synthetic.pdf'), {}
    monkeypatch.setattr(a_share, 'load_report', load)
    install_backend(monkeypatch)
    app = AppTest.from_file(str(UI)).run()
    app.button(key='brief_generate').click().run()
    app.button(key='brief_load').click().run()
    assert loaded == [('600519', 2024), ('600519', 2023)]
    assert 'brief_result' not in app.session_state
    assert not app.exception and app.error
    assert 'secret-token' not in str([item.value for item in app.error])


def test_generation_masks_raw_errors_and_clears_old_result(monkeypatch):
    install_backend(monkeypatch)
    app = AppTest.from_file(str(UI)).run()
    app.button(key='brief_generate').click().run()
    install_backend(monkeypatch, fail=True)
    app.button(key='brief_generate').click().run()
    assert 'brief_result' not in app.session_state
    assert not app.exception and app.error
    assert 'secret-token' not in str([item.value for item in app.error])
