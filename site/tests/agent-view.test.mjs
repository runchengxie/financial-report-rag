import test from 'node:test';
import assert from 'node:assert/strict';
import { formatRecordedDecimal, formatRecordedDate } from '../src/lib/agent-view.ts';

test('recorded financial decimals retain every source digit without float conversion', () => {
  assert.equal(formatRecordedDecimal('170899152276.34', 'en'), '170,899,152,276.34');
  assert.equal(formatRecordedDecimal('19.01191855285416433912904847', 'zh-CN'), '19.01191855285416433912904847');
  assert.equal(formatRecordedDecimal('-0.1234567890123456789', 'en'), '-0.1234567890123456789');
  assert.equal(formatRecordedDecimal('9007199254740993.01', 'en'), '9,007,199,254,740,993.01');
});

test('recorded display rejects malformed numbers and fixes dates to UTC', () => {
  assert.throws(() => formatRecordedDecimal('NaN', 'en'));
  assert.throws(() => formatRecordedDecimal('<script>', 'en'));
  assert.match(formatRecordedDate('2025-04-03', 'en'), /2025/);
  assert.match(formatRecordedDate('2025-04-03', 'zh-CN'), /2025/);
  assert.throws(() => formatRecordedDate('2025-02-31', 'en'));
});

test('memory annotations distinguish retained, updated and cleared recorded context', async () => {
  const { memoryFieldState } = await import('../src/lib/agent-view.ts');
  const { recordedMemoryCases } = await import('../src/lib/agent-records.ts');
  const scenario = category => recordedMemoryCases.find(item => item.category === category);
  for (const [category, field, expected] of [
    ['followup', 'company', 'retained'], ['followup', 'operation', 'updated'],
    ['year_override', 'year', 'updated'], ['company_override', 'company', 'updated'],
    ['metric_override', 'metric', 'updated'], ['ambiguous_profit', 'metric', 'pending'],
    ['cutoff_change', 'operation', 'updated'],
  ]) {
    const [previous, current] = scenario(category).turns;
    assert.equal(memoryFieldState(previous, current, field), expected, `${category}/${field}`);
  }
  for (const category of ['reset', 'user_isolation']) {
    const [previous, current] = scenario(category).turns;
    for (const field of ['company', 'year', 'metric', 'operation']) {
      assert.equal(memoryFieldState(previous, current, field), category === 'user_isolation' ? 'isolated' : 'cleared');
    }
  }
});
