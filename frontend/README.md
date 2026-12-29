# Frontend

The Angular app for [Alisios Canarios](../README.md): standalone components and signals,
maps with the ArcGIS Maps SDK for JavaScript, charts drawn as SVG. Netlify builds `main`
for the live site and every pull request as a deploy preview.

## Run it

The API has to be running first (see the root README). Then:

```bash
npm install
npm start
```

Open http://localhost:4200. Before `npm start`, `npm run build` and `npm test`,
`scripts/generate-environment.js` writes `src/app/environment.ts` (gitignored) from the
repository's `.env`:

- `ARCGIS_API_KEY`: required, for the basemap.
- `API_BASE_URL`: the API, `http://localhost:8000` if unset.
- `SENTRY_FRONTEND_DSN`: optional; empty sends no error reports.

## Test and build

```bash
npm test         # unit tests (Vitest)
npm run build    # production build into dist/
```

The build fails if the initial bundle passes 4 MB (`angular.json` budgets). Each page is
lazy-loaded so the map code stays out of it (see `docs/decisions.md`).

## Texts and languages

Texts are written in Spanish and marked for translation: `i18n` on the element in a
template, or `$localize` in TypeScript.

```html
<h1 i18n>Metodología</h1>
<nav aria-label="Páginas" i18n-aria-label>
```
```ts
$localize`${days}:days: días`
```

The translations are in `src/locale/en.json` and `de.json`, by message id. After adding or
changing a text, the production build fails and names the missing ids; add them to both
files. `npx ng extract-i18n --format json --output-path <folder>` lists every id with its
Spanish text. The title and share preview in `index.html` are in `scripts/index-texts.js`.

The build makes one copy of the site per language: Spanish at `/`, the others at `/en/` and
`/de/`. `npm start` only serves Spanish, without the language selector. To try the others:

```bash
npm run build && npm run preview
```

## Layout

```
src/app/
  app.routes.ts        the five pages, each lazy-loaded
  language-selector/   the language menu in the header
  now/                 Inicio: latest reading per station, over the CAMS accuracy grid
  episodes/            Historial (list, yearly chart, island cards) and the episode page
  forecast-accuracy/   Precisión del pronóstico
  methodology/         Metodología
```
