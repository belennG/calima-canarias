import { ApplicationConfig, ErrorHandler, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import * as Sentry from '@sentry/angular';
import { routes } from './app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    // Errors Angular catches (in templates, lifecycle hooks, event handlers) go to
    // Sentry as well as to the console.
    { provide: ErrorHandler, useValue: Sentry.createErrorHandler() },
    provideRouter(routes),
    provideHttpClient()
  ]
};
