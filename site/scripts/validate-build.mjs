import assert from 'node:assert/strict';
import { readFile, readdir, stat } from 'node:fs/promises';
import { resolve, extname } from 'node:path';

const output = resolve(process.env.SITE_OUTPUT_DIR || '');
assert(process.env.SITE_OUTPUT_DIR, 'Set SITE_OUTPUT_DIR to the external build directory');
const base = (process.env.SITE_BASE_PATH || '/financial-report-rag').replace(/\/$/, '');
async function walk(path) {
  const entries = await readdir(path, { withFileTypes: true });
  return (await Promise.all(entries.map(entry => entry.isDirectory() ? walk(resolve(path, entry.name)) : resolve(path, entry.name)))).flat();
}
const files = await walk(output);
const html = files.filter(file => file.endsWith('.html'));
assert.equal(html.length, 12, 'Only the two homes, two indexes and eight allowlisted docs are published');
for (const file of files) {
  assert(!/\.(?:pdf|onnx|gguf|sqlite3?|py|pat|env)$/i.test(file), `Disallowed publication asset: ${file}`);
  if (!['.html', '.js', '.css', '.json', '.txt', '.svg'].includes(extname(file))) continue;
  const content = await readFile(file, 'utf8');
  assert(!/\/home\/richard|\/run\/media\/richard|github_pat_[A-Za-z0-9_]+|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----/.test(content), `Private content in ${file}`);
}
for (const file of html) {
  const content = await readFile(file, 'utf8');
  assert(!/docs\/superpowers/.test(content), 'Internal planning documents must not be published');
  assert(/<html[^>]*lang="(?:en|zh-CN)"/.test(content), `Missing supported locale: ${file}`);
  for (const match of content.matchAll(/(?:href|src)="([^"]+)"/g)) {
    const href = match[1].replaceAll('&amp;', '&');
    if (/^(?:[a-z][a-z0-9+.-]*:|\/\/|#)/i.test(href)) continue;
    const parsed = new URL(href, `http://site.local${base}/${file.slice(output.length + 1).replace(/index\.html$/, '')}`);
    assert(parsed.pathname.startsWith(base + '/'), `Link escapes project base: ${href}`);
    let target = resolve(output, decodeURIComponent(parsed.pathname.slice(base.length + 1)));
    if (parsed.pathname.endsWith('/')) target = resolve(target, 'index.html');
    assert((await stat(target)).isFile(), `Broken internal link ${href} in ${file}`);
  }
}
console.log(`Validated ${html.length} pages: base paths, local links and publication boundaries`);
