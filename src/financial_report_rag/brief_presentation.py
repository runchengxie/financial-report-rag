"""Escaped, localized annual-comparison artifacts; rendering never acquires sources."""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext
from html import escape
from urllib.parse import urlsplit

from financial_report_rag.i18n import CATALOGS, translate

_STYLE = """
body{font:16px/1.6 system-ui,sans-serif;color:#182d38;background:#f4f7f8;margin:0}
main{max-width:1100px;margin:auto;padding:28px}h1{font-size:2rem;line-height:1.2}
h2{font-size:1.3rem}h3{font-size:1rem}section,article{background:white;border:1px solid #d6e1e5;
border-radius:10px;padding:20px;margin:18px 0}.meta{color:#475f6c}.status{font-weight:700}
.facts,.calculations{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:16px}
.fact,.calculation{border-left:3px solid #96bacb;padding:0 12px}.calculation{border-color:#669681}
.amount{font-size:1.3rem;font-weight:700}p{margin:8px 0}.label{font-weight:600}
table{border-collapse:collapse;width:100%;min-width:720px}th,td{border:1px solid #d6e1e5;padding:9px;text-align:left}
code{overflow-wrap:anywhere;font-size:.85em}a{color:#165d7b}small{display:block;color:#475f6c}
.table-wrap{overflow-x:auto}li{margin:8px 0}@media(max-width:550px){main{padding:14px}
section,article{padding:15px}h1{font-size:1.5rem}}
"""


def _safe_url(value):
    """Allow only ordinary absolute public links, never active-content schemes."""
    if not isinstance(value, str) or any(ord(char) < 32 for char in value):
        return None
    try:
        parsed = urlsplit(value)
        if parsed.scheme in {'http', 'https'} and parsed.hostname and not parsed.username:
            return value
    except ValueError:
        pass
    return None


def _number(value, *, percent=False):
    try:
        number = Decimal(str(value))
        if not number.is_finite():
            return None
        if percent:
            with localcontext() as context:
                context.prec = 90
                number = number.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
        if number == 0:
            number = abs(number)
        rendered = format(number, ',f')
        if '.' in rendered:
            rendered = rendered.rstrip('0').rstrip('.')
        return rendered + ('%' if percent else '')
    except (InvalidOperation, ValueError):
        return None


def _registered_fact(fact, row, brief, *, period, report_period):
    """Reuse source/fact contracts without opening a PDF or accessing the network."""
    from financial_report_rag.annual_brief import _date, _fact, _source

    try:
        if (not fact or row['metric'] not in {'revenue', 'attributable_net_income',
                                              'adjusted_attributable_net_income'}
                or not re.fullmatch(r'FY\d{4}', period)
                or not re.fullmatch(r'FY\d{4}', report_period)):
            return None
        sources = [source for source in brief['sources']
                   if source['source_id'] == fact['source_id']]
        if len(sources) != 1:
            return None
        source = _source({'source': sources[0], 'year': int(report_period[2:])})
        if _date(source['published']) > _date(brief['as_of']):
            return None
        return _fact(fact, metric=row['metric'], year=int(period[2:]), source=source)
    except (KeyError, ValueError, TypeError, AttributeError):
        return None


def _comparison_facts(row, brief):
    current = brief.get('current_period', '')
    previous = brief.get('previous_period', '')
    return {
        key: _registered_fact(row.get(key), row, brief, period=period, report_period=report)
        for key, period, report in [('current', current, current),
                                   ('previous', previous, current),
                                   ('original_previous', previous, previous)]
    }


def _valid_derived(derived, *, unit, formula, source_id):
    if (not isinstance(derived, dict) or derived.get('unit') != unit
            or derived.get('formula') != formula
            or derived.get('evidence_label') != 'derived_calculation'
            or not derived.get('source_ids')
            or any(item != source_id for item in derived['source_ids'])):
        return None
    value = derived.get('value')
    if (not isinstance(value, str) or len(value) > 200
            or not re.fullmatch(r'-?\d+(?:\.\d+)?', value)):
        return None
    return derived


