# Alisios Canarios

[![CI](https://github.com/belennG/calima-canarias/actions/workflows/ci.yml/badge.svg)](https://github.com/belennG/calima-canarias/actions/workflows/ci.yml)
[![Uptime](https://github.com/belennG/calima-canarias/actions/workflows/uptime.yml/badge.svg)](https://github.com/belennG/calima-canarias/actions/workflows/uptime.yml)

**Live site: [alisios-canarios.netlify.app](https://alisios-canarios.netlify.app/)** (in Spanish)
· Built by María Belén Gatti ([LinkedIn](https://www.linkedin.com/in/maria-belen-gatti/))

Saharan dust (calima) in the Canary Islands: a catalogue of every episode since 2013,
and how close the CAMS forecasts came to what the stations measured.

- **PM10** is the concentration of particles smaller than 10 µm in the air, in µg/m³.
  The islands' air quality stations measure it every hour. A typical day is around 20;
  during a strong calima it can pass 1,000.
- **CAMS**, the Copernicus Atmosphere Monitoring Service, is the EU's atmospheric
  composition service, run by ECMWF. Twice a day it publishes a global forecast, five
  days ahead, of what is in the air, desert dust included. Its grid is 0.4°, about 40 km:
  coarse for islands this small, and part of what this project measures.

[`docs/decisions.md`](docs/decisions.md) records the decisions behind what is built,
with the data that backs each one.

## Why this exists

Existing tools already cover parts of this: [Apalmet](https://www.apalmet.es/) (CAMS
forecast maps), AEMET / the WMO Barcelona Dust Regional Center (dust forecasts), the
Gobierno de Canarias air quality network (real-time data and a health index), and
[aqicn.org](https://aqicn.org/) (real-time air quality index).

None of them offer:

1. **A historical episode catalogue** — how many calima days per year and how intense,
   by island, since 2013.
2. **Forecast verification** — CAMS predicted X, the stations measured Y. Bias and hit
   rate by lead time (24h / 48h / 72h), tracked per year so model upgrades show up.

## What is built

- **Inicio:** the latest PM10 reading at every station, on a map. Underneath, each CAMS
  grid cell is coloured by how many of its days above 50 µg/m³ the 24-hour forecast
  caught (low, medium or high).
- **Historial:** calima days per year since 2013, and every episode as a card with a
  small map of the islands it reached, coloured by each island's peak. Episodes built on
  data the EEA has not validated yet are marked provisional.
- **Episode pages:** daily mean PM10 at each station, day by day, on a map with a time
  slider.
- **Precisión del pronóstico:** bias, MAE, probability of detection and false alarm ratio
  for PM10 > 50 µg/m³, by lead time and by year.
- **Metodología:** how each number is calculated, and its limitations.
- **Behind it:** hourly EEA ingestion, a daily CAMS download, daily episode detection
  and daily verification metrics, all on a schedule in production.

## Later versions

Planned, not built yet:

- **Version 2:** the site in English and German too; airport visibility from METAR,
  compared with PM10; episode pages that show the dust itself, not only the stations (a
  satellite image layer, and CAMS dust over the whole region, day by day); a written case
  study of the February 2020 episode; flagging PM10 readings from analysers that saturate
  during extreme episodes (today only readings the EEA marks invalid are left out); a
  comparison of the detected episodes with the official MITECO/CSIC record, year by
  year; GeoServer
  publishing stations and episodes as WMS/WFS; the Izaña high-altitude station; a daily
  bulletin written by an LLM, with an automated check that every number in it matches
  the data; email and Telegram alerts.
- **Version 3:** ocean chlorophyll before and after big episodes; a second dust model
  (MONARCH) if its archive is accessible.

## About the data: what 13 years can and can't tell us

Station data in this project starts in **2013**, because that is where the EEA's
*verified* air quality dataset for the Canary Islands begins — it is not an arbitrary
cutoff, it is where the authoritative source itself starts.

13 years is enough to describe the **recent evolution** of calima episodes — how many
per year, how intense, whether forecasts are improving. It is **not** enough, on its
own, to attribute a trend to climate change: climate studies normally need 30+ years of
record to separate a climate signal from natural year-to-year variability. For that
larger question, this project defers to published research rather than drawing its own
conclusion from a 13-year window, e.g.:

> Vasilakos, P. N., Upadhyay, A., Manousakas, M. I. et al. "Rising dust pollution across
> Europe in a changing climate." *Nature* **655**, 647–654 (2026).
> https://doi.org/10.1038/s41586-026-10743-w

That study documents a rise in desert dust intensity and frequency at monitored European
sites over the past decade, with the authors noting climate-driven desertification of the
Sahara as a likely (not definitively proven) contributor — the kind of claim a single
13-year regional series cannot support by itself, but a dedicated, longer-running,
continent-scale study can start to.

## Data sources and attribution

| Source | Used for | Licence / required attribution |
|---|---|---|
| [EEA Air Quality Download Service](https://eeadmz1-downloads-api-appservice.azurewebsites.net/swagger/index.html) | Hourly PM10 per station, 2013–now | CC BY 4.0 — "Air quality data: European Environment Agency (EEA), CC BY 4.0", with a link to the download service |
| [MITECO station layer](https://gis.miteco.gob.es/descargas/app/DescargaFichero?f=estaciones.zip) | Station coordinates (49 of 56 stations) | Spanish Law 37/2007 — "Origen de los datos: Ministerio para la Transición Ecológica y el Reto Demográfico (MITECO)", with the date of the last update |
| [Eurostat GISCO](https://ec.europa.eu/eurostat/web/gisco/geodata/statistical-units/territorial-units-statistics) | Island outlines on the Historial cards (NUTS 2024, 1:1M, simplified to 300 m) | "© EuroGeographics for the administrative boundaries", with the source acknowledged and the changes stated |
| [Copernicus Atmosphere Monitoring Service (CAMS)](https://atmosphere.copernicus.eu/) | Global atmospheric composition forecasts (PM10, dust AOD), 2015–now | CC BY — "Contains modified Copernicus Atmosphere Monitoring Service information [year]. Neither the European Commission nor ECMWF is responsible for any use that may be made of the Copernicus information or data it contains." |
| Gobierno de Canarias air quality network | The regional network whose stations report to the EEA | Gobierno de Canarias |
| [ArcGIS Maps SDK for JavaScript](https://developers.arcgis.com/) | Map rendering (basemap + station layer) | Powered by Esri |
| [Phosphor Icons](https://phosphoricons.com/) | The site icon (`sun-horizon`, bold) | MIT licence, © 2023 Phosphor Icons |
| MITECO/CSIC "Episodios naturales de partículas" annual reports | `official_episodes`, to compare our own detection with the published record (so far checked by hand for February 2020) | Ministerio para la Transición Ecológica |

See [`docs/data-sources.md`](docs/data-sources.md) for the full access notes, gotchas and
licence text behind each row above.

Data sources for later versions (METAR, ocean colour, a second dust model) will be added
here once they are actually ingested, not before.

## Project layout

```
backend/        FastAPI app, models, ingestion commands, analysis (see backend/README.md)
frontend/       Angular app
ops/            the droplet's crontab and scripts (ingestion lock, memory log), with tests
docs/           data-sources.md, decisions.md (decision records), incidents/ (write-ups)
spikes/         the first data exploration (notebooks), before the app existed
docker-compose.yml
```

## Running it locally

You need Docker, [uv](https://docs.astral.sh/uv/) and Node.js. The data is not in the
repository (`data/` is in `.gitignore`), so a fresh clone starts with an empty database;
the steps below fill it.

1. **Settings:** `cp .env.example .env`, then set `POSTGRES_USER`, `POSTGRES_PASSWORD`
   and `POSTGRES_DB` to any local values, and `ARCGIS_API_KEY` to an
   [ArcGIS Location Platform](https://location.arcgis.com/) key for the basemap.
   `CDSAPI_URL` and `CDSAPI_KEY`, from a free Copernicus ADS account, are only needed to
   download CAMS.
2. **Database and API:** `docker compose up -d` starts Postgres + PostGIS and the API at
   http://localhost:8000. Then create the tables:
   ```bash
   cd backend && uv run alembic upgrade head
   ```
3. **Raw station data:** the notebooks in `spikes/` (`cd spikes && uv run jupyter lab`)
   produce the files the ingestion reads:
   - `01_eea_metadata.ipynb`: the EEA station registry;
   - `02_eea_download.ipynb`: the verified hourly PM10 archive, 2013 onwards;
   - `03_station_coordinates.ipynb`: station coordinates, from the MITECO station layer
     (download and unzip it into `data/raw/miteco_stations/` first; the link is in the
     sources table above).
4. **Load it**, from `backend/`. Each command is safe to run again:
   ```bash
   uv run calima-ingest stations
   uv run calima-ingest measurements
   uv run calima-ingest download-measurements-up-to-date
   uv run calima-ingest measurements-up-to-date
   uv run calima-ingest detect-episodes
   ```
   That fills Inicio's stations and Historial. Loading the verified archive (about 5.5
   million hourly rows) takes around 10 minutes.
5. **CAMS, optional and slow:** `uv run calima-ingest download-cams-latest` fetches the
   last 7 days. The years 2015–2025 come from `spikes/src/spikes/download_cams.py` (run
   from `spikes/` with `CDSAPI_URL` and `CDSAPI_KEY` exported), which waits hours in the
   Copernicus queue. Then `uv run calima-ingest cams-forecasts` and
   `uv run calima-ingest compute-verification` fill Precisión and Inicio's grid.
6. **Frontend:**
   ```bash
   cd frontend && npm install && npm start
   ```
   Open http://localhost:4200. It reads `ARCGIS_API_KEY` from the same `.env` and talks to
   the API on port 8000.

[`backend/README.md`](backend/README.md) lists every ingestion command and how to add a
migration.

## Architecture

Angular frontend on Netlify, talking to a FastAPI backend behind Caddy (HTTPS) on a single
DigitalOcean droplet. Cron jobs on that same droplet run the ingestion CLI against the
external data sources and write straight into Postgres — there is no separate ingestion
server: EEA measurements every hour, the CAMS forecast and the verification metrics
once a day, and episode detection once a day. GitHub Actions builds and tests on every push, and publishes the backend image to
GHCR on merge to `main`; the droplet pulls that image when redeployed.

```mermaid
flowchart LR
    Browser["Browser"] -->|HTTPS| Frontend["Angular frontend\n(Netlify)"]
    Frontend -->|HTTPS| Caddy["Caddy\n(reverse proxy)"]

    subgraph Droplet["DigitalOcean droplet"]
        Caddy --> API["FastAPI"]
        API --> DB[("Postgres + PostGIS")]
        Cron["Cron: ingestion CLI\n(hourly EEA, daily CAMS,\ndaily episode detection)"] --> DB
    end

    Cron -->|download| EEA["EEA Air Quality\nDownload Service"]
    Cron -->|download| CAMS["CAMS\n(Copernicus ADS)"]

    CI["GitHub Actions\n(lint, test, build)"] -->|push image| GHCR[("GHCR")]
    GHCR -.->|pull on deploy| API
    Uptime["GitHub Actions\n(uptime check, every 15 min)"] -.->|HTTPS| Caddy

    Frontend -.->|errors| Sentry["Sentry\n(error reports, EU)"]
    API -.->|errors| Sentry
    Cron -.->|errors| Sentry
```

GitHub renders this diagram automatically wherever this file is viewed on github.com.

### Running in production

- **Self-healing:** every container restarts after a crash or a droplet reboot.
- **One ingestion job at a time:** the cron jobs share a lock (`ops/run-ingestion.sh`),
  so two memory-heavy Python processes never run beside the API at once.
- **Monitored from outside:** a scheduled GitHub Actions workflow checks every 15 minutes
  that the API answers and that its newest reading is under 6 hours old. A failure emails
  the maintainer.
- **Measured:** memory and swap use are logged every 10 minutes, to decide with data
  whether the 1 GB droplet is enough.
- **Restarted when hung:** a cron job restarts the API when Docker's health check marks
  it unhealthy (alive, but not answering), which the restart policy alone never does.
- **Backed up:** a nightly `pg_dump`, copied off the droplet every day, and tested by
  restoring it into a fresh database.
- **Pinned deploys:** the droplet runs one CI build, named by its commit SHA, never
  `latest`. `ops/deploy.sh <sha>` deploys it, and the same command with the previous SHA
  rolls back.
- **Errors reported:** errors in the API, the cron ingestion jobs and visitors' browsers
  go to Sentry (EU region), tagged with the deployed commit. Reports leave out visitor IP
  addresses and location, cookies and local variables
  ([decision](docs/decisions.md#2026-12-04--error-reporting-with-sentry-errors-only-without-visitor-ips)).

Most of these came out of a real outage, written up in
[`docs/incidents/2026-12-03-api-out-of-memory.md`](docs/incidents/2026-12-03-api-out-of-memory.md):
the API was killed for running out of memory and stayed down for 23 hours.

## Database schema

One row per station (`stations`), with three tables hanging off it by `station_code`:
hourly measurements, CAMS forecasts, and the episodes we detect. Each episode has one
row per island it reached (`episode_islands`), with that island's own dates and peak.
`official_episodes` is unrelated at the database level — it is the MITECO/CSIC published
record, used to check our own detection by eye, not joined against it. Not shown:
`verification_results`, where the daily job stores the forecast metrics as JSON for the
API to read (see `docs/decisions.md`).

```mermaid
erDiagram
    STATIONS ||--o{ MEASUREMENTS : "measured at"
    STATIONS ||--o{ CAMS_FORECASTS : "forecast at"
    STATIONS ||--o{ EPISODES : "peaked at"
    EPISODES ||--|{ EPISODE_ISLANDS : "reached"

    STATIONS {
        string station_code PK
        string eea_code
        string name
        string island
        float altitude_m
        string station_type
        string station_area
        geometry location
    }
    MEASUREMENTS {
        string station_code PK, FK
        datetime start_utc PK
        float value
        int validity
        string dataset
    }
    CAMS_FORECASTS {
        string station_code PK, FK
        datetime run_time PK
        int lead_time_hours PK
        datetime valid_time
        float pm10_forecast_ugm3
        float dust_aod_550
    }
    EPISODES {
        int id PK
        date start_date
        date end_date
        float peak_value
        string peak_station_code FK
        string definition_version
        string data_status
    }
    EPISODE_ISLANDS {
        int episode_id PK, FK
        string island PK
        date start_date
        date end_date
        float peak_value
    }
    OFFICIAL_EPISODES {
        int id PK
        string region
        string dust_type
        date start_date
        date end_date
        string source_report
    }
```

GitHub renders this diagram automatically wherever this file is viewed on github.com.

## How this was built

I built this with [Claude Code](https://claude.com/product/claude-code), Anthropic's
coding agent, as an assistant: it wrote most of the code, and the decisions were mine.
[`CLAUDE.md`](CLAUDE.md) is the brief it works from: the scope, the data sources and the
rules. Plan before code, explain each choice and its alternatives, tests for every piece
of logic, no new dependency without asking, one branch and one pull request per feature,
CI green before merging.

**On the frontend**, my own field, it did what it was asked, and much of what makes the
site feel finished came from me asking for it:

- On phones, its first fix was to let the desktop links wrap onto two lines. I asked for
  a real mobile navigation instead, which became the bottom tab bar.
- Its first pages showed "Cargando..." while loading but had no error state, so a failed
  request left them loading forever. I caught it while testing; every page now has
  loading, error and retry.
- Marking episodes built on unvalidated EEA data as provisional was my call, and so was
  rewriting the Metodología page, whose first version read like AI-written text.

**On the backend, the data and the operations**, which I am learning with this project,
it worked more like a teacher: it laid out the options and their trade-offs, I chose, and
each choice is written down with its reasons in [`docs/decisions.md`](docs/decisions.md).
I had not worked as a backend developer or run anything in production before this
project, so there are surely patterns an experienced engineer would do differently. I
would like to hear about them.

Throughout, I reviewed the pull requests, ran every production deploy and database
migration myself, and kept a log of what it got wrong and how each mistake was caught.

## About

I'm María Belén Gatti, a frontend developer (Vue, TypeScript) moving into full-stack and
geospatial work. This project is where I am learning the backend, SQL, GIS and DevOps
side: from downloading the data to running it in production.
[LinkedIn](https://www.linkedin.com/in/maria-belen-gatti/)
