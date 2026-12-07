import { bootstrapApplication } from '@angular/platform-browser';
import * as Sentry from '@sentry/angular';
import { appConfig } from './app/app.config';
import { App } from './app/app';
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

bootstrapApplication(App, appConfig)
  .catch((err) => console.error(err));