def _comparison_outputs(row, brief):
    """Recheck recorded comparison support before displaying any derived values."""
    reason = row.get('growth_reason')
    if (brief.get('schema_version') != 'annual-brief.v1'
            or brief.get('status') not in {'ready', 'ready_with_caveats'}
            or row.get('comparison_status') != 'comparable'
            or reason not in {None, 'nonpositive_base'}):
        return None, None, reason
    facts = _comparison_facts(row, brief)
    if not all(facts.values()):
        return None, None, 'fact_metadata_mismatch'
    current, previous, original = (facts[key] for key in
                                   ('current', 'previous', 'original_previous'))
    # The guard above narrows runtime values; avoid allowing partial evidence downstream.
    if current is None or previous is None or original is None:
        return None, None, 'original_source_missing'
    if (int(brief['current_period'][2:]) != int(brief['previous_period'][2:]) + 1
            or current['source_id'] != previous['source_id']
            or original['source_id'] == current['source_id']
            or Decimal(previous['value']) != Decimal(original['value'])):
        return None, None, 'prior_value_changed'
    base = Decimal(previous['value'])
    if reason == 'nonpositive_base' and base > 0:
        return None, None, 'fact_metadata_mismatch'
    change = _valid_derived(row.get('change'), unit='CNY', formula='current - previous',
                            source_id=current['source_id'])
    if base <= 0:
        return change, None, 'nonpositive_base'
    growth = _valid_derived(row.get('growth_pct'), unit='percent',
                            formula='(current - previous) / previous * 100',
                            source_id=current['source_id'])
    return change, growth, reason


