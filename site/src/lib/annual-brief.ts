import { formatRecordedDate, formatRecordedDecimal } from './agent-view.ts';
import { annualCode, annualText } from './annual-i18n.ts';
import type { Locale } from './paths';

type Fact = { value: string; source_value: string; source_unit: string; currency: string; period: string; period_type: string; definition: string; source_id: string; evidence_label: string; basis: string };
type Derived = { value: string; unit: string; formula: string; source_ids: string[]; evidence_label: string };
type Metric = { metric: string; current: Fact | null; previous: Fact | null; original_previous: Fact | null; comparison_status: string; change: Derived | null; growth_pct: Derived | null; growth_reason: string | null };
type Source = { source_id: string; title: string; published: string; sha256: string; pdf_page: number; source_url: string; report_fiscal_period: string; retrieved_at: string; evidence_label: string };
export type AnnualBrief = { schema_version: string; company: string; stock_code: string; current_period: string; previous_period: string; as_of: string; status: string; metrics: Metric[]; checks: { code: string; status: string; metric: string | null; source_ids: string[] }[]; sources: Source[]; limitations: string[]; questions: string[] };

export function safeSourceUrl(value: string): string | null {
  try {
    const url = new URL(value);
    if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password) return null;
    if (/^(?:localhost|127\.|0\.|10\.|192\.168\.|\[?::1\]?$)/i.test(url.hostname)) return null;
    return url.href;
  } catch { return null; }
}

/** Half-up presentation rounding; the unrounded Decimal remains in the evidence details. */
function roundedPercent(value: string, locale: Locale): string {
  if (!/^-?\d+(?:\.\d+)?$/.test(value)) throw new Error('Invalid recorded decimal');
  const negative = value.startsWith('-');
  const [integer, fraction = ''] = (negative ? value.slice(1) : value).split('.');
  const digits = fraction.padEnd(3, '0');
  const cents = BigInt(integer) * 100n + BigInt(digits.slice(0, 2)) + (digits[2] >= '5' ? 1n : 0n);
  const rounded = `${negative && cents !== 0n ? '-' : ''}${cents / 100n}.${(cents % 100n).toString().padStart(2, '0')}`;
  return formatRecordedDecimal(rounded, locale) + '%';
}

type ExactDecimal = { numerator: bigint; denominator: bigint };
function exactAmount(value: string): ExactDecimal {
  if (!/^-?\d{1,30}(?:\.\d{1,12})?$/.test(value)) throw new Error('Invalid recorded amount');
  const negative = value.startsWith('-');
  const [integer, fraction = ''] = (negative ? value.slice(1) : value).split('.');
  return { numerator: BigInt(integer + fraction) * (negative ? -1n : 1n), denominator: 10n ** BigInt(fraction.length) };
}
function sameAmount(a: string, b: string): boolean {
  const left = exactAmount(a), right = exactAmount(b);
  return left.numerator * right.denominator === right.numerator * left.denominator;
}
function validFact(fact: Fact | null, metric: string, period: string, reportPeriod: string, record: AnnualBrief): fact is Fact {
  if (!fact) return false;
  const normalized = exactAmount(fact.value), sourceAmount = exactAmount(fact.source_value);
  const scale = ({ '元': 1n, '千元': 1000n, '万元': 10000n } as Record<string, bigint>)[fact.source_unit];
  const sources = record.sources.filter(source => source.source_id === fact.source_id);
  if (sources.length !== 1) return false;
  const source = sources[0];
  try { formatRecordedDate(record.as_of, 'en'); formatRecordedDate(source.published, 'en'); } catch { return false; }
  return fact.evidence_label === 'fact_source_reported' && fact.currency === 'CNY'
    && fact.period_type === 'annual' && fact.period === period && fact.definition === metric
    && fact.basis === 'annual_as_presented' && scale !== undefined
    && normalized.numerator * sourceAmount.denominator === sourceAmount.numerator * normalized.denominator * scale
    && source.evidence_label === 'fact_source_reported' && source.report_fiscal_period === reportPeriod
    && source.published <= record.as_of && /^[a-f0-9]{64}$/.test(source.sha256)
    && Number.isInteger(source.pdf_page) && source.pdf_page > 0 && safeSourceUrl(source.source_url) !== null;
}
function validDerived(value: Derived | null, unit: string, sourceId: string, formula: string): value is Derived {
  return value !== null && value.evidence_label === 'derived_calculation' && value.unit === unit
    && value.formula === formula && value.source_ids.length > 0 && value.source_ids.every(id => id === sourceId);
}

