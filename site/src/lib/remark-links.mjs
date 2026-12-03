const docIds = new Set(['guide', 'poc', 'human-run', 'a-share-models', 'validation-2026-12-02', 'validation-a-share-2026-12-02', 'memory', 'agent-collaboration', 'autogen', 'agent-experiments-2026-12-03']);

/** Convert only published repository Markdown links to static site routes. */
export default function remarkLinks({ base = '/' } = {}) {
  const prefix = `/${base.split('/').filter(Boolean).join('/')}`.replace(/\/$/, '');
  return function transform(tree) {
    function visit(node) {
      if (node.type === 'code' || node.type === 'inlineCode') return;
      if ((node.type === 'link' || node.type === 'definition') && typeof node.url === 'string') {
        const url = node.url;
        if (!/^(?:[a-z][a-z\d+.-]*:|\/\/|#)/i.test(url)) {
          const match = url.match(/^([^?#]+)\.md([?#].*)?$/);
          if (match) {
            const name = match[1].split('/').pop();
            const chinese = name.endsWith('.zh-CN');
            const id = chinese ? name.slice(0, -6) : name;
            if (docIds.has(id) || id === 'README') {
              node.url = `${prefix}/${chinese ? 'zh-CN/' : ''}${id === 'README' ? '' : `docs/${id}/`}${match[2] ?? ''}`;
            }
          }
        }
      }
      if (Array.isArray(node.children)) node.children.forEach(visit);
    }
    visit(tree);
  };
}
