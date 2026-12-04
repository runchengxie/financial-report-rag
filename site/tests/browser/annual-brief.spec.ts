import { expect, test } from '@playwright/test';

const base = '/financial-report-rag/';

test('recorded annual brief separates facts, calculations, source dates and blocked cutoff', async ({ page }, testInfo) => {
  await page.goto(`${base}#annual-brief`);
  const section = page.locator('[data-annual-brief]');
  await expect(section.locator('[data-annual-notice]')).toContainText('Recorded');
  const ready = section.locator('[data-annual-record="maotai-2024"]');
  await expect(ready.locator('[data-annual-readiness]')).toContainText('Comparison');
  const revenue = ready.locator('[data-annual-metric="revenue"]');
  await expect(revenue.locator('[data-annual-current]')).toContainText('170,899,152,276.34');
  await expect(revenue).toContainText('Reported fact');
  await expect(revenue).toContainText('Calculated from reported facts');
  await revenue.locator('summary').click();
  await expect(revenue.locator('.annual-facts')).toBeVisible();
  await expect(revenue).toContainText('FY2023');
  await ready.locator('.annual-sources>summary').click();
  await expect(ready.locator('.annual-sources')).toContainText('2025-04-03');
  await expect(ready.locator('.annual-sources a').first()).toHaveAttribute('href', /^https:\/\//);
  await section.locator('.annual-cutoff-example:not(.annual-comparability-example)>summary').click();
  const blocked = section.locator('[data-annual-record="maotai-cutoff"]');
  await expect(blocked).toHaveAttribute('data-status', 'blocked');
  await expect(blocked.locator('[data-annual-readiness]')).toHaveText('Comparison blocked');
  for (const growth of await blocked.locator('[data-annual-growth]').all()) await expect(growth).toHaveText('Not published');
  await section.locator('.annual-comparability-example>summary').click();
  const comparability = section.locator('[data-annual-record="catl-comparability"]');
  await expect(comparability).toHaveAttribute('data-status', 'blocked');
  await expect(comparability.locator('[data-annual-current]').first()).not.toHaveText('Not provided');
  await expect(comparability.locator('[data-annual-growth]').first()).toHaveText('Not published');
  await expect(comparability).toContainText('source-backed reconciliation');
  await section.screenshot({ path: testInfo.outputPath('annual-en.png') });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
});

test('Chinese annual brief remains readable at 320px and native details work by keyboard', async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 320, height: 900 });
  await page.goto(`${base}zh-CN/#annual-brief`);
  const section = page.locator('[data-annual-brief]');
  await expect(section.locator('[data-annual-notice]')).toContainText('已记录');
  const ready = section.locator('[data-annual-record="maotai-2024"]');
  await expect(ready).toContainText('披露事实');
  await expect(ready).toContainText('根据披露事实计算');
  await expect(ready).toContainText('不能独立解释');
  const details = ready.locator('.annual-row-details').first();
  await details.locator('summary').focus();
  await page.keyboard.press('Enter');
  await expect(details).toHaveAttribute('open', '');
  await expect(details.locator('.annual-facts')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  await section.screenshot({ path: testInfo.outputPath('annual-zh-320.png') });
  await page.locator('[data-language-switch]').click();
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.locator('[data-annual-notice]')).toContainText('Recorded');
});
