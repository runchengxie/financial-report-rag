export type Locale = 'en' | 'zh-CN';

export function pathFor(locale: Locale, path = ''): string {
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  const suffix = path.replace(/^\/+|\/+$/g, '');
  return `${base}/${locale === 'zh-CN' ? 'zh-CN/' : ''}${suffix ? suffix + '/' : ''}`;
}
