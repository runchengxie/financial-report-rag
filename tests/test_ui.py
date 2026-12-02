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
    app = AppTest.from_file(str(UI))
    app.session_state["locale"] = "zh-CN"
    app.run(timeout=30)
    assert not app.exception
    next(b for b in app.button if b.label == "运行合成工作流").click().run(timeout=30)
    assert not app.exception
    assert len(app.metric) == 1
    assert "FY2024" in app.metric[0].label
    assert any("合成数据" in item.value for item in app.info)
    assert all(not item.proto.expanded for item in app.expander)
    app.run()
    assert len(app.metric) == 1
    next(s for s in app.selectbox if s.label == "合成指标").select("growth").run()
    assert not app.metric


def test_real_metric_cards_without_download(monkeypatch):
    from financial_report_rag import facts, library

    monkeypatch.setattr(library, "load_or_ingest_facts", lambda *args: "fake-db")
    graph = MagicMock()
    graph.invoke.return_value = {"answer": {
        "value": "391035", "unit": "USD million", "metric": "revenue", "year": 2024,
        "citations": [{"fiscal_period": "FY2024", "published": "2024-11-01",
                       "pdf_page": 32, "source_url": "https://example.org/report.pdf",
                       "quote": "Total net sales 391,035"}],
    }}
    monkeypatch.setattr(facts, "build_facts_graph", lambda *args: graph)
    app = AppTest.from_file(str(UI))
    app.session_state["locale"] = "zh-CN"
    app.run()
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
    app = AppTest.from_file(str(UI))
    app.session_state["locale"] = "zh-CN"
    app.run()
    next(b for b in app.button if b.label == "运行合成工作流").click().run()
    assert not app.exception
    assert "secret" not in str([item.value for item in app.error])
    assert not app.metric


def test_default_language_and_persistent_switch():
    app = AppTest.from_file(str(UI)).run()
    assert app.title[0].value == 'Financial report evidence demo'
    app.selectbox(key='locale').select('zh-CN').run()
    assert app.title[0].value == '财报证据演示'
    app.run()
    assert app.title[0].value == '财报证据演示'


def test_question_invalidates_and_masks_error(monkeypatch):
    import sys
    from types import SimpleNamespace
    answer = {'status': 'answered', 'answer': {'value': '1', 'unit': 'USD', 'metric': 'revenue'}}
    def respond(question, **kwargs):
        if question == 'fail':
            raise RuntimeError('/private/secret')
        return answer
    monkeypatch.setitem(sys.modules, 'financial_report_rag.assistant', SimpleNamespace(answer_question=respond))
    app = AppTest.from_file(str(UI)).run()
    app.text_input(key='question_input').input('revenue').run()
    app.button(key='question_submit').click().run()
    assert app.metric
    app.date_input(key='question_cutoff').set_value(date(2024, 1, 1)).run()
    assert not app.metric
    app.button(key='question_submit').click().run()
    assert app.metric
    app.text_input(key='question_input').input('fail').run()
    assert not app.metric
    app.button(key='question_submit').click().run()
    assert not app.exception
    assert app.error
    assert 'secret' not in str([e.value for e in app.error])


def test_question_without_report_and_locale_fallback():
    app = AppTest.from_file(str(UI))
    app.session_state['locale'] = 'fr'
    app.run()
    assert app.title[0].value == 'Financial report evidence demo'
    app.text_input(key='question_input').input('Apple FY2024 revenue').run()
    app.button(key='question_submit').click().run()
    assert not app.exception
    assert any('Load and index' in item.value for item in app.warning)
    assert not app.metric
    assert any('Offline rule-based planner' in item.value for item in app.info)


def test_question_uses_loaded_report_and_translates_status(monkeypatch):
    import sys
    from types import SimpleNamespace

    captured = {}

    def respond(question, **kwargs):
        captured.update(question=question, **kwargs)
        return {'status': 'refused', 'code': 'evidence_unavailable',
                'message': '/private/secret'}

    monkeypatch.setitem(sys.modules, 'financial_report_rag.assistant',
                        SimpleNamespace(answer_question=respond))
    app = AppTest.from_file(str(UI))
    app.session_state['locale'] = 'zh-CN'
    app.session_state['report_path'] = 'loaded.pdf'
    app.session_state['report_metadata'] = {'report_id': 'apple-2024'}
    app.session_state['report_index'] = 'loaded-index'
    app.run()
    app.text_input(key='question_input').input('Apple FY2024 revenue').run()
    app.button(key='question_submit').click().run()
    assert captured == {'question': 'Apple FY2024 revenue', 'as_of': date.today().isoformat(),
                        'market': 'apple', 'planner': 'rules', 'a_share_selection': None,
                        'report_path': 'loaded.pdf', 'report_metadata': {'report_id': 'apple-2024'},
                        'report_index': 'loaded-index'}
    assert any('证据不可用' in item.value for item in app.warning)
    assert 'secret' not in str([item.value for item in app.warning])
    assert not app.metric


