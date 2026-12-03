import test from 'node:test';
import assert from 'node:assert/strict';
import remarkLinks from '../src/lib/remark-links.mjs';

function rewrite(url, base = '/financial-report-rag/') {
  const link = { type: 'link', url, children: [] };
  const tree = { type: 'root', children: [{ type: 'blockquote', children: [link] }] };
  remarkLinks({ base })(tree);
  return link.url;
}
test('rewrites deep relative docs and preserves query and hash', () => {
  assert.equal(rewrite('../../../docs/guide.md?view=full#workflow'), '/financial-report-rag/docs/guide/?view=full#workflow');
  assert.equal(rewrite('./a-share-models.md'), '/financial-report-rag/docs/a-share-models/');
});
test('language switches follow the target filename', () => {
  assert.equal(rewrite('guide.zh-CN.md#范围'), '/financial-report-rag/zh-CN/docs/guide/#范围');
  assert.equal(rewrite('guide.md'), '/financial-report-rag/docs/guide/');
  assert.equal(rewrite('../README.zh-CN.md?from=docs#scope'), '/financial-report-rag/zh-CN/?from=docs#scope');
  assert.equal(rewrite('../../README.md'), '/financial-report-rag/');
});
test('normalizes root and non-trailing-slash bases', () => {
  assert.equal(rewrite('guide.md', '/'), '/docs/guide/');
  assert.equal(rewrite('guide.md', '/financial-report-rag'), '/financial-report-rag/docs/guide/');
});
test('preserves external, anchor, unknown and non-Markdown links', () => {
  for (const url of ['https://example.org/guide.md', '//example.org/guide.md', '#scope', 'mailto:a@example.org', 'other.md', 'guide.md.backup', 'image.png']) assert.equal(rewrite(url), url);
});
test('rewrites reference definitions without modifying code', () => {
  const tree = { type: 'root', children: [
    { type: 'definition', url: 'validation-2026-12-02.zh-CN.md' },
    { type: 'code', value: '[guide](guide.md)' },
    { type: 'inlineCode', value: '[guide](guide.md)' },
  ] };
  remarkLinks({ base: '/' })(tree);
  assert.equal(tree.children[0].url, '/zh-CN/docs/validation-2026-12-02/');
  assert.equal(tree.children[1].value, '[guide](guide.md)');
  assert.equal(tree.children[2].value, '[guide](guide.md)');
});

test('routes PoC and blind-run instructions in both languages', () => {
  for (const id of ['poc', 'human-run']) {
    assert.equal(rewrite(`${id}.md`), `/financial-report-rag/docs/${id}/`);
    assert.equal(rewrite(`${id}.zh-CN.md`), `/financial-report-rag/zh-CN/docs/${id}/`);
  }
});

test('routes only the four reviewed agent guides in both locales', () => {
  for (const id of ['memory', 'agent-collaboration', 'autogen', 'agent-experiments-2026-12-03']) {
    assert.equal(rewrite(`../${id}.md#scope`), `/financial-report-rag/docs/${id}/#scope`);
    assert.equal(rewrite(`${id}.zh-CN.md`), `/financial-report-rag/zh-CN/docs/${id}/`);
  }
  for (const url of ['superpowers/specs/internal.md', 'agent-future.md', 'responses-case.json']) assert.equal(rewrite(url), url);
});
