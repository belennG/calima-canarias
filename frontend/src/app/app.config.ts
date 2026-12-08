import { ApplicationConfig, ErrorHandler, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideHttpClient } from '@angular/common/http';
import { PreloadAllModules, provideRouter, withPreloading } from '@angular/router';
import * as Sentry from '@sentry/angular';
import { routes } from './app.routes';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    // Errors Angular catches (in templates, lifecycle hooks, event handlers) go to
    // Sentry as well as to the console.
    { provide: ErrorHandler, useValue: Sentry.createErrorHandler() },
    // Pages are lazy-loaded (see app.routes.ts); once the first one is shown, the router
    // downloads the rest in the background so the next click does not wait.
    provideRouter(routes, withPreloading(PreloadAllModules)),
    provideHttpClient()
  ]
};
