import { bootstrapApplication } from '@angular/platform-browser';
import * as Sentry from '@sentry/angular';
import { appConfig } from './app/app.config';
import { App } from './app/app';
import { readSavedLanguage, savedLanguagePath } from './app/language-selector/languages';
import { hasEveryLanguage, LOCALE } from './app/locale';
import { SENTRY_DSN, SENTRY_ENVIRONMENT, SENTRY_RELEASE } from './app/environment';

// Before the app starts, so errors during startup are reported too. Errors only: no
// tracing or Session Replay (see docs/decisions.md). No DSN means the SDK stays off.
Sentry.init({
  dsn: SENTRY_DSN || undefined,
  environment: SENTRY_ENVIRONMENT,
  release: SENTRY_RELEASE || undefined,
  // The site has no accounts: no error report needs the visitor's IP address.
  dataCollection: { userInfo: false },
});

// Someone who chose English or German before goes to that copy, on the same page.
const { pathname, search, hash } = window.location;
const otherLanguage = hasEveryLanguage()
  ? savedLanguagePath(LOCALE, readSavedLanguage(), pathname + search + hash)
  : null;
if (otherLanguage) {
  window.location.replace(otherLanguage);
} else {
  bootstrapApplication(App, appConfig).catch((err) => console.error(err));
}
