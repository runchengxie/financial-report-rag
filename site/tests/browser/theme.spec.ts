import { expect, test } from '@playwright/test';

const base = '/financial-report-rag/';
const key = 'financial-report-rag.theme';

test('system theme follows OS while explicit appearance persists across routes and locales', async ({ page }, testInfo) => {
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto(base);
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  const select = page.getByRole('combobox', { name: 'Appearance' });
  await expect(select).toHaveValue('system');
  await page.emulateMedia({ colorScheme: 'light' });
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await select.focus();
  await page.keyboard.press('Home');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Enter');
  await expect(select).toHaveValue('light');
  await page.emulateMedia({ colorScheme: 'dark' });
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await select.selectOption('dark');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(select).toHaveValue('dark');
  await page.screenshot({ path: testInfo.outputPath('dark-home-en.png'), fullPage: true });
  await page.goto(base + 'docs/memory/');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.locator('[data-language-switch]').click();
  await expect(page.getByRole('combobox', { name: '外观' })).toHaveValue('dark');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  const token = page.locator('.prose pre span[style*="--shiki-dark"]').first();
  await expect(token).toHaveCount(1);
  const darkColor = await token.evaluate(element => getComputedStyle(element).color);
  await page.getByRole('combobox', { name: '外观' }).selectOption('light');
  await expect(token).not.toHaveCSS('color', darkColor);
  await page.getByRole('combobox', { name: '外观' }).selectOption('dark');
  await expect(token).toHaveCSS('color', darkColor);
  await page.screenshot({ path: testInfo.outputPath('dark-docs-zh.png'), fullPage: true });
});

test('invalid or unavailable browser storage leaves the theme switch usable', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.addInitScript(storageKey => { try { localStorage.setItem(storageKey, 'invalid'); } catch {} }, key);
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto(base);
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.locator('[data-theme-select]')).toHaveValue('system');
  await page.addInitScript(() => {
    Storage.prototype.getItem = () => { throw new DOMException('Blocked', 'SecurityError'); };
    Storage.prototype.setItem = () => { throw new DOMException('Blocked', 'SecurityError'); };
  });
  await page.reload();
  await page.locator('[data-theme-select]').selectOption('light');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await page.locator('[data-theme-select]').selectOption('system');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  expect(errors).toEqual([]);
});

test('appearance updates synchronize across tabs and reset to system when storage is cleared', async ({ page, context }) => {
  await page.emulateMedia({ colorScheme: 'light' });
  await page.goto(base);
  const other = await context.newPage();
  await other.emulateMedia({ colorScheme: 'light' });
  await other.goto(base + 'zh-CN/');
  await page.locator('[data-theme-select]').selectOption('dark');
  await expect(other.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(other.locator('[data-theme-select]')).toHaveValue('dark');
  await page.evaluate(() => localStorage.clear());
  await expect(other.locator('html')).toHaveAttribute('data-theme', 'light');
  await expect(other.locator('[data-theme-select]')).toHaveValue('system');
  await other.close();
});

test('dark pages retain readable financial, refusal, memory and code content at 320px', async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 320, height: 900 });
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto(base + 'zh-CN/');
  const checkContrast = async (selector: string) => {
    const ratio = await page.locator(selector).first().evaluate(element => {
      const rgb = (s: string) => s.match(/[\d.]+/g)!.map(Number);
      const luminance = (color: number[]) => color.slice(0, 3).map(c => c / 255).map(c => c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4).reduce((sum, c, i) => sum + c * [.2126, .7152, .0722][i], 0);
      let parent: Element | null = element;
      let background = [0, 0, 0, 0];
      while (parent && background[3] === 0) {
        background = rgb(getComputedStyle(parent).backgroundColor);
        parent = parent.parentElement;
      }
      const a = luminance(rgb(getComputedStyle(element).color));
      const b = luminance(background);
      return (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    });
    expect(ratio, selector).toBeGreaterThanOrEqual(4.5);
  };
  for (const selector of ['h1', '.hero-description', '.annual-notice', '.annual-table small', '[data-annual-current]', '.sourcequote']) await checkContrast(selector);
  await page.locator('[data-replay-case="cutoff"]').click();
  await checkContrast('[data-replay-status]');
  await checkContrast('[data-replay-answer]');
  await page.locator('[data-memory-case="memory-06"]').click();
  await checkContrast('[data-memory-panel="memory-06"] [data-memory-turn="1"] .record-status');
  await checkContrast('[data-memory-panel="memory-06"] [data-memory-turn="1"] .memory-field-state');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  await page.screenshot({ path: testInfo.outputPath('dark-home-zh-320.png'), fullPage: true });
  await page.goto(base + 'docs/guide/');
  await checkContrast('.prose pre span');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
});

test('system dark mode also renders without JavaScript', async ({ browser }) => {
  const context = await browser.newContext({ javaScriptEnabled: false, colorScheme: 'dark' });
  const page = await context.newPage();
  await page.goto('http://127.0.0.1:' + (process.env.SITE_PREVIEW_PORT || '18748') + base);
  await expect(page.locator('[data-theme-control]')).toBeHidden();
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(15, 23, 34)');
  await context.close();
});
