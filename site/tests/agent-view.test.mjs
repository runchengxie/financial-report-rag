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
