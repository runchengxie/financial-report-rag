export type ReplayLocale = 'en' | 'zh-CN';
export const replayIds = ['maotai', 'apple', 'cutoff'] as const;
export type ReplayId = (typeof replayIds)[number];

const sources = {
  maotai: { company: '贵州茅台 / Kweichow Moutai', fiscalPeriod: 'FY2024 (2024-01-01–2024-12-31)', published: '2025-04-03', page: 5, currency: 'CNY', unit: 'CNY', url: 'https://static.cninfo.com.cn/finalpage/2025-04-03/1222993920.PDF', identity: 'CNINFO · 1222993920', kind: 'disclosure', excerpt: '营业收入：170,899,152,276.34 元' },
  apple: { company: 'Apple Inc.', fiscalPeriod: 'FY2024 (ended 2024-09-28)', published: '2024-11-01', page: 32, currency: 'USD', unit: 'million USD', url: 'https://www.annualreports.com/HostedData/AnnualReportArchive/a/NASDAQ_AAPL_2024.pdf', identity: 'AnnualReports · NASDAQ_AAPL_2024', kind: 'mirror', excerpt: 'Total net sales: $391,035 million' },
} as const;

const catalogs = {
  en: {
    dateNote: 'Publication dates use offline registry values curated in the pinned source profiles.',
    evidence: 'Report evidence', title: 'Evidence replay', notice: 'Switch between recorded cases in this static browser replay. Run live questions in the local application.', cases: 'Replay cases',
    maotai: 'Moutai · FY2024 revenue', apple: 'Apple · FY2024 revenue', cutoff: 'Moutai · before publication', supported: 'Supported by the selected disclosure', refused: 'Refused · disclosure published after cutoff',
    answer: 'Revenue', company: 'Company', period: 'Fiscal period', published: 'Published', page: 'PDF page', currency: 'Currency', unit: 'Reported unit', source: 'Source identity', cutoffLabel: 'Evidence cutoff', basisLabel: 'Basis', basis: 'The replay quotes annual revenue directly in the selected report’s currency and unit.',
    refusal: 'The selected disclosure was published after the evidence cutoff. The replay refuses a numeric answer as of that date.', quote: 'Short source excerpt', disclosure: 'CNINFO disclosure host', mirror: 'Third-party mirror · AnnualReports', open: 'Open source PDF', unavailable: 'Excluded source · published after cutoff',
  },
  'zh-CN': {
    dateNote: '披露日期采用固定来源配置中的离线登记值。',
    evidence: '报告证据', title: '证据回放', notice: '在浏览器切换已记录案例。实时问答在本地应用运行。', cases: '回放案例',
    maotai: '贵州茅台 · 2024 财年营收', apple: 'Apple · 2024 财年营收', cutoff: '贵州茅台 · 披露前截止', supported: '所选披露支持该结果', refused: '拒答 · 披露日晚于截止日',
    answer: '营业收入', company: '公司', period: '财务期间', published: '披露日期', page: 'PDF 页码', currency: '币种', unit: '披露单位', source: '来源标识', cutoffLabel: '证据截止日期', basisLabel: '依据', basis: '按所选报告的币种与单位直接引用年度营收。',
    refusal: '所选报告的披露日期晚于证据截止日期。回放拒绝提供截至该日的数值答案。', quote: '来源短摘录', disclosure: '巨潮资讯披露平台', mirror: '第三方镜像 · AnnualReports', open: '打开来源 PDF', unavailable: '已排除来源 · 披露晚于截止日期',
  },
} as const;

export function getReplay(locale: ReplayLocale = 'en', id: ReplayId = 'maotai') {
  const copy = catalogs[locale];
  const refused = id === 'cutoff';
  const source = sources[id === 'apple' ? 'apple' : 'maotai'];
  return {
    id, copy, status: refused ? 'refused' : 'supported',
    statusLabel: refused ? copy.refused : copy.supported,
    value: refused ? null : id === 'apple' ? '391035' : '170899152276.34',
    answer: refused ? copy.refusal : id === 'apple' ? '391,035 million USD' : '170,899,152,276.34 CNY',
    cutoff: refused ? '2025-04-02' : null,
    source: { ...source, excerpt: refused ? null : source.excerpt, label: source.kind === 'mirror' ? copy.mirror : copy.disclosure },
    basis: refused ? copy.refusal : copy.basis,
  };
}
