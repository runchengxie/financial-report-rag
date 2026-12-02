"""Optional real-CNINFO browser smoke; requires an already acquired local corpus.

Start Streamlit with the same CNINFO_CORPUS_ROOT. This is separate from offline CI.
"""
import argparse
import os
from pathlib import Path
from urllib.parse import urlsplit


def main():
    from playwright.sync_api import expect, sync_playwright

    from financial_report_rag.a_share import load_report
    from financial_report_rag.i18n import translate as t

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:18746')
    parser.add_argument('--corpus-root', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    url = urlsplit(args.url)
    if url.scheme != 'http' or url.hostname not in {'localhost', '127.0.0.1', '::1'}:
        parser.error('Only local HTTP test servers are supported')
    root = Path(__file__).resolve().parents[1]
    output = args.artifacts.resolve()
    if output == root or root in output.parents:
        parser.error('Artifacts must be outside the repository')
    load_report('600519', 2024, root=args.corpus_root, acquire=False)
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        options = {'headless': True}
        if os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE'):
            options['executable_path'] = os.environ['PLAYWRIGHT_CHROMIUM_EXECUTABLE']
        browser = p.chromium.launch(**options)
        context = browser.new_context(viewport={'width': 1440, 'height': 1100})
        context.tracing.start(screenshots=True, snapshots=True, sources=False)
        page = context.new_page()
        try:
            page.goto(args.url)
            expect(page.get_by_role('heading', name=t('app.title'))).to_be_visible(timeout=30000)
            page.get_by_role('tab', name=t('tabs.question'), exact=True).click()
            panel = page.get_by_role('tabpanel', name=t('tabs.question'), exact=True)
            page.get_by_role('combobox', name=t('question.market'), exact=True).click()
            page.get_by_role('option', name=t('market.a-share'), exact=True).click()
            page.get_by_role('button', name=t('question.load_a_share'), exact=True).click()
            expect(page.get_by_text(t('question.a_share_ready'), exact=True)).to_be_visible(timeout=30000)
            question = page.get_by_role('textbox', name=t('question.input'), exact=True)
            submit = page.get_by_role('button', name=t('question.submit'), exact=True)
            question.fill('贵州茅台2024财年营业收入')
            submit.click()
            expect(panel.get_by_test_id('stMetricValue')).to_have_text('170,899,152,276.34 CNY', timeout=30000)
            page.screenshot(path=str(output / 'revenue.png'), full_page=True)
            question.fill('美的集团2024财年营业收入')
            question.press('Enter')
            expect(panel.get_by_test_id('stMetricValue')).to_have_count(0)
            submit.click()
            expect(panel.get_by_text(t('query.code.selected_report_mismatch'), exact=True)).to_be_visible()
            question.fill('贵州茅台2024财年净利润')
            submit.click()
            expect(panel.get_by_text(t('query.code.ambiguous_profit'), exact=True)).to_be_visible()
            question.fill('贵州茅台2024财年营业收入')
            for part, value in [('year', '2025'), ('month', '04'), ('day', '02')]:
                field = page.get_by_role('spinbutton', name=f"{part}, {t('question.cutoff')}", exact=True)
                field.click()
                field.press('ControlOrMeta+a')
                field.press_sequentially(value)
                field.press('Tab')
            page.get_by_role('heading', name=t('app.title'), exact=True).click()
            submit.click()
            expect(panel.get_by_text(t('query.code.evidence_unavailable'), exact=True)).to_be_visible(timeout=30000)
            page.screenshot(path=str(output / 'refusal.png'), full_page=True)
            expect(page.get_by_test_id('stException')).to_have_count(0)
            print('PASS real A-share revenue, stale results, selected-report isolation, profit clarification, cutoff refusal')
        finally:
            context.tracing.stop(path=str(output / 'trace.zip'))
            browser.close()


if __name__ == '__main__':
    main()