/** Display recorded Decimal strings; never compute or infer financial values in the browser. */
export function annualBriefView(record: AnnualBrief, locale: Locale) {
  if (record.schema_version !== 'annual-brief.v1' || !['ready', 'ready_with_caveats', 'blocked'].includes(record.status)) throw new Error('Unsupported annual brief record');
  const t = (key: Parameters<typeof annualText>[1]) => annualText(locale, key);
  const amount = (fact: Fact | null) => {
    if (fact === null) return t('missing');
    if (fact.evidence_label !== 'fact_source_reported' || fact.currency !== 'CNY' || fact.period_type !== 'annual') throw new Error('Unsupported recorded fact');
    return formatRecordedDecimal(fact.value, locale);
  };
  return {
    company: record.company, stockCode: record.stock_code, currentPeriod: record.current_period, previousPeriod: record.previous_period,
    failure: record.status === 'blocked' ? annualCode(locale, record.checks.find(check => check.status === 'failed')?.code ?? 'evidence_unavailable') : '',
    cutoff: record.as_of, readiness: annualCode(locale, record.status), status: record.status,
    factLabel: t('fact'), derivedLabel: t('derived'),
    rows: record.metrics.map(row => {
      const currentValid = validFact(row.current, row.metric, record.current_period, record.current_period, record);
      const previousValid = validFact(row.previous, row.metric, record.previous_period, record.current_period, record);
      const originalValid = validFact(row.original_previous, row.metric, record.previous_period, record.previous_period, record);
      const periodsValid = /^FY\d{4}$/.test(record.current_period) && /^FY\d{4}$/.test(record.previous_period)
        && BigInt(record.current_period.slice(2)) === BigInt(record.previous_period.slice(2)) + 1n;
      const comparable = record.status !== 'blocked' && row.comparison_status === 'comparable'
        && ['revenue', 'attributable_net_income', 'adjusted_attributable_net_income'].includes(row.metric)
        && periodsValid && currentValid && previousValid && originalValid
        && row.current!.source_id === row.previous!.source_id && row.original_previous!.source_id !== row.current!.source_id
        && sameAmount(row.previous!.value, row.original_previous!.value)
        && (row.growth_reason === null || row.growth_reason === 'nonpositive_base' && exactAmount(row.previous!.value).numerator <= 0n);
      const changeAllowed = comparable && validDerived(row.change, 'CNY', row.current!.source_id, 'current - previous');
      const growthAllowed = comparable && row.growth_reason === null && exactAmount(row.previous!.value).numerator > 0n
        && validDerived(row.growth_pct, 'percent', row.current!.source_id, '(current - previous) / previous * 100');
      const displayComparison = ['comparable', 'recast_comparable'].includes(row.comparison_status) && !comparable ? 'unknown' : row.comparison_status;
      const derived = (value: Derived | null, allowed: boolean) => allowed && value !== null
        ? formatRecordedDecimal(value.value, locale) + (value.unit === 'percent' ? '%' : '') : t('notPublished');
      return {
        metric: row.metric, label: annualCode(locale, row.metric), current: amount(currentValid ? row.current : null), previous: amount(previousValid ? row.previous : null), original: amount(originalValid ? row.original_previous : null),
        comparison: annualCode(locale, displayComparison), comparisonStatus: displayComparison,
        change: derived(row.change, changeAllowed), growth: growthAllowed ? roundedPercent(row.growth_pct!.value, locale) : t('notPublished'), exactGrowth: derived(row.growth_pct, growthAllowed), reason: row.growth_reason ? annualCode(locale, row.growth_reason) : '',
        formula: growthAllowed ? row.growth_pct!.formula : '', changeFormula: changeAllowed ? row.change!.formula : '',
        facts: [currentValid ? row.current : null, previousValid ? row.previous : null, originalValid ? row.original_previous : null].filter((fact): fact is Fact => fact !== null).map(fact => ({
          period: fact.period, value: amount(fact), sourceAmount: `${formatRecordedDecimal(fact.source_value, locale)} ${fact.source_unit}`, sourceId: fact.source_id, basis: annualCode(locale, fact.basis),
        })),
      };
    }),
    checks: record.checks.map(check => ({ code: check.code, label: annualCode(locale, check.code), status: check.status, result: annualCode(locale, check.status), metric: check.metric ? annualCode(locale, check.metric) : '', sourceIds: check.source_ids })),
    sources: record.sources.map(source => ({ id: source.source_id, title: source.title, published: source.published, retrievedAt: source.retrieved_at, period: source.report_fiscal_period, page: source.pdf_page, hash: source.sha256, url: safeSourceUrl(source.source_url) })),
    limitations: record.limitations.map(code => annualCode(locale, code)), questions: record.questions.map(code => annualCode(locale, code)),
  };
}
