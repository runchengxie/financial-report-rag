import { defineConfig } from 'astro/config';
import { unified } from '@astrojs/markdown-remark';
import { resolve } from 'node:path';
import { tmpdir } from 'node:os';
import remarkLinks from './src/lib/remark-links.mjs';

const base = process.env.SITE_BASE_PATH || '/financial-report-rag';
const output = resolve(process.env.SITE_OUTPUT_DIR || `${tmpdir()}/financial-report-rag-site/dist`);
const cache = resolve(process.env.SITE_CACHE_DIR || `${tmpdir()}/financial-evidence-site-cache`);
export default defineConfig({
  site: 'https://runchengxie.github.io',
  base,
  trailingSlash: 'always',
  output: 'static',
  outDir: output,
  cacheDir: cache,
  markdown: { shikiConfig: { themes: { light: 'github-light', dark: 'github-dark' } }, processor: unified({ remarkPlugins: [[remarkLinks, { base }]] }) },
  vite: { server: { fs: { allow: ['..'] } } },
});
