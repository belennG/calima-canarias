# calima-api

FastAPI backend for [Alisios Canarios](../README.md): stations, measurements, episodes
and CAMS forecast data, served over PostgreSQL + PostGIS. The root README has the full
local setup, from an empty database to a working site.

## Run it

From the repository root, with Docker Compose (this starts both `db` and `api`):

```bash
docker compose up -d
```

The API is then at http://localhost:8000, with a health check at `/health`.

## Local development without Docker

Needs a Postgres + PostGIS instance reachable (see `docker-compose.yml` for the expected
user/password/database, in `.env`).

```bash
uv sync
uv run uvicorn calima_api.main:app --reload
```

## Layout

```
src/calima_api/
  main.py            FastAPI app
  routers/           API endpoints: stations, episodes, episode measurements, verification
  models.py          SQLAlchemy models, one class per table
  database.py        DATABASE_URL, shared by the app and Alembic
  monitoring.py      Sentry setup, shared by the API and the ingestion CLI
  ingestion/         CLI commands (Typer) that download data and load it into the database
  episodes/          episode detection
  verification/      forecast verification metrics, and where they are stored
```

Dependencies are managed with `uv` (`pyproject.toml` / `uv.lock`). Database schema
changes go through Alembic migrations (`alembic/`):

```bash
uv run alembic revision --autogenerate -m "describe the change"
uv run alembic upgrade head
```

## Ingestion commands

Every command is idempotent (safe to re-run) and lives under `src/calima_api/ingestion/`.
In production, `ops/run-ingestion.sh` runs them on a schedule (`ops/crontab`).

```bash
# Stations and measurements (EEA)
uv run calima-ingest stations                          # upsert every station that has measurement data
uv run calima-ingest backfill-altitude                 # fill altitude_m from Open-Elevation where missing
uv run calima-ingest measurements                      # upsert hourly PM10 from the verified archive (data/raw/eea_pm10/)
uv run calima-ingest download-measurements-up-to-date  # refresh the EEA up-to-date files (data/raw/eea_pm10_utd/)
uv run calima-ingest measurements-up-to-date           # upsert the recent, not yet verified PM10 from those files

# Episodes
uv run calima-ingest detect-episodes                   # detect episodes from the loaded measurements and save them

# CAMS forecasts and verification
uv run calima-ingest download-cams-latest              # download the 00 UTC runs of the last 7 days not on disk yet
uv run calima-ingest cams-forecasts                    # upsert every downloaded run at each station's nearest grid cell
uv run calima-ingest compute-verification              # compute the verification metrics and store them for the API
```
