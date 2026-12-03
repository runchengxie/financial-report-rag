import type { MarkdownInstance } from 'astro';

export const docIds = ['guide', 'poc', 'human-run', 'a-share-models', 'validation-2026-12-02', 'validation-a-share-2026-12-02', 'memory', 'agent-collaboration', 'autogen', 'agent-experiments-2026-12-03'] as const;
type Locale = 'en' | 'zh-CN';
type DocId = (typeof docIds)[number];
type DocModule = MarkdownInstance<Record<string, unknown>>;

// From site/src/lib, three parent segments resolve to the repository root.
// Only the explicit catalog entries below are exposed; internal plans never enter the glob.
const modules = import.meta.glob<DocModule>('../../../docs/*.md', { eager: true });
const catalog: Record<Locale, Record<DocId, { title: string; description: string }>> = {
  en: {
    memory: { title: 'Bounded conversation memory', description: 'Carry supported intent slots across recorded turns, with explicit reset, isolation, clarification and evidence cutoff boundaries.' },
    'agent-collaboration': { title: 'Worker and verifier review', description: 'Reproduce bounded LangChain review with separate role contexts, read-only evidence tools and a deterministic publication guard.' },
    autogen: { title: 'AutoGen comparison', description: 'Understand the optional archived-framework adapter, structured claims, refusal boundaries and incomplete usage accounting.' },
    'agent-experiments-2026-12-03': { title: 'Memory and agent experiment results', description: 'Read the 24-conversation engineering checks and six-question development comparison, including latency, refusals and limits.' },
    poc: { title: 'PoC briefing and acceptance', description: 'Prepare a financial evidence demonstration, agree acceptance criteria and record open validation work.' },
    'human-run': { title: 'Blind evaluation runner', description: 'Run exported questions against an acquired A-share corpus and preserve scoring inputs with raw results.' },
    guide: { title: 'Guide', description: 'Reproduce the Apple FY2024 workflow and check its rule scope. The guide explains evidence cutoffs and refusals.' },
    'a-share-models': { title: 'A-share reports and local models', description: 'Reproduce the workflow for six pinned annual reports. Check CNY metric definitions and local model comparisons.' },
    'validation-2026-12-02': { title: 'Exploration validation', description: 'The 2026-12-02 record covers one Apple report. It documents synthetic tests and local real-PDF checks, with further validation listed as pending.' },
    'validation-a-share-2026-12-02': { title: 'A-share validation', description: 'The 2026-12-02 record covers six reports and 60 provisional cases cross-reviewed by agents. Human gold-standard review and blind holdout evaluation remain pending.' },
  },
  'zh-CN': {
    memory: { title: '有界会话记忆', description: '在记录的多轮对话中保留支持的意图字段，明确重置、隔离、澄清和证据截止日期的边界。' },
    'agent-collaboration': { title: '工作者与核验者协作', description: '复现有界的 LangChain 核验流程，了解独立角色上下文、只读证据工具及确定性答案发布检查。' },
    autogen: { title: 'AutoGen 对照', description: '了解可选的已归档框架适配器、结构化结论、拒答边界，以及不完整的用量统计。' },
    'agent-experiments-2026-12-03': { title: '会话记忆与智能体实验结果', description: '查看 24 组对话的工程检查和六题开发样本对比，包括延迟、拒答及适用范围。' },
    poc: { title: 'PoC 讲解与验收', description: '准备财报证据演示，约定验收条件，记录待验证事项。' },
    'human-run': { title: '盲测运行工具', description: '使用已获取的 A 股报告运行导出问题，保存评分输入和原始结果。' },
    guide: { title: '使用指南', description: '复现 Apple 2024 财年工作流程，查看规则支持范围。指南说明证据截止日期和拒答行为。' },
    'a-share-models': { title: 'A 股年报与本地模型', description: '复现六份固定年报的工作流程，核对人民币指标口径和本地模型对比结果。' },
    'validation-2026-12-02': { title: '探索验证记录', description: '2026-12-02 的记录覆盖一份 Apple 年报，说明合成测试和真实 PDF 本地检查的结果，并列出待验证范围。' },
    'validation-a-share-2026-12-02': { title: 'A 股验证记录', description: '2026-12-02 的记录覆盖六份年报和 60 个暂定用例，由智能体交叉复核。人工金标准复核与盲测留出集评估处于待开展阶段。' },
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
