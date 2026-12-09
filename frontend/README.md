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

## Layout

```
src/app/
  app.routes.ts        the five pages, each lazy-loaded
  now/                 Inicio: latest reading per station, over the CAMS accuracy grid
  episodes/            Historial (list, yearly chart, island cards) and the episode page
  forecast-accuracy/   Precisión del pronóstico
  methodology/         Metodología
```
