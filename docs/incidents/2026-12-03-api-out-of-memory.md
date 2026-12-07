# 2026-12-03 — The API was killed for running out of memory, and stayed down for 23 hours

**Status:** resolved · **Duration:** 23 h 08 min (2026-12-03 11:45 → 2026-12-04 10:53
UTC) · **Data lost:** none

## Summary

On a 1 GB droplet with no swap, the hourly EEA ingestion job ran beside the API and
Postgres, and the machine ran out of memory. Linux's out-of-memory (OOM) killer then
killed the biggest process it was allowed to: the API. Nothing restarted it and nothing
alerted anyone, so the live site's map, episode history and forecast-accuracy pages
failed until the outage was noticed by chance the next morning.

## Impact

- `https://api.estudiombg.es` answered every request with `502 Bad Gateway`. The
  frontend showed "No se pudo cargar el mapa", and the browser console reported a CORS
  error (see "How it was investigated" for why).
- Ingestion kept running the whole time: the cron jobs start their own containers,
  independent of the API's. When the API came back, the newest readings were already
  current. No data was lost, and the database was never affected.

## Timeline (UTC)

| Time | Event |
|---|---|
| 2026-12-02 ~14:00 | API container started by the last `docker compose up`. |
| 2026-12-03, shortly before the kill | A visitor opens the Now, Historial and Forecast accuracy pages. Every request succeeds, and the API caches the verification metrics in its own memory. (The log has no timestamps for these.) |
| 11:15 | The hourly EEA ingestion cron starts: a new `docker compose run` container with its own Python process. |
| 11:30–11:45 | The API writes no log lines at all, although its health check normally logs one every 30 seconds. That is consistent with the machine crawling under memory pressure. |
| 11:45:13 | The kernel's OOM killer kills `uvicorn`, the API. The container exits with code 137, `OOMKilled=true`. |
| 11:45 → next day | Caddy answers every request with 502. No alert fires: none existed. |
| 2026-12-04 ~10:50 | Noticed by chance, while opening the live site to review the mobile layout. |
| 10:53 | API restarted with `docker compose up -d api`. |
| Later that morning | 1 GB swap file added, and a DigitalOcean memory alert set up. |

## How it was investigated

Each step read the system's own record, before restarting anything, since a restart
replaces part of the evidence:

1. **Browser:** a CORS error on `/api/v1/stations/current`. `curl` showed `502` from
   Caddy on `/health` too: the proxy was up, the API behind it was not. The CORS error
   was a symptom. An error page from the proxy carries no CORS headers, so the browser
   reports a 502 as a CORS failure.
2. **`docker compose ps -a`:** `api` had `Exited (137) 23 hours ago`, while `db` and
   `caddy` had been up for 2 days, so the droplet had not rebooted. Exit code 137 is
   128 + 9: the process was killed with `SIGKILL`.
3. **`docker inspect`:** `OOMKilled=true`, finished at `2026-12-03T11:45:14Z`.
4. **`dmesg`, the kernel's OOM report:**
   - Who asked for memory: `systemd`, reading one page of a program file. It was not
     the cause, just the process that happened to ask when nothing was left.
   - The file cache had been squeezed to about 1 MB, so the machine was thrashing:
     programs kept re-reading their own code from disk.
   - Every process's memory at that moment (below).
5. **`crontab -l`:** the hourly EEA job starts at minute 15. Its `calima-ingest`
   process is in the kernel's report, still running 30 minutes after it started.

## Root cause

Memory at 11:45:13, from the kernel's report, out of 961 MiB usable:

| What | Memory |
|---|---|
| Postgres (shared buffers + all its processes) | ~245 MiB |
| The API (`uvicorn`) | ~190 MiB |
| The EEA ingestion job (`calima-ingest` + its `docker compose run`) | ~180 MiB |
| Linux kernel | ~90 MiB |
| Docker engine (`dockerd`, `containerd`, shims) | ~80 MiB |
| Other system services + Caddy | ~60 MiB |
| Health-check processes | ~25 MiB |
| **Total** | **~870 MiB** |

On top of that, the kernel keeps about 44 MiB free as a reserve. With no swap there was
nowhere to move idle memory, so the kernel evicted the file cache until the machine
slowed to a crawl. Then the OOM killer removed the largest process: the API.

**The API was the victim, not the cause.** No single process misbehaved. Together they
did not fit.

## Why it lasted 23 hours

- **No restart policy.** No service in `docker-compose.prod.yml` had a `restart:` policy,
  so a dead container stayed dead.
- **No alerting.** Nothing outside the droplet checked the site.

## What went well

- **Evidence before action.** The cause was established from the exit code, Docker's
  OOM flag and the kernel's report before anything was restarted.
- **No gap in the data.** Ingestion stayed current throughout, because the cron jobs run
  in their own containers.

## What went wrong

- **No headroom.** A 1 GB droplet with no swap was running Postgres, the API and hourly
  Python jobs.
- **A misleading first error.** The first visible error (CORS) pointed away from the
  real problem.
- **A wrong first suspect.** The first suspect, found by reading code (the verification
  endpoints), was wrong: the API's logs showed those requests had finished well before
  the kill. Reading code gives suspects, not causes; the system's own record (exit code,
  Docker's OOM flag, the kernel's report) comes first.

## Actions

| Action | Where | Status |
|---|---|---|
| `restart: unless-stopped` on every production service | `docker-compose.prod.yml` | Done |
| Memory-heavy ingestion steps never overlap (one shared `flock` lock) | `ops/run-ingestion.sh`, `ops/crontab` | Done |
| External check every 15 minutes: API up and data under 6 hours old, email on failure | `.github/workflows/uptime.yml` | Done |
| Memory and swap logged every 10 minutes | `ops/log-memory.sh` | Done |
| 1 GB swap file | droplet | Done |
| Memory alert | DigitalOcean dashboard | Done |
| Read `memory.log` after 1–2 weeks: keep the 1 GB droplet, or resize | droplet | Open |
| The EEA job re-upserts the whole year (~371,000 rows, ~2 minutes) every hour: write only new rows | `ingestion/` | Done: only the last 48 hours per station |
| `cams-forecasts` re-processes every downloaded file daily, a list that only grows: process only new files | `ingestion/` | Open |
| Confirm SSH accepts keys only, no passwords | droplet | Open |
| Restart the API when it hangs (alive, but failing its health check) | `ops/restart-unhealthy.sh` | Done |
| Nightly database backup, copied off the droplet daily | `ops/backup-database.sh`, `ops/mac/` | Done |
| The droplet runs a pinned image (a commit SHA), deployed and rolled back with one script | `ops/deploy.sh` | Done |

The decisions behind these rows, with the alternatives considered, are in
[`docs/decisions.md`](../decisions.md) (2026-12-04).

## Lessons

- **A browser CORS error can be a 502 in disguise.** Call the API directly with `curl`
  before debugging CORS.
- **Exit code 137 means the process was killed** (`SIGKILL`). Together with
  `OOMKilled=true`, that means out of memory. The kernel's own report (`dmesg`) says who
  held what.
- **The killed process is not necessarily the culprit.** The OOM killer picks the
  largest process, not the one that asked for memory last.
- **Read the evidence before restarting.** A restart replaces part of it.
