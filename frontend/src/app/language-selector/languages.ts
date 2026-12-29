// The site's languages and where each one lives. Angular builds one copy per language
// (angular.json): Spanish at the root, the others under their own folder.

export type Language = 'es' | 'en' | 'de';

export const LANGUAGES: readonly { code: Language; label: string }[] = [
  { code: 'es', label: 'Español' },
  { code: 'en', label: 'English' },
  { code: 'de', label: 'Deutsch' },
];

const STORAGE_KEY = 'alisios-lang';

/** '/historial' → '/en/historial'. Spanish has no prefix. */
export function localizedPath(language: Language, path: string): string {
  return language === 'es' ? path : `/${language}${path}`;
}

/**
 * Where to send a visitor who opens the Spanish copy but chose another language before, or
 * null to stay. Only the Spanish copy sends anyone away: a link to /en or /de already says
 * which language it wants. If the Spanish copy is ever served at such an address (a missing
 * redirect on the server), it stays too: sending it on would add a prefix on every load.
 */
export function savedLanguagePath(
  current: string,
  saved: string | null,
  path: string,
): string | null {
  const language = LANGUAGES.find(({ code }) => code === saved)?.code;
  const hasPrefix = LANGUAGES.some(({ code }) => new RegExp(`^/${code}(/|$)`).test(path));
  return current === 'es' && !hasPrefix && language && language !== 'es'
    ? localizedPath(language, path)
    : null;
}

// Storage can be blocked (private mode, browser settings): the site works without it, it
// just does not remember the choice.
export function readSavedLanguage(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}

export function saveLanguage(language: Language): void {
  try {
    localStorage.setItem(STORAGE_KEY, language);
  } catch {
    // Not remembered; the link still opens the page in that language.
  }
}