def render_annual_brief(brief: dict, locale: str = 'en') -> str:
    """Return a standalone report without scripts or external asset dependencies."""
    locale = locale if locale in CATALOGS else 'en'

    def t(key):
        return translate('brief.' + key, locale)

    def label(prefix, code, fallback='unknown'):
        key = 'brief.' + prefix + '.' + str(code)
        return translate(key if key in CATALOGS['en'] else 'brief.' + prefix + '.' + fallback,
                         locale)

    def e(value):
        return escape(str(value))

    def amount(value, percent=False):
        rendered = _number(value, percent=percent)
        return e(rendered) if rendered is not None else e(t('missing'))

    def fact_card(fact, title):
        parts = [f'<div class="fact"><h3>{e(t(title))}</h3>']
        if not fact:
            return ''.join(parts) + f'<p>{e(t("missing"))}</p></div>'
        parts += [(f'<p class="amount">{amount(fact.get("value"))} '
                  f'{e(fact.get("currency", ""))}</p>'),
                  (f'<small>{e(t("reported"))} · {e(fact.get("period", ""))} · '
                  f'{e(fact.get("source_id", ""))}</small>'),
                  (f'<p>{e(t("original_amount"))}: {e(fact.get("source_value", t("missing")))} '
                  f'{e(fact.get("source_unit", ""))}</p>'),
                  f'<small>{e(label("basis", fact.get("basis")))}</small></div>']
        return ''.join(parts)

    def derived_card(derived, title):
        if not derived:
            return f'<div class="calculation"><h3>{e(t(title))}</h3><p>{e(t("missing"))}</p></div>'
        percent = derived.get('unit') == 'percent'
        unit = '' if percent else e(derived.get('unit', ''))
        return (f'<div class="calculation"><h3>{e(t(title))}</h3>'
                f'<p class="amount">{amount(derived.get("value"), percent)} {unit}</p>'
                f'<small>{e(t("derived"))}</small>'
                f'<p>{e(t("formula"))}: <code>{e(derived.get("formula", ""))}</code></p>'
                f'<small>{e(t("source_ids"))}: '
                f'{e(", ".join(str(item) for item in derived.get("source_ids", [])))}</small></div>')

    def metric_label(row):
        key = 'metric.' + str(row.get('metric'))
        return translate(key if key in CATALOGS['en'] else 'metric.generic', locale)

    title = t('title')
    parts = ['<!doctype html>', f'<html lang="{locale}"><head><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             f'<title>{e(brief.get("company", ""))} · {e(title)}</title>',
             f'<style>{_STYLE}</style></head><body><main>', f'<h1>{e(title)}</h1>',
             (f'<p class="meta">{e(brief.get("company", ""))} '
             f'({e(brief.get("stock_code", ""))}) · '
             f'{e(brief.get("current_period", ""))} / {e(brief.get("previous_period", ""))}</p>'),
             f'<p>{e(t("cutoff_label"))}: {e(brief.get("as_of", ""))}</p>',
             f'<p class="status">{e(label("status", brief.get("status")))}</p>',
             f'<p>{e(t("scope"))}</p>', f'<small>{e(t("rounding"))}</small>']
    parts.append(f'<section><h2>{e(t("summary"))}</h2><ul>')
    changes = []
    for row in brief.get('metrics', []):
        change, _, _ = _comparison_outputs(row, brief)
        if change:
            changes.append(translate(
                'brief.summary_item', locale, metric=metric_label(row),
                current_period=brief.get('current_period', ''),
                previous_period=brief.get('previous_period', ''),
                change=_number(change.get('value')) or t('missing'), unit=change.get('unit', '')))
    parts.extend(f'<li>{e(line)}</li>' for line in changes)
    if not changes:
        parts.append(f'<li>{e(t("summary_empty"))}</li>')
    parts.append('</ul></section>')
    if not brief.get('metrics'):
        parts.append(f'<p>{e(t("no_metrics"))}</p>')
    for row in brief.get('metrics', []):
        metric = metric_label(row)
        change, growth_pct, growth_reason = _comparison_outputs(row, brief)
        facts = _comparison_facts(row, brief)
        parts += [f'<article><h2>{e(metric)}</h2>',
                  f'<p class="status">{e(label("comparison", row.get("comparison_status")))}</p>',
                  '<div class="facts">', fact_card(facts['current'], 'current'),
                  fact_card(facts['previous'], 'previous'),
                  fact_card(facts['original_previous'], 'original_previous'), '</div>',
                  '<div class="calculations">', derived_card(change, 'change'),
                  derived_card(growth_pct, 'growth'), '</div>']
        if growth_pct is None:
            parts.append(f'<p>{e(label("growth_reason", growth_reason))}</p>')
        parts.append('</article>')
    parts.append(f'<section><h2>{e(t("checks"))}</h2><div class="table-wrap"><table><thead><tr>'
                 f'<th>{e(t("check_label"))}</th><th>{e(t("check_status"))}</th>'
                 f'<th>{e(t("source_ids"))}</th></tr></thead><tbody>')
    for check in brief.get('checks', []):
        metric_key = 'metric.' + str(check.get('metric'))
        subject = (translate(metric_key, locale) + ': '
                   if metric_key in CATALOGS['en'] else '')
        parts.append(f'<tr><td>{e(subject + label("check", check.get("code")))}</td>'
                     f'<td>{e(label("check", check.get("status")))}</td>'
                     f'<td>{e(", ".join(str(item) for item in check.get("source_ids", [])))}</td></tr>')
    parts.append('</tbody></table></div></section>')
    for heading, key, prefix in [('limitations', 'limitations', 'limitation'),
                                  ('questions', 'questions', 'question')]:
        if brief.get(key):
            parts.append(f'<section><h2>{e(t(heading))}</h2><ul>')
            parts.extend(f'<li>{e(label(prefix, code))}</li>' for code in brief[key])
            parts.append('</ul></section>')
    parts.append(f'<section><h2>{e(t("sources"))}</h2>')
    if not brief.get('sources'):
        parts.append(f'<p>{e(t("no_sources"))}</p>')
    for source in brief.get('sources', []):
        parts += [f'<h3>{e(source.get("title", ""))}</h3>',
                  f'<p>{e(source.get("source_id", ""))} · {e(t("reported"))}</p>']
        for key, text_key in [('report_fiscal_period', 'report_period'), ('published', 'published'),
                              ('retrieved_at', 'retrieved'), ('pdf_page', 'pdf_page'),
                              ('sha256', 'hash')]:
            parts.append(f'<p>{e(t(text_key))}: <code>{e(source.get(key, t("missing")))}</code></p>')
        url = _safe_url(source.get('source_url'))
        if url:
            parts.append(f'<p><a href="{e(url)}" rel="noreferrer">{e(t("source_link"))}</a></p>')
        else:
            parts.append(f'<p>{e(t("no_source_link"))}</p>')
    parts.append('</section></main></body></html>')
    return ''.join(parts)
