import { expect, test } from '@playwright/test';

const base = '/financial-report-rag/';

test('English home, static replay, refusal and Chinese switching', async ({ page }, testInfo) => {
  const errors: string[] = [];
  const remote: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => { if (!request.url().startsWith('http://127.0.0.1:18748')) remote.push(request.url()); });
  await page.goto(base);
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Financial evidence.');
  await page.screenshot({ path: testInfo.outputPath('home-en.png'), fullPage: true });
  await expect(page.locator('[data-replay-notice]')).toContainText(/static|recorded/i);
  await page.locator('[data-replay-case="apple"]').click();
  await expect(page.locator('[data-replay-answer]')).toContainText('391,035');
  await expect(page.locator('[data-replay-result]')).toHaveAttribute('data-status', 'supported');
  await expect(page.locator('[data-replay-source-label]')).toContainText(/mirror/i);
  await expect(page.locator('[data-replay-date-note]')).toContainText('offline registry');
  await page.locator('[data-replay-case="cutoff"]').click();
  await expect(page.locator('[data-replay-result]')).toHaveAttribute('data-status', 'refused');
  await expect(page.locator('[data-replay-cutoff]')).toHaveText('2025-04-02');
  await expect(page.locator('[data-replay-answer]')).not.toContainText('170,899');
  await page.locator('[data-replay-case="maotai"]').click();
  await expect(page.locator('[data-replay-result]')).toHaveAttribute('data-status', 'supported');
  await page.locator('[data-language-switch]').click();
  await expect(page.locator('html')).toHaveAttribute('lang', 'zh-CN');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('财报问答演示。');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  await page.screenshot({ path: testInfo.outputPath('home-zh.png'), fullPage: true });
  expect(errors).toEqual([]);
  expect(remote).toEqual([]);
});

test('deep documentation links stay under the project base and locale', async ({ page }, testInfo) => {
  await page.goto(`${base}docs/a-share-models/`);
  await expect(page.locator('article h1')).toContainText('A-share');
  await page.locator('[data-language-switch]').click();
  await expect(page).toHaveURL(`${base}zh-CN/docs/a-share-models/`);
  await expect(page.locator('article h1')).toContainText('A 股');
  const overview = page.locator('article a').filter({ hasText: '项目概览' });
  await expect(overview).toHaveAttribute('href', `${base}zh-CN/`);
  await page.screenshot({ path: testInfo.outputPath('docs-zh.png'), fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  await overview.click();
  await expect(page.getByRole('heading', { level: 1 })).toContainText('财报问答演示。');
});

test('PoC and blind-run handoff pages switch language and remain readable', async ({ page }) => {
  for (const id of ['poc', 'human-run']) {
    await page.goto(`${base}docs/${id}/`);
    await expect(page.locator('article h1')).toBeVisible();
    await page.locator('[data-language-switch]').click();
    await expect(page).toHaveURL(`${base}zh-CN/docs/${id}/`);
    await expect(page.locator('html')).toHaveAttribute('lang', 'zh-CN');
    await expect(page.locator('article h1')).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  }
});
