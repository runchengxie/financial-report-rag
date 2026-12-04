import test from 'node:test';
import assert from 'node:assert/strict';
import { annualBriefView, safeSourceUrl } from '../src/lib/annual-brief.ts';

const fact = (value, period) => ({ value, source_value: value, source_unit: '元', currency: 'CNY', period, period_type: 'annual', definition: 'revenue', source_id: 'synthetic:source', evidence_label: 'fact_source_reported', basis: 'annual_as_presented' });
const fixture = () => ({
  schema_version: 'annual-brief.v1', company: 'Explicitly synthetic fixture', stock_code: 'SYNTHETIC', current_period: 'FY2024', previous_period: 'FY2023', as_of: '2025-04-03', status: 'ready',
  metrics: [{ metric: 'revenue', current: fact('9007199254740993.01', 'FY2024'), previous: fact('100.00', 'FY2023'), original_previous: { ...fact('100.00', 'FY2023'), source_id: 'synthetic:prior-source' }, comparison_status: 'comparable', change: { value: '9007199254740893.01', unit: 'CNY', formula: 'current - previous', source_ids: ['synthetic:source'], evidence_label: 'derived_calculation' }, growth_pct: { value: '9007199254740893.01', unit: 'percent', formula: '(current - previous) / previous * 100', source_ids: ['synthetic:source'], evidence_label: 'derived_calculation' }, growth_reason: null }],
  checks: [{ code: 'source_integrity', status: 'passed', metric: null, source_ids: ['synthetic:source'] }],
  sources: [{ source_id: 'synthetic:source', title: 'Synthetic report', published: '2025-04-03', sha256: 'a'.repeat(64), pdf_page: 1, source_url: 'https://example.com/report.pdf', report_fiscal_period: 'FY2024', retrieved_at: '2026-12-04T00:00:00Z', evidence_label: 'fact_source_reported' }, { source_id: 'synthetic:prior-source', title: 'Synthetic prior report', published: '2024-04-03', sha256: 'b'.repeat(64), pdf_page: 1, source_url: 'https://example.com/prior.pdf', report_fiscal_period: 'FY2023', retrieved_at: '2026-12-04T00:00:00Z', evidence_label: 'fact_source_reported' }],
  limitations: ['no_causal_evidence'], questions: ['check_growth_drivers'],
});

test('annual brief keeps exact source decimals and labels facts separately from calculations', () => {
  const view = annualBriefView(fixture(), 'en');
  assert.equal(view.rows[0].current, '9,007,199,254,740,993.01');
  assert.equal(view.rows[0].growth, '9,007,199,254,740,893.01%');
  assert.equal(view.factLabel, 'Reported fact');
  assert.equal(view.derivedLabel, 'Calculated from reported facts');
  assert.match(view.rows[0].comparison, /matched prior-year/i);
});

test('blocked and unresolved comparisons never display stale derived outputs', () => {
  const record = fixture();
  record.status = 'blocked';
  record.metrics[0].comparison_status = 'not_comparable';
  record.metrics[0].growth_reason = 'prior_value_changed';
  const view = annualBriefView(record, 'en');
  assert.equal(view.rows[0].growth, 'Not published');
  assert.equal(view.rows[0].change, 'Not published');
  assert.match(view.rows[0].reason, /previous|prior|comparative/i);
});

test('missing facts remain absent rather than becoming zero, and source dates are preserved', () => {
  const record = fixture();
  record.metrics[0].current = null;
  record.metrics[0].comparison_status = 'unknown';
  const view = annualBriefView(record, 'zh-CN');
  assert.equal(view.rows[0].current, '未提供');
  assert.equal(view.sources[0].published, '2025-04-03');
  assert.equal(view.sources[0].retrievedAt, '2026-12-04T00:00:00Z');
  assert.match(view.rows[0].growth, /未发布/);
});

test('bad schema and malformed numeric data fail closed', () => {
  assert.throws(() => annualBriefView({ ...fixture(), schema_version: 'other' }, 'en'));
  const record = fixture();
  record.metrics[0].current.value = 'NaN';
  assert.throws(() => annualBriefView(record, 'en'));
});

test('source URLs require public HTTP(S), with no credentials or non-web protocols', () => {
  assert.equal(safeSourceUrl('https://example.com/report.pdf'), 'https://example.com/report.pdf');
  for (const url of ['javascript:alert(1)', 'file:///private/report.pdf', 'https://user:secret@example.com/report', 'http://127.0.0.1/private', 'https://localhost/private']) assert.equal(safeSourceUrl(url), null);
});

