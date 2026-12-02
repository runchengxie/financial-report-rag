"""Semantic message catalogs with strict English fallback."""
import json
from pathlib import Path

CATALOGS = {
    locale: json.loads((Path(__file__).parent / 'locales' / f'{locale}.json').read_text())
    for locale in ('en', 'zh-CN')
}


def get_locale(state):
    locale = state.get('locale', 'en')
    return locale if locale in CATALOGS else 'en'


def translate(key, locale='en', **values):
    catalog = CATALOGS.get(locale, CATALOGS['en'])
    return catalog.get(key, CATALOGS['en'].get(key, key)).format(**values)
