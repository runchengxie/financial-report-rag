import type { Locale } from './paths';

/** Presentation only: keep arbitrary-precision source decimals out of Number. */
export function formatRecordedDecimal(value: string, locale: Locale): string {
  if (!/^-?\d+(?:\.\d+)?$/.test(value)) throw new Error('Invalid recorded decimal');
  const negative = value.startsWith('-');
  const [integer, fraction] = (negative ? value.slice(1) : value).split('.');
  const grouped = new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(BigInt(integer));
  const separator = new Intl.NumberFormat(locale).formatToParts(1.1).find(p => p.type === 'decimal')!.value;
  return `${negative ? '-' : ''}${grouped}${fraction === undefined ? '' : separator + fraction}`;
}

export function formatRecordedDate(value: string, locale: Locale): string {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) throw new Error('Invalid recorded date');
  const date = new Date(`${value}T00:00:00Z`);
  if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== value) throw new Error('Invalid recorded date');
  return new Intl.DateTimeFormat(locale, { year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'UTC' }).format(date);
}

export type MemoryField = keyof import('./agent-records').RecordedMemoryTurn['context'];
export type MemoryFieldState = 'initial' | 'retained' | 'updated' | 'cleared' | 'pending' | 'empty' | 'isolated';

/** Compare saved intent state, not model reasoning or a reconstructed user instruction. */
export function memoryFieldState(
  previous: import('./agent-records').RecordedMemoryTurn | undefined,
  current: import('./agent-records').RecordedMemoryTurn,
  field: MemoryField,
): MemoryFieldState {
  if (field === 'metric' && current.code === 'ambiguous_profit') return 'pending';
  const value = current.context[field];
  const before = previous?.context[field];
  if (current.newActor && value === undefined) return 'isolated';
  if (value === undefined) return before === undefined ? 'empty' : 'cleared';
  if (!previous) return 'initial';
  return value === before ? 'retained' : 'updated';
}