test('recorded annual brief is a reviewed public payload with exact citations and no private runtime fields', async () => {
  const { readFile } = await import('node:fs/promises');
  const ready = JSON.parse(await readFile(new URL('../src/data/annual-brief-record.json', import.meta.url), 'utf8'));
  const blocked = JSON.parse(await readFile(new URL('../src/data/annual-brief-cutoff-record.json', import.meta.url), 'utf8'));
  assert.equal(ready.schema_version, 'annual-brief.v1');
  assert.equal(ready.company, '贵州茅台');
  assert.equal(ready.stock_code, '600519');
  assert.equal(ready.current_period, 'FY2024');
  assert.equal(ready.previous_period, 'FY2023');
  assert.equal(ready.status, 'ready');
  assert.equal(ready.metrics.length, 3);
  assert.equal(ready.sources.length, 2);
  const ids = new Set(ready.sources.map(source => source.source_id));
  for (const source of ready.sources) {
    assert.match(source.sha256, /^[a-f0-9]{64}$/);
    assert.ok(source.published <= ready.as_of);
    assert.match(source.source_url, /^https:\/\/static\.cninfo\.com\.cn\//);
  }
  for (const row of ready.metrics) {
    assert.equal(row.comparison_status, 'comparable');
    for (const value of [row.current, row.previous, row.original_previous]) {
      assert.equal(value.evidence_label, 'fact_source_reported');
      assert.ok(ids.has(value.source_id));
    }
    assert.equal(row.previous.value, row.original_previous.value);
    assert.equal(row.growth_pct.evidence_label, 'derived_calculation');
  }
  assert.equal(blocked.status, 'blocked');
  assert.ok(blocked.checks.some(check => check.code === 'cutoff_unavailable' && check.status === 'failed'));
  assert.equal(blocked.metrics.length, 0);
  const raw = JSON.stringify([ready, blocked]);
  assert.doesNotMatch(raw, /source_path|api_key|raw_response|\/home\/|\/run\/media\/|github_pat_/i);
  assert.ok(annualBriefView(ready, 'en').rows.every(row => row.growth !== 'Not published'));
  assert.equal(annualBriefView(blocked, 'zh-CN').status, 'blocked');
});

test('headline percentages round to two places without float loss while the exact result remains inspectable', () => {
  const record = fixture();
  record.metrics[0].growth_pct.value = '19.01191855285416433912904847';
  let row = annualBriefView(record, 'en').rows[0];
  assert.equal(row.growth, '19.01%');
  assert.equal(row.exactGrowth, '19.01191855285416433912904847%');
  record.metrics[0].growth_pct.value = '-0.005';
  row = annualBriefView(record, 'en').rows[0];
  assert.equal(row.growth, '-0.01%');
});

test('recorded cross-report mismatch retains both prior figures and withholds every derived amount', async () => {
  const { readFile } = await import('node:fs/promises');
  const record = JSON.parse(await readFile(new URL('../src/data/annual-brief-comparability-record.json', import.meta.url), 'utf8'));
  assert.equal(record.company, '宁德时代');
  assert.equal(record.status, 'blocked');
  assert.equal(record.metrics.length, 3);
  for (const row of record.metrics) {
    assert.notEqual(row.previous.value, row.original_previous.value);
    assert.equal(row.comparison_status, 'not_comparable');
    assert.equal(row.growth_reason, 'prior_value_changed');
    assert.equal(row.change, null);
    assert.equal(row.growth_pct, null);
  }
  const view = annualBriefView(record, 'en');
  assert.equal(view.rows[0].previous, '400,917,045,000');
  assert.equal(view.rows[0].original, '400,917,044,900.00');
  assert.ok(view.rows.every(row => row.growth === 'Not published' && row.change === 'Not published'));
  assert.ok(view.rows.every(row => row.current !== 'Not provided'));
});

test('a stale comparable label cannot publish derived results without original-year evidence', () => {
  const record = fixture();
  record.metrics[0].original_previous = null;
  const row = annualBriefView(record, 'en').rows[0];
  assert.equal(row.growth, 'Not published');
  assert.equal(row.exactGrowth, 'Not published');
  assert.equal(row.change, 'Not published');
  assert.equal(row.formula, '');
});

test('nonpositive prior amounts with valid tieout retain absolute change but never a stale growth percentage', () => {
  const record = fixture();
  record.metrics[0].previous = fact('0', 'FY2023');
  record.metrics[0].original_previous = { ...fact('0', 'FY2023'), source_id: 'synthetic:prior-source' };
  record.metrics[0].growth_reason = 'nonpositive_base';
  record.metrics[0].change.value = record.metrics[0].current.value;
  const row = annualBriefView(record, 'en').rows[0];
  assert.equal(row.growth, 'Not published');
  assert.equal(row.exactGrowth, 'Not published');
  assert.equal(row.formula, '');
  assert.equal(row.change, '9,007,199,254,740,993.01');
});

test('an error reason overrides a stale comparable label and previously calculated amounts', () => {
  const record = fixture();
  record.metrics[0].growth_reason = 'fact_metadata_mismatch';
  const row = annualBriefView(record, 'en').rows[0];
  assert.equal(row.growth, 'Not published');
  assert.equal(row.change, 'Not published');
  assert.equal(row.changeFormula, '');
});

test('incompatible fact metadata, source identity or unit normalization blocks derived publication independently', () => {
  for (const mutate of [
    row => { row.previous.definition = 'attributable_net_income'; },
    row => { row.previous.period = 'FY2022'; },
    row => { row.previous.source_id = 'unregistered-source'; },
    row => { row.previous.source_unit = '千元'; },
    row => { row.original_previous.value = '99'; row.original_previous.source_value = '99'; },
    row => { row.growth_pct.source_ids = ['unregistered-source']; },
  ]) {
    const record = fixture();
    mutate(record.metrics[0]);
    const row = annualBriefView(record, 'en').rows[0];
    assert.equal(row.growth, 'Not published');
    assert.equal(row.exactGrowth, 'Not published');
  }
});