def test_missing_year_prompt_is_specific_in_both_locales():
    for locale, expected in [('en', 'Which fiscal year (for example FY2024)?'),
                             ('zh-CN', '请指定财年，例如 FY2024。')]:
        app = AppTest.from_file(str(UI))
        app.session_state['locale'] = locale
        app.run()
        app.text_input(key='question_input').input('Apple revenue').run()
        app.button(key='question_submit').click().run()
        assert not app.exception
        assert expected in [item.value for item in app.warning]
        assert not app.metric


def test_failed_report_load_clears_old_evidence_before_backend(monkeypatch):
    from financial_report_rag import library

    keys = ('report_index', 'report_path', 'report_metadata',
            'fact_result', 'search_hits', 'question_result')
    app = AppTest.from_file(str(UI)).run()
    for key in keys:
        app.session_state[key] = 'stale'

    def fail(*args):
        assert all(key not in app.session_state for key in keys)
        raise RuntimeError('/private/secret')

    monkeypatch.setattr(library, 'load_or_acquire', fail)
    next(b for b in app.button if b.label == 'Load and index report').click().run()
    assert not app.exception
    assert all(key not in app.session_state for key in keys)
    assert app.error
    assert 'secret' not in str([item.value for item in app.error])
    assert not app.metric


def test_a_share_first_query_dispatch_and_selection_invalidation(monkeypatch):
    import sys
    from types import SimpleNamespace

    calls = []
    def answer(question, **kwargs):
        calls.append((question, kwargs))
        return {'status': 'needs_report', 'code': 'needs_report'}
    monkeypatch.setitem(sys.modules, 'financial_report_rag.assistant', SimpleNamespace(answer_question=answer))
    app = AppTest.from_file(str(UI)).run()
    assert app.selectbox(key='question_market').value == 'apple'
    assert app.selectbox(key='question_planner').value == 'rules'
    app.selectbox(key='question_market').select('a-share').run()
    app.text_input(key='question_input').input('贵州茅台2024年营业收入').run()
    app.button(key='question_submit').click().run()
    assert not app.exception
    assert calls[-1][0] == '贵州茅台2024年营业收入'
    assert calls[-1][1]['market'] == 'a-share'
    assert calls[-1][1]['planner'] == 'rules'
    assert calls[-1][1]['a_share_selection'] == ('600519', 2024)
    assert any('贵州茅台' in info.value and 'FY2023' in info.value for info in app.info)
    assert app.session_state['question_result']['status'] == 'needs_report'
    for key, value in [('question_planner', 'local-model'), ('a_share_stock_code', '000333'),
                       ('a_share_year', 2023), ('question_market', 'apple')]:
        app.selectbox(key=key).select(value).run()
        assert 'question_result' not in app.session_state
        app.button(key='question_submit').click().run()
        expected = None if key == 'question_market' else (
            app.selectbox(key='a_share_stock_code').value, app.selectbox(key='a_share_year').value)
        assert calls[-1][1]['a_share_selection'] == expected
    assert calls[-1][1]['planner'] == 'local-model'
    assert any(
        'The experimental local model can make mistakes.' in info.value
        and 'Deterministic code performs numerical calculations.' in info.value
        and 'Verify the answer against the cited report.' in info.value
        for info in app.info
    )


def test_a_share_explicit_load_and_failure_clear_session(monkeypatch, tmp_path):
    from financial_report_rag import a_share

    calls = []
    def load(code, year):
        calls.append((code, year))
        if len(calls) > 1:
            raise RuntimeError('/private/secret')
        return tmp_path / 'report.pdf', {}
    monkeypatch.setattr(a_share, 'load_report', load)
    monkeypatch.setenv('CNINFO_CORPUS_ROOT', str(tmp_path))
    app = AppTest.from_file(str(UI)).run()
    app.selectbox(key='question_market').select('a-share').run()
    assert not calls
    app.button(key='a_share_load').click().run()
    assert calls == [('600519', 2024)]
    assert app.session_state['a_share_loaded'] == ('600519', 2024)
    assert app.session_state['a_share_corpus'] == str(tmp_path)
    app.session_state['question_result'] = {'status': 'needs_report'}
    app.button(key='a_share_load').click().run()
    assert not app.exception
    for key in ('question_result', 'a_share_loaded', 'a_share_corpus'):
        assert key not in app.session_state
    assert app.error
    assert 'secret' not in str([item.value for item in app.error])


def test_question_conflict_messages_are_localized(monkeypatch):
    import sys
    from types import SimpleNamespace

    from financial_report_rag.i18n import translate

    for locale in ('en', 'zh-CN'):
        for code in ('selected_report_mismatch', 'ambiguous_profit', 'cutoff_conflict',
                     'model_plan_conflict', 'nonpositive_base'):
            def answer(*args, code=code, **kwargs):
                return {'status': 'clarify', 'code': code, 'message': '/private/secret'}
            monkeypatch.setitem(sys.modules, 'financial_report_rag.assistant',
                                SimpleNamespace(answer_question=answer))
            app = AppTest.from_file(str(UI))
            app.session_state['locale'] = locale
            app.run()
            app.button(key='question_submit').click().run()
            assert not app.exception
            expected = translate(f'query.code.{code}', locale)
            assert expected != f'query.code.{code}'
            assert expected in [item.value for item in app.warning]
            assert not app.metric
