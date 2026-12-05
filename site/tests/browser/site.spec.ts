import { expect, test } from '@playwright/test';

const base = '/financial-report-rag/';
const previewOrigin = `http://127.0.0.1:${process.env.SITE_PREVIEW_PORT || '18748'}`;

test('English home, static replay, refusal and Chinese switching', async ({ page }, testInfo) => {
  const errors: string[] = [];
  const remote: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => { if (!request.url().startsWith(previewOrigin)) remote.push(request.url()); });
  await page.goto(base);
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Financial evidence workspace');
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
  await expect(page.getByRole('heading', { level: 1 })).toContainText('财报研究工作台');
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
  await expect(page.getByRole('heading', { level: 1 })).toContainText('财报研究工作台');
});

test('PoC and blind-run handoff pages switch language and remain readable', async ({ page }) => {
  for (const id of ['poc', 'human-run', 'memory', 'agent-collaboration', 'autogen', 'agent-experiments-2026-12-03']) {
    await page.goto(`${base}docs/${id}/`);
    await expect(page.locator('article h1')).toBeVisible();
    await page.locator('[data-language-switch]').click();
    await expect(page).toHaveURL(`${base}zh-CN/docs/${id}/`);
    await expect(page.locator('html')).toHaveAttribute('lang', 'zh-CN');
    await expect(page.locator('article h1')).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  }
});

test('recorded memory follows turns, resets context and revalidates cutoff', async ({ page }) => {
  await page.goto(base);
  await expect(page.locator('[data-agent-showcase]')).toBeVisible();
  await expect(page.locator('[data-agent-notice]')).toContainText(/static|recorded/i);
  const panel = page.locator('[data-memory-panel="memory-01"]');
  await page.locator('[data-memory-next]').click();
  await expect(panel.locator('[data-memory-turn="1"] [data-memory-operation]')).toHaveText('YoY growth');
  await expect(panel.locator('[data-memory-turn="1"] [data-memory-value]')).toContainText('15.71195129479080718889266824');
  await page.locator('[data-memory-case="memory-03"]').click();
  await page.locator('[data-memory-next]').click();
  await expect(page.locator('[data-memory-panel="memory-03"] [data-memory-turn="1"] [data-memory-company]')).toHaveText('美的集团');
  await page.locator('[data-memory-case="memory-06"]').click();
  await page.locator('[data-memory-next]').click();
  const reset = page.locator('[data-memory-panel="memory-06"] [data-memory-turn="1"]');
  await expect(reset).toHaveAttribute('data-status', 'clarify');
  await expect(reset.locator('[data-memory-company]')).toHaveText('No remembered value');
  await expect(reset.locator('[data-memory-value]')).toBeEmpty();
  await page.locator('[data-memory-case="memory-08"]').click();
  await page.locator('[data-memory-next]').click();
  const cutoff = page.locator('[data-memory-panel="memory-08"] [data-memory-turn="1"]');
  await expect(cutoff).toHaveAttribute('data-status', 'refused');
  await expect(cutoff.locator('[data-memory-cutoff]')).toHaveAttribute('datetime', '2024-01-01');
  await expect(cutoff.locator('[data-memory-value]')).toBeEmpty();
});

test('agent trace reveals a publication decision and clears prior answers on refusal', async ({ page }, testInfo) => {
  const remote: string[] = [];
  page.on('request', r => { if (!r.url().startsWith(previewOrigin)) remote.push(r.url()); });
  await page.goto(base);
  await page.locator('[data-experiment-tab="agents"]').click();
  for (let i = 0; i < 6; i++) await page.locator('[data-agent-next]').click();
  const accepted = page.locator('[data-agent-panel="langchain-value"]');
  await expect(accepted.locator('[data-agent-publication]')).toBeVisible();
  await expect(accepted.locator('[data-agent-value]')).toContainText('147,693,604,994.14');
  await page.locator('[data-agent-case="autogen-refusal"]').click();
  const refused = page.locator('[data-agent-panel="autogen-refusal"]');
  await expect(refused.locator('[data-agent-value]')).toBeEmpty();
  for (let i = 0; i < 6; i++) await page.locator('[data-agent-next]').click();
  await expect(refused.locator('[data-agent-publication]')).toBeVisible();
  await expect(refused.locator('[data-agent-publication]')).toHaveAttribute('data-status', 'refused');
  await expect(refused.locator('[data-agent-value]')).toBeEmpty();
  await expect(refused.locator('[data-agent-usage]')).toContainText(/incomplete/i);
  await expect(page.locator('[data-comparison-row="langchain"]')).toContainText('6/6');
  await expect(page.locator('[data-comparison-row="autogen"]')).toContainText('3/6');
  expect(remote).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  await page.screenshot({ path: testInfo.outputPath('agent-refusal.png'), fullPage: true });
});

test('Chinese replay supports keyboard tabs, user isolation and narrow screens', async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 320, height: 844 });
  await page.goto(`${base}zh-CN/`);
  await page.keyboard.press('Tab');
  await expect(page.locator('.skip-link')).toBeFocused();
  await expect(page.locator('.skip-link')).toBeInViewport();
  await page.keyboard.press('Tab');
  await expect(page.locator('[data-agent-notice]')).toContainText('静态回放');
  await page.locator('[data-memory-case="memory-09"]').click();
  const identity = page.locator('[data-memory-panel="memory-09"]');
  await expect(identity.locator('[data-memory-turn="0"] [data-memory-user]')).toHaveText('用户 A');
  await page.locator('[data-memory-next]').click();
  const second = identity.locator('[data-memory-turn="1"]');
  await expect(second.locator('[data-memory-user]')).toContainText('用户 B');
  await expect(second.locator('[data-memory-company]')).toHaveText('未携带');
  await expect(second.locator('[data-memory-value]')).toBeEmpty();
  await expect(page.locator('[data-memory-next]')).toBeDisabled();
  await page.locator('[data-memory-previous]').click();
  await expect(page.locator('[data-memory-previous]')).toBeDisabled();
  await page.locator('[data-memory-case="memory-07"]').click();
  await page.locator('[data-memory-next]').click();
  await expect(page.locator('[data-memory-panel="memory-07"] [data-memory-turn="1"]')).toHaveAttribute('data-status', 'clarify');
  await page.locator('[data-agent-showcase]').screenshot({ path: testInfo.outputPath('memory-zh-narrow.png') });
  const tab = page.locator('[data-experiment-tab="memory"]');
  await tab.focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.locator('[data-experiment-tab="agents"]')).toBeFocused();
  await expect(page.locator('[data-experiment-tab="agents"]')).toHaveAttribute('aria-selected', 'true');
  await page.locator('[data-agent-case="autogen-refusal"]').click();
  for (let i=0; i<6; i++) await page.locator('[data-agent-next]').click();
  await expect(page.locator('[data-agent-panel="autogen-refusal"] [data-agent-usage]')).toContainText('统计不完整');
  const table = page.locator('.comparison-scroll');
  await table.evaluate(element => { element.scrollLeft = element.scrollWidth; });
  await expect(page.locator('[data-comparison-row="autogen"]')).toContainText('18,813');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth+1)).toBe(true);
});
