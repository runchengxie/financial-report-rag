"""Run real Chromium assertions against an already running local Streamlit app.

Requires the optional browser dependency group. No downloads, financial network
requests, model calls or production writes are performed by this script.
"""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit


def main():
    from playwright.sync_api import expect, sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:18743')
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    parsed = urlsplit(args.url)
    if parsed.scheme != 'http' or parsed.hostname not in {'127.0.0.1', 'localhost', '::1'}:
        parser.error('This offline smoke script only targets a local HTTP server')
    source = Path(__file__).resolve().parents[1]
    output = args.artifacts.resolve()
    if output == source or source in output.parents:
        parser.error('Artifacts must be outside the source repository')
    output.mkdir(parents=True, exist_ok=True)
    checks = []
    with sync_playwright() as playwright:
        options = {'headless': True}
        if os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE'):
            options['executable_path'] = os.environ['PLAYWRIGHT_CHROMIUM_EXECUTABLE']
        browser = playwright.chromium.launch(**options)
        context = browser.new_context(viewport={'width': 1440, 'height': 1000})
        page = context.new_page()
        context.tracing.start(screenshots=True, snapshots=True, sources=False)
        try:
            page.goto(args.url)
            # HTTP health precedes the first Streamlit script's cold imports.
            expect(page.get_by_role('heading', name='Financial report evidence demo')).to_be_visible(
                timeout=30000)
            checks.append('English default')
            page.get_by_role('button', name='Run synthetic workflow', exact=True).click()
            expect(page.get_by_test_id('stMetricValue')).to_be_visible(timeout=30000)
            checks.append('Synthetic revenue displayed')
            page.get_by_role('combobox', name='Synthetic metric', exact=True).click()
            page.get_by_role('option', name='Revenue growth', exact=True).click()
            expect(page.get_by_test_id('stMetricValue')).to_have_count(0)
            checks.append('Changed conditions clear stale result')
            page.get_by_role('button', name='Run synthetic workflow', exact=True).click()
            expect(page.get_by_test_id('stMetricValue')).to_have_text('25.00%', timeout=30000)
            checks.append('Synthetic growth is 25.00%')
            page.get_by_role('tab', name='Ask a question', exact=True).click()
            page.get_by_role('textbox', name='Financial question', exact=True).fill('Apple FY2024 revenue')
            page.get_by_role('button', name='Answer question', exact=True).click()
            expect(page.get_by_text('Load and index the supported report first.', exact=True)).to_be_visible()
            checks.append('Question cannot execute without report')
            page.get_by_role('textbox', name='Financial question', exact=True).fill('Apple revenue')
            page.get_by_role('textbox', name='Financial question', exact=True).press('Enter')
            expect(page.get_by_text('Load and index the supported report first.', exact=True)).to_have_count(0)
            page.get_by_role('button', name='Answer question', exact=True).click()
            expect(page.get_by_text('Which fiscal year (for example FY2024)?', exact=True)).to_be_visible()
            checks.append('Missing fiscal year is clarified')
            page.get_by_role('combobox', name='Language / 语言', exact=True).click()
            page.get_by_role('option', name='简体中文', exact=True).click()
            expect(page.get_by_role('heading', name='财报证据演示', exact=True)).to_be_visible()
            checks.append('Chinese language switch')
            expect(page.get_by_test_id('stException')).to_have_count(0)
            page.screenshot(path=str(output / 'smoke.png'), full_page=True)
            print(json.dumps({'kind': 'offline-browser-smoke', 'checks': checks}))
        finally:
            context.tracing.stop(path=str(output / 'trace.zip'))
            browser.close()


if __name__ == '__main__':
    main()
