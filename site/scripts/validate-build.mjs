import assert from 'node:assert/strict';
import { readFile, readdir, stat } from 'node:fs/promises';
import { resolve, extname, relative } from 'node:path';

const output = resolve(process.env.SITE_OUTPUT_DIR || '');
assert(process.env.SITE_OUTPUT_DIR, 'Set SITE_OUTPUT_DIR to the external build directory');
const base = (process.env.SITE_BASE_PATH || '/financial-report-rag').replace(/\/$/, '');
async function walk(path) {
  const entries = await readdir(path, { withFileTypes: true });
  return (await Promise.all(entries.map(entry => {
    assert(!entry.isSymbolicLink(), `Publication cannot follow a symbolic link: ${entry.name}`);
    return entry.isDirectory() ? walk(resolve(path, entry.name)) : resolve(path, entry.name);
  }))).flat();
}
const files = await walk(output);
const html = files.filter(file => file.endsWith('.html'));
const routes = ['', 'docs/', 'docs/guide/', 'docs/poc/', 'docs/human-run/', 'docs/a-share-models/', 'docs/validation-2026-12-02/', 'docs/validation-a-share-2026-12-02/', 'docs/memory/', 'docs/agent-collaboration/', 'docs/autogen/', 'docs/agent-experiments-2026-12-03/'];
const expected = ['', 'zh-CN/'].flatMap(locale => routes.map(route => `${locale}${route}index.html`));
assert.deepEqual(html.map(file => relative(output, file).replaceAll('\\', '/')).sort(), expected.sort(), 'Published routes must match the reviewed allowlist');
for (const file of files) {
  assert(['.html', '.js', '.css', '.svg'].includes(extname(file)), `Unreviewed publication asset: ${file}`);
  const content = await readFile(file, 'utf8');
  assert(!/\/(?:home|Users)\/[^/\s"'<>]+\/|\/run\/media\/[^/\s"'<>]+\/|[A-Za-z]:\\Users\\[^\\\s"'<>]+\\|github_pat_[A-Za-z0-9_]+|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----/.test(content), `Private content in ${file}`);
}
for (const file of html) {
  const content = await readFile(file, 'utf8');
  assert(!/docs\/superpowers/.test(content), 'Internal planning documents must not be published');
  assert(/<html[^>]*lang="(?:en|zh-CN)"/.test(content), `Missing supported locale: ${file}`);
  for (const match of content.matchAll(/(?:href|src)="([^"]+)"/g)) {
    const href = match[1].replaceAll('&amp;', '&');
    if (/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(href)) continue;
    const parsed = new URL(href, `http://site.local${base}/${file.slice(output.length + 1).replace(/index\.html$/, '')}`);
    assert(parsed.pathname.startsWith(base + '/'), `Link escapes project base: ${href}`);
    let target = resolve(output, decodeURIComponent(parsed.pathname.slice(base.length + 1)));
    if (parsed.pathname.endsWith('/')) target = resolve(target, 'index.html');
    assert(files.includes(target), `Link target is outside the publication artifact: ${href}`);
    assert((await stat(target)).isFile(), `Broken internal link ${href} in ${file}`);
    if (parsed.hash && target.endsWith('.html')) {
      const fragment = decodeURIComponent(parsed.hash.slice(1));
      const ids = [...(await readFile(target, 'utf8')).matchAll(/<[a-z][^>]*?\sid="([^"]+)"/gi)].map(match => match[1]);
      assert(ids.includes(fragment), `Broken local fragment ${href} in ${file}`);
    }
  }
}
console.log(`Validated ${html.length} pages: base paths, local links and publication boundaries`);
