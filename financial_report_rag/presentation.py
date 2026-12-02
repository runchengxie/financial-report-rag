"""Pure localized formatting and evidence presentation; no model calls."""
from decimal import Decimal, DecimalException, localcontext
from urllib.parse import urlsplit

from financial_report_rag.i18n import get_locale, translate


def format_value(value, unit, locale='en'):
    try:
        with localcontext() as ctx:
            ctx.prec = 80
            number = Decimal(str(value))
            if not number.is_finite():
                return translate('format.unavailable', locale)
            if unit == 'USD million':
                if locale == 'zh-CN':
                    number /= 100
                suffix = translate('format.usd_million', locale)
            elif unit == 'CNY':
                if locale == 'zh-CN':
                    number /= 100000000
                suffix = translate('format.cny', locale)
            else:
                suffix = {'percent': '%', 'USD': translate('format.usd', locale)}.get(unit, str(unit))
            return f'{number:,.2f}{suffix}'
    except (DecimalException, ValueError, TypeError):
        return translate('format.unavailable', locale)


def safe_url(value):
    try:
        parsed = urlsplit(str(value))
        return str(value) if parsed.scheme in {'https', 'http'} and parsed.hostname and not parsed.username else None
    except ValueError:
        return None


def details(st, result):
    with st.expander(translate('presentation.details', get_locale(st.session_state)), expanded=False):
        st.json(result)


def evidence_card(st, evidence, label=None):
    locale = get_locale(st.session_state)
    def t(key, **values):
        return translate(key, locale, **values)

    with st.container(border=True):
        st.markdown(f"**{label or t('presentation.evidence')} · {evidence.get('fiscal_period', '')}**")
        st.caption(t('presentation.publication',
                     published=evidence.get('published', t('presentation.missing')),
                     page=evidence.get('pdf_page', t('presentation.na'))))
        url = safe_url(evidence.get('url', evidence.get('source_url', '')))
        if url:
            st.link_button(t('presentation.source'), url)
        else:
            st.caption(t('presentation.synthetic_source' if evidence.get('synthetic') else 'presentation.no_source'))
        if evidence.get('source_identity'):
            st.text(evidence['source_identity'])
        if evidence.get('publication_date_provenance'):
            st.caption(t('presentation.provenance'))
        if evidence.get('source_unit'):
            st.caption(t('presentation.source_unit', unit=evidence['source_unit']))
        if evidence.get('basis'):
            st.caption(t('presentation.basis'))
        with st.expander(t('presentation.quote'), expanded=False):
            st.text(evidence.get('quote', evidence.get('text', t('presentation.no_quote'))))


def metric_card(st, answer, synthetic=False):
    locale = get_locale(st.session_state)
    def t(key, **values):
        return translate(key, locale, **values)

    st.info(t('presentation.synthetic' if synthetic else 'presentation.real'))
    year = answer.get('year', 2024)
    metric = answer.get('metric')
    name = t(f'metric.{metric}' if metric in {'revenue', 'net_income', 'attributable_net_income', 'adjusted_attributable_net_income'} else 'metric.generic')
    growth = answer.get('unit') == 'percent'
    st.metric(f'FY{year} {name}' + (t('presentation.growth') if growth else ''),
              format_value(answer.get('value'), answer.get('unit', ''), locale))
    if growth:
        st.caption(t('presentation.formula', year=year, previous=year - 1))
    for citation in answer.get('citations', []):
        amount = citation.get('display_amount', citation.get('value'))
        if amount is not None:
            unit = citation.get('unit', '')
            currency = citation.get('currency', '')
            if currency and unit != currency and not unit.startswith(f'{currency} '):
                unit = f'{currency} {unit}'.strip()
            st.caption(t('presentation.amount', period=citation.get('fiscal_period', ''),
                         amount=format_value(amount, unit, locale)))
        evidence_card(st, citation)
