import { isDevMode } from '@angular/core';

// The language this build of the site is in. Angular builds one copy per language and sets
// `$localize.locale` to that copy's own. Unit tests have none: the texts are then in
// Spanish, the language they are written in.
export const LOCALE = $localize.locale ?? 'es';

/**
 * Whether /en and /de exist. Only the production build makes them: `ng serve` answers those
 * addresses with the Spanish copy, so nothing may link or redirect to them there.
 */
export function hasEveryLanguage(): boolean {
  return !isDevMode();
}
