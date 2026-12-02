import test from 'node:test';
import assert from 'node:assert/strict';
import { getReplay, replayIds } from '../src/lib/replay.ts';

for (const locale of ['en', 'zh-CN']) {
  test(`${locale}: exact revenue and disclosure provenance`, () => {
    const m = getReplay(locale, 'maotai');
    assert.equal(m.value, '170899152276.34');
    assert.equal(m.source.currency, 'CNY');
    assert.equal(m.source.unit, 'CNY');
    assert.equal(m.source.published, '2025-04-03');
    assert.equal(m.source.page, 5);
    assert.equal(m.source.url, 'https://static.cninfo.com.cn/finalpage/2025-04-03/1222993920.PDF');
    assert.match(m.source.fiscalPeriod, /FY2024/);
    const a = getReplay(locale, 'apple');
    assert.equal(a.value, '391035');
    assert.equal(a.source.currency, 'USD');
    assert.equal(a.source.unit, 'million USD');
    assert.equal(a.source.published, '2024-11-01');
    assert.equal(a.source.page, 32);
    assert.equal(a.source.kind, 'mirror');
    assert.match(a.source.label, locale === 'en' ? /Third-party mirror/ : /第三方镜像/);
    assert.equal(a.source.url, 'https://www.annualreports.com/HostedData/AnnualReportArchive/a/NASDAQ_AAPL_2024.pdf');
    assert.match(a.source.fiscalPeriod, /2024-09-28/);
    for (const item of [m, a]) {
      assert.ok(item.source.identity);
      assert.ok(item.source.excerpt.split(/\s+/).length <= 20);
    }
  });
  test(`${locale}: cutoff excludes later disclosure without numeric answer`, () => {
    const r = getReplay(locale, 'cutoff');
    assert.equal(r.status, 'refused');
    assert.equal(r.cutoff, '2025-04-02');
    assert.ok(r.cutoff < r.source.published);
    assert.equal(r.value, null);
    assert.equal(r.source.excerpt, null);
    assert.doesNotMatch(r.answer, /\d/);
    assert.equal(r.source.url, getReplay(locale, 'maotai').source.url);
  });
}
test('catalog parity and bounded cases', () => {
  assert.deepEqual(replayIds, ['maotai', 'apple', 'cutoff']);
  for (const id of replayIds) {
    const en = getReplay('en', id), zh = getReplay('zh-CN', id);
    assert.deepEqual(Object.keys(en.copy).sort(), Object.keys(zh.copy).sort());
    for (const value of Object.values(zh.copy)) assert.ok(value.length);
    assert.equal(en.value, zh.value);
    assert.equal(en.status, zh.status);
    assert.equal(en.source.url, zh.source.url);
    assert.equal(en.source.excerpt, zh.source.excerpt);
    assert.deepEqual(Object.keys(en).sort(), ['answer', 'basis', 'copy', 'cutoff', 'id', 'source', 'status', 'statusLabel', 'value'].sort());
  }
});
