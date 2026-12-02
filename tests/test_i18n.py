from financial_report_rag.i18n import get_locale, translate


def test_default_and_switch():
    state = {}
    assert get_locale(state) == 'en'
    assert translate('app.title') == 'Financial report evidence demo'
    state['locale'] = 'zh-CN'
    assert get_locale(state) == 'zh-CN'
    assert translate('app.title', get_locale(state)) == '财报证据演示'


def test_catalog_parity():
    from financial_report_rag.i18n import CATALOGS
    assert CATALOGS['en'].keys() == CATALOGS['zh-CN'].keys()


def test_unknown_locale_and_missing_translation_fall_back(monkeypatch):
    from financial_report_rag.i18n import CATALOGS
    assert get_locale({'locale': 'EN'}) == 'en'
    assert translate('app.title', 'fr') == 'Financial report evidence demo'
    monkeypatch.delitem(CATALOGS['zh-CN'], 'app.title')
    assert translate('app.title', 'zh-CN') == 'Financial report evidence demo'


def test_query_code_catalogs_cover_public_messages():
    from financial_report_rag.i18n import CATALOGS
    from financial_report_rag.query import _MESSAGES
    codes = set(_MESSAGES) | {'unsupported_corpus', 'needs_report', 'evidence_unavailable'}
    for catalog in CATALOGS.values():
        assert all(f'query.code.{code}' in catalog for code in codes)
