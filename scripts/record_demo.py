"""Record the real local Streamlit workflow with browser assertions and provenance."""
import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:18754')
    parser.add_argument('--corpus-root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--locale', choices=['en', 'zh-CN'], default='en')
    parser.add_argument('--seconds', type=int, default=90)
    args = parser.parse_args()
    address = urlsplit(args.url)
    if (address.scheme != 'http' or address.hostname not in {'127.0.0.1', 'localhost', '::1'}
            or address.username or address.password or address.query or address.fragment):
        parser.error('Use an unauthenticated local HTTP address without query or fragment')
    source = Path(__file__).resolve().parents[1]
    output = args.output_dir.expanduser().resolve()
    if output == source or source in output.parents:
        parser.error('Recording output must be outside the repository')
    if not 15 <= args.seconds <= 180:
        parser.error('Duration must be between 15 and 180 seconds')
    if output.exists():
        parser.error('Use a new output directory')
    from playwright.sync_api import expect, sync_playwright

    from financial_report_rag.a_share import load_report
    from financial_report_rag.i18n import translate
    from financial_report_rag.presentation import format_value

    # Verify existing report bytes before the browser can request a load.
    load_report('600519', 2024, root=args.corpus_root, acquire=False)
    output.mkdir(parents=True)
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=source, text=True).strip()
    dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=source, text=True))
    events = []
    def t(key):
        return translate(key, args.locale)
    with sync_playwright() as p:
        options = {'headless': True}
        if os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE'):
            options['executable_path'] = os.environ['PLAYWRIGHT_CHROMIUM_EXECUTABLE']
        browser = p.chromium.launch(**options)
        context = browser.new_context(viewport={'width': 1440, 'height': 1000},
                                      record_video_dir=str(output / 'raw'),
                                      record_video_size={'width': 1440, 'height': 1000})
        page = context.new_page()
        started = time.monotonic()
        def mark(name):
            events.append({'event': name, 'elapsed_seconds': round(time.monotonic()-started, 2)})
        def hold(fraction):
            remaining = args.seconds*fraction-(time.monotonic()-started)
            if remaining > 0:
                page.wait_for_timeout(remaining*1000)
        try:
            page.goto(args.url)
            expect(page.get_by_role('heading', name=translate('app.title'))).to_be_visible(timeout=30000)
            if args.locale == 'zh-CN':
                page.get_by_role('combobox', name=translate('language.label'), exact=True).click()
                page.get_by_role('option', name=translate('language.zh-CN'), exact=True).click()
                expect(page.get_by_role('heading', name=t('app.title'))).to_be_visible()
            page.get_by_role('tab', name=t('tabs.question'), exact=True).click()
            page.get_by_role('combobox', name=t('question.market'), exact=True).click()
            page.get_by_role('option', name=t('market.a-share'), exact=True).click()
            mark('a_share_selected')
            hold(.16)
            page.get_by_role('button', name=t('question.load_a_share'), exact=True).click()
            expect(page.get_by_text(t('question.a_share_ready'), exact=True)).to_be_visible(timeout=30000)
            mark('pinned_report_loaded')
            question = page.get_by_role('textbox', name=t('question.input'), exact=True)
            submit = page.get_by_role('button', name=t('question.submit'), exact=True)
            panel = page.get_by_role('tabpanel', name=t('tabs.question'), exact=True)
            question.fill('贵州茅台2024财年营业收入')
            hold(.32)
            submit.click()
            metric = panel.get_by_test_id('stMetricValue')
            expect(metric).to_have_text(format_value('170899152276.34', 'CNY', args.locale), timeout=30000)
            mark('revenue_verified')
            metric.scroll_into_view_if_needed()
            page.screenshot(path=str(output / 'answer.png'))
            hold(.51)
            excerpt = panel.get_by_text(t('presentation.quote'), exact=True)
            excerpt.click()
            quote = panel.get_by_text('170,899,152,276.34', exact=False).first
            expect(quote).to_be_visible()
            quote.scroll_into_view_if_needed()
            expect(quote).to_be_in_viewport()
            mark('source_excerpt_opened')
            page.screenshot(path=str(output / 'source.png'))
            hold(.69)
            for part, value in [('year', '2025'), ('month', '04'), ('day', '02')]:
                field = page.get_by_role('spinbutton', name=f'{part}, {t("question.cutoff")}', exact=True)
                field.click()
                field.press('ControlOrMeta+a')
                field.press_sequentially(value)
                field.press('Tab')
            page.get_by_role('heading', name=t('app.title'), exact=True).click()
            submit.click()
            refusal = panel.get_by_text(t('query.code.evidence_unavailable'), exact=True)
            expect(refusal).to_be_visible(timeout=30000)
            expect(metric).to_have_count(0)
            expect(page.get_by_test_id('stException')).to_have_count(0)
            refusal.scroll_into_view_if_needed()
            mark('pre_publication_refusal_verified')
            page.screenshot(path=str(output / 'refusal.png'))
            hold(1)
            mark('recording_completed')
        finally:
            context.close()
            browser.close()
        video = Path(page.video.path())
    final = output / 'recording.webm'
    video.rename(final)
    # Record report identity only. Local source and corpus paths stay out of the manifest.
    from financial_report_rag.a_share_catalog import PROFILES
    profile = PROFILES['600519-2024']
    manifest = {'schema': 'financial-demo-recording-v1', 'source_revision': revision,
                'source_dirty': dirty, 'locale': args.locale, 'requested_seconds': args.seconds,
                'observed_seconds': events[-1]['elapsed_seconds'],
                'report_sha256': profile['sha256'], 'report_published': profile['published'],
                'question': '贵州茅台2024财年营业收入', 'value': '170899152276.34', 'unit': 'CNY',
                'refusal_cutoff': '2025-04-02', 'events': events,
                'video_sha256': hashlib.sha256(final.read_bytes()).hexdigest(),
                'scope': 'Actual local Streamlit UI, no model call, existing pinned report only'}
    (output / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n')
    print('Recorded supported revenue, source excerpt and pre-publication refusal')


if __name__ == '__main__':
    main()
