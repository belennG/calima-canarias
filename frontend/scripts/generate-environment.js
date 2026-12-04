// Reads the repo's shared .env and writes src/app/environment.ts, so the browser
// bundle gets the ArcGIS API key and the Sentry DSN without either living in committed
// source. Runs automatically before `npm start` / `npm run build` (see package.json).

const fs = require('fs');
const path = require('path');

require('dotenv').config({ path: path.join(__dirname, '..', '..', '.env') });

const apiKey = process.env.ARCGIS_API_KEY;
if (!apiKey) {
  throw new Error('ARCGIS_API_KEY is not set in the repo .env - see .env.example');
}

// No default for local dev alone - production sets this to the deployed backend's URL.
const apiBaseUrl = process.env.API_BASE_URL || 'http://localhost:8000';

// Sentry error reporting (src/main.ts). An empty DSN turns it off, as in CI builds and
// local runs without one. On Netlify, CONTEXT ("production", "deploy-preview", ...) and
// COMMIT_REF are set for every build, so errors are tagged with where and which commit
// they came from.
const sentryDsn = process.env.SENTRY_FRONTEND_DSN || '';
const sentryEnvironment = process.env.SENTRY_ENVIRONMENT || process.env.CONTEXT || 'development';
const sentryRelease = process.env.COMMIT_REF || '';

const outPath = path.join(__dirname, '..', 'src', 'app', 'environment.ts');
fs.writeFileSync(
  outPath,
  `export const ARCGIS_API_KEY = '${apiKey}';\n` +
    `export const API_BASE_URL = '${apiBaseUrl}';\n` +
    `export const SENTRY_DSN = '${sentryDsn}';\n` +
    `export const SENTRY_ENVIRONMENT = '${sentryEnvironment}';\n` +
    `export const SENTRY_RELEASE = '${sentryRelease}';\n`,
);
console.log('Generated src/app/environment.ts from the repo .env');
