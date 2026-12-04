"""Explicit-load local annual-brief surface with stale-result invalidation."""
import json
from datetime import date

from financial_report_rag.brief_presentation import render_annual_brief
from financial_report_rag.i18n import CATALOGS, get_locale, translate


def render_annual_brief_ui(st):
    locale = get_locale(st.session_state)

    def t(key):
        return translate('brief.' + key, locale)

    st.info(t('notice'))
    st.caption(t('cache_notice'))
    companies = {'600519': '贵州茅台', '000333': '美的集团', '300750': '宁德时代'}
    stock_code = st.selectbox(t('company'), list(companies), key='brief_stock_code',
                              format_func=lambda code: f'{companies[code]} ({code})')
    st.caption(t('period') + ': ' + t('period_value'))
    cutoff = st.date_input(t('cutoff'), value=date.today(), key='brief_cutoff')
    result_key = (stock_code, 2024, cutoff.isoformat(), locale)
    if st.session_state.get('brief_key') != result_key:
        st.session_state.pop('brief_result', None)
        st.session_state.pop('brief_html', None)
    if st.button(t('load'), key='brief_load'):
        st.session_state.pop('brief_result', None)
        st.session_state.pop('brief_html', None)
        try:
            from financial_report_rag.a_share import load_report

            load_report(stock_code, 2024)
            load_report(stock_code, 2023)
            st.success(t('loaded'))
        except Exception:  # noqa: BLE001 -- local paths and transport secrets stay hidden.
            st.error(t('load_error'))
    if st.button(t('generate'), key='brief_generate'):
        st.session_state.pop('brief_result', None)
        st.session_state.pop('brief_html', None)
        try:
            from financial_report_rag.annual_brief import build_annual_brief

            brief = build_annual_brief(stock_code, 2024, as_of=cutoff.isoformat())
            html = render_annual_brief(brief, locale)
        except Exception:  # noqa: BLE001 -- mask raw backend failures.
            st.error(t('generate_error'))
        else:
            st.session_state['brief_key'] = result_key
            st.session_state['brief_result'] = brief
            st.session_state['brief_html'] = html
    brief = st.session_state.get('brief_result')
    if brief:
        status = str(brief.get('status', 'unknown'))
        status_key = 'brief.status.' + status
        message = translate(status_key if status_key in CATALOGS['en']
                            else 'brief.status.unknown', locale)
        if status == 'ready':
            st.success(message)
        else:
            st.warning(message)
        st.html(st.session_state['brief_html'])
        st.download_button(t('download_html'), st.session_state['brief_html'],
                           file_name=f'annual-brief-{stock_code}-2024-{locale}.html',
                           mime='text/html', key='brief_download_html')
        st.download_button(t('download_json'), json.dumps(brief, ensure_ascii=False, indent=2),
                           file_name=f'annual-brief-{stock_code}-2024.json',
                           mime='application/json', key='brief_download_json')
