// The language this build of the site is in. Angular builds one copy per language and
// replaces `$localize.locale` with that copy's own; without it (`ng serve`, tests) the page
// is in Spanish, the language the texts are written in.
export const LOCALE = $localize.locale ?? 'es';
