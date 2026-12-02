import type { MarkdownInstance } from 'astro';

export const docIds = ['guide', 'a-share-models', 'validation-2026-12-02', 'validation-a-share-2026-12-02'] as const;
type Locale = 'en' | 'zh-CN';
type DocId = (typeof docIds)[number];
type DocModule = MarkdownInstance<Record<string, unknown>>;

// From site/src/lib, three parent segments resolve to the repository root.
// Only the eight explicit entries below are exposed; internal plans never enter the glob.
const modules = import.meta.glob<DocModule>('../../../docs/*.md', { eager: true });
const catalog: Record<Locale, Record<DocId, { title: string; description: string }>> = {
  en: {
    guide: { title: 'Guide', description: 'Scope and reproduction · Apple FY2024 · bounded rules, evidence cutoffs and refusal behavior.' },
    'a-share-models': { title: 'A-share reports and local models', description: 'Scope and reproduction · six pinned annual reports · CNY metric definitions and local model comparisons.' },
    'validation-2026-12-02': { title: 'Exploration validation', description: '2026-12-02 · one Apple report · synthetic tests and local real-PDF checks, with unvalidated areas separated.' },
    'validation-a-share-2026-12-02': { title: 'A-share validation', description: '2026-12-02 · six reports, 60 provisional cases · agent cross-review; no human gold or blind holdout.' },
  },
  'zh-CN': {
    guide: { title: '使用指南', description: '范围与复现 · Apple 2024 财年 · 受限规则、证据截止日期与拒答行为。' },
    'a-share-models': { title: 'A 股年报与本地模型', description: '范围与复现 · 六份固定年报 · 人民币指标口径与本地模型对比。' },
    'validation-2026-12-02': { title: '探索验证记录', description: '2026-12-02 · 一份 Apple 年报 · 分别记录合成测试、真实 PDF 本地检查及未验证范围。' },
    'validation-a-share-2026-12-02': { title: 'A 股验证记录', description: '2026-12-02 · 六份年报、60 个暂定用例 · 智能体交叉复核，未经人工金标准或盲测验证。' },
  },
};

export function getDocs(locale: Locale) {
  return docIds.map((id) => {
    const filename = `${id}${locale === 'zh-CN' ? '.zh-CN' : ''}.md`;
    const source = modules[`../../../docs/${filename}`];
    if (!source) throw new Error(`Missing published document: ${filename}`);
    return { id, ...catalog[locale][id], Content: source.Content, getHeadings: source.getHeadings };
  });
}

export function getDoc(locale: Locale, id: string) {
  return getDocs(locale).find((doc) => doc.id === id);
}
