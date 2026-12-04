import { defineConfig, devices } from '@playwright/test';
import { resolve } from 'node:path';

const previewPort = Number(process.env.SITE_PREVIEW_PORT || '18748');
if (!Number.isInteger(previewPort) || previewPort < 1 || previewPort > 65535) throw new Error('Invalid preview port');
const previewOrigin = `http://127.0.0.1:${previewPort}`;

export default defineConfig({
  testDir: './tests/browser',
  outputDir: resolve(process.env.SITE_TEST_ARTIFACTS || '/tmp/financial-evidence-site-browser'),
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: 'list',
  use: {
    baseURL: previewOrigin,
    trace: 'retain-on-failure',
    launchOptions: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE } : {},
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 1000 } } },
    { name: 'mobile', use: { ...devices['Desktop Chrome'], viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } },
  ],
  webServer: {
    command: `npm run preview -- --host 127.0.0.1 --port ${previewPort} --ignore-lock`,
    url: `${previewOrigin}/financial-report-rag/`,
    reuseExistingServer: false,
    timeout: 30000,
  },
});
