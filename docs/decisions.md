# Decisions

Architecture decision records (ADRs) for `calima-canarias`: one entry per
non-trivial decision, with the date, why we chose it, and the alternative we did not
pick. Decisions made during the data spike itself are already recorded in
`docs/data-sources.md` (section 5) and are not repeated here; this file covers
decisions from the MVP build onward.

## Index

By topic; the entries themselves are in date order.

**Data and database**

- [Core tables: `stations`, `measurements`, `episodes`](#2026-11-26--core-tables-stations-measurements-episodes) (2026-11-26)
- [`official_episodes`: schema, and why it is scoped down for the MVP](#2026-11-26--official_episodes-schema-and-why-it-is-scoped-down-for-the-mvp) (2026-11-26)
- [Enums for closed-set columns, and a new `stations.station_area`](#2026-11-26--enums-for-closed-set-columns-and-a-new-stationsstation_area) (2026-11-26)
- [`measurements.validity`, and why `value` is nullable](#2026-11-26--measurementsvalidity-and-why-value-is-nullable) (2026-11-26)
- [Stations ingestion: source of truth, and 3 more nullable columns](#2026-11-26--stations-ingestion-source-of-truth-and-3-more-nullable-columns) (2026-11-26)
- [Backfilling `altitude_m` from Open-Elevation](#2026-11-26--backfilling-altitude_m-from-open-elevation) (2026-11-26)
- [Measurements ingestion: dataset tag, batching, and the file-overlap finding](#2026-11-27--measurements-ingestion-dataset-tag-batching-and-the-file-overlap-finding) (2026-11-27)
- [`episode_islands`: one episode can span several islands](#2026-11-27--episode_islands-one-episode-can-span-several-islands) (2026-11-27)
- [`official_episodes` dropped: no code used it](#2026-12-09--official_episodes-dropped-no-code-used-it) (2026-12-09)
- [Ingesting EEA's up-to-date feed for the Now page](#2026-11-29--ingesting-eeas-up-to-date-feed-for-the-now-page) (2026-11-29)
- [The hourly EEA job upserts only recent rows, not the whole year](#2026-12-04--the-hourly-eea-job-upserts-only-recent-rows-not-the-whole-year) (2026-12-04)

**Episodes**

- [Episode definition v1](#episode-definition-v1)
- [Episodes built on unverified EEA data are saved as provisional](#2026-12-07--episodes-built-on-unverified-eea-data-are-saved-as-provisional) (2026-12-07)
- [Detection runs daily and keeps each episode's id](#2026-12-07--detection-runs-daily-and-keeps-each-episodes-id) (2026-12-07)
- [One daily-mean rule for detection, verification and the episode map](#2026-12-09--one-daily-mean-rule-for-detection-verification-and-the-episode-map) (2026-12-09)

**CAMS and forecast verification**

- [CAMS forecasts: nearest grid cell, not bilinear](#2026-11-27--cams-forecasts-nearest-grid-cell-not-bilinear) (2026-11-27)
- [Forecast verification: daily means, and how a "lead time" maps to a day](#2026-11-27--forecast-verification-daily-means-and-how-a-lead-time-maps-to-a-day) (2026-11-27)
- [Verification metrics are stored once a day, not computed by the API](#2026-12-07--verification-metrics-are-stored-once-a-day-not-computed-by-the-api) (2026-12-07)
- [The daily CAMS download runs at 11:00 UTC and catches up on missed days](#2026-12-07--the-daily-cams-download-runs-at-1100-utc-and-catches-up-on-missed-days) (2026-12-07)

**API**

- [`GET /stations/current` was taking 5-6 seconds on every call](#2026-12-02--get-stationscurrent-was-taking-5-6-seconds-on-every-call) (2026-12-02)

**Frontend**

- [Episode detail: Time Bar component, not the classic TimeSlider widget](#2026-11-28--episode-detail-time-bar-component-not-the-classic-timeslider-widget) (2026-11-28)
- [Bundle budget raised again, for real this time: route lazy-loading is overdue](#2026-11-29--bundle-budget-raised-again-for-real-this-time-route-lazy-loading-is-overdue) (2026-11-29)
- [The Now page needs its own color scale, not episode detail's](#2026-11-29--the-now-page-needs-its-own-color-scale-not-episode-details) (2026-11-29)
- [Missing `@arcgis/core` theme CSS, found while moving the legend into the map](#2026-11-30--missing-arcgiscore-theme-css-found-while-moving-the-legend-into-the-map) (2026-11-30)
- [Now page: a visible loading state, one fetch instead of two, a readable popup](#2026-12-01--now-page-a-visible-loading-state-one-fetch-instead-of-two-a-readable-popup) (2026-12-01)
- [The basemap only broke in the real production build: raster tiles instead of a named vector basemap](#2026-12-01--the-basemap-only-broke-in-the-real-production-build-raster-tiles-instead-of-a-named-vector-basemap) (2026-12-01)
- [Mobile layout: legends move below the map, placed by CSS](#2026-12-04--mobile-layout-legends-move-below-the-map-placed-by-css) (2026-12-04)
- [Phones navigate with a bottom tab bar; Historial shows cards](#2026-12-07--phones-navigate-with-a-bottom-tab-bar-historial-shows-cards) (2026-12-07)
- [Pages that load data show an error and a retry, and give up after 20 s](#2026-12-07--pages-that-load-data-show-an-error-and-a-retry-and-give-up-after-20-s) (2026-12-07)
- [Historial cards draw the islands, coloured by each island's own peak](#2026-12-07--historial-cards-draw-the-islands-coloured-by-each-islands-own-peak) (2026-12-07)
- [Site icon, tab titles and share preview](#2026-12-07--site-icon-tab-titles-and-share-preview) (2026-12-07)
- [The Historial chart is hand-drawn SVG, not Vega-Lite](#2026-12-07--the-historial-chart-is-hand-drawn-svg-not-vega-lite) (2026-12-07)
- [Pages are lazy-loaded, and the rest preloaded after the first](#2026-12-08--pages-are-lazy-loaded-and-the-rest-preloaded-after-the-first) (2026-12-08)
- [Loading skeletons, and the footer held at the bottom](#2026-12-13--loading-skeletons-and-the-footer-held-at-the-bottom) (2026-12-13)
- [The Now page says when the whole network's data is old](#2026-12-27--the-now-page-says-when-the-whole-networks-data-is-old) (2026-12-27)
- [Translations use Angular's own i18n (`@angular/localize`)](#2026-12-29--translations-use-angulars-own-i18n-angularlocalize) (2026-12-29)
- [One copy of the site per language, and a selector that remembers](#2026-12-29--one-copy-of-the-site-per-language-and-a-selector-that-remembers) (2026-12-29)

**Operations**

- [CI, and building the backend image once in CI instead of on the deploy host](#2026-12-01--ci-and-building-the-backend-image-once-in-ci-instead-of-on-the-deploy-host) (2026-12-01)
- [Daily CAMS cron: the ingestion paths only worked inside a full git checkout](#2026-12-02--daily-cams-cron-the-ingestion-paths-only-worked-inside-a-full-git-checkout) (2026-12-02)
- [Production resilience, after the API was killed for running out of memory](#2026-12-04--production-resilience-after-the-api-was-killed-for-running-out-of-memory) (2026-12-04)
- [Restart the API when it hangs, not only when it exits](#2026-12-04--restart-the-api-when-it-hangs-not-only-when-it-exits) (2026-12-04)
- [Nightly database backup, with a copy off the droplet](#2026-12-04--nightly-database-backup-with-a-copy-off-the-droplet) (2026-12-04)
- [The droplet runs a pinned backend image, not `latest`](#2026-12-04--the-droplet-runs-a-pinned-backend-image-not-latest) (2026-12-04)
- [Error reporting with Sentry: errors only, without visitor IPs](#2026-12-04--error-reporting-with-sentry-errors-only-without-visitor-ips) (2026-12-04)

## 2026-11-26 — Core tables: `stations`, `measurements`, `episodes`

**Decision:** three base tables, plus a materialized view for daily means (not a base
table — it is recalculated after every load, never written to directly).

- **`stations`** — one row per monitoring station. Primary key `station_code` (the
  8-digit national code). Columns: `eea_code`, `name`, `island`, `altitude_m`,
  `station_type`, `location` (PostGIS point).
- **`measurements`** — one row per station per hour. Composite primary key
  `(station_code, start_utc)`. Columns: `value` (µg/m³), `dataset` (`verified` /
  `up_to_date`), so a row's provenance is never lost once the EEA publishes the
  verified replacement for a period.
- **`episodes`** — one row per calima episode *we* detect. Columns: `id`
  (autoincrement), `start_date`, `end_date`, `peak_value`, `peak_station_code`
  (FK → `stations`), `definition_version` (which version of the detection rule produced
  this row), `data_status` (`provisional` / `confirmed`).

**Why `data_status` on `episodes`:** episodes detected from the current year's data run
on the `up_to_date` (unverified) dataset. Once the EEA publishes the verified
replacement — usually the following year — the same days must be re-detected on
`verified` data, and the result can change near the threshold. `data_status` tracks
which pass produced the row instead of silently overwriting it.

**Alternative considered for `episodes`' key:** a natural key `(island, start_date)`,
assuming only one open episode per island at a time. Rejected — not safe to assume as a
rule, and an autoincrement `id` costs nothing.

## 2026-11-26 — `official_episodes`: schema, and why it is scoped down for the MVP

**Decision:** `official_episodes` stores entries from the MITECO/CSIC "Episodios
naturales de partículas" annual reports, to validate our own detection — not a full
automated import of every available year for the MVP.

Columns: `id`, `region` (one of the report's nine zones — we only load `CANARIAS`),
`dust_type` (`african` / `biomass_burning` / `european_sulfate`), `start_date`,
`end_date`, `source_report` (e.g. `episodiosnaturales2020`).

**What we found opening the 2020 report** (`episodiosnaturales2020_tcm30-529865.pdf`,
306 pages): every monthly chapter opens with a table with one column per region and one
row per dust type; each cell holds one or more day ranges for that month. For February,
`AFRICANOS` × `CANARIAS` lists two ranges: `1-20` and `22-29`. The report's own text
singles out the 22-24 sub-period as the most intense:

> "En febrero el episodio más destacado fue el de los días 22-24, que afectó a
> Canarias, con fuertes vientos de componente este que dieron lugar a una intensa
> irrupción de polvo sahariano."

So the February 2020 episode is confirmed in the official record.

**Important caveat:** the report's `CANARIAS` column covers the whole archipelago from
a handful of regional background stations — it is not broken down per island. Our own
detection (see the episode definition below) is per island. A match against
`official_episodes` can only ever confirm "some island in Canarias had an episode that
month," not which one.

**Why scoped down:** the table layout is not consistent enough across report years to
parse reliably with a generic script — columns do not align at fixed character
positions, and a cell can hold one to three day ranges. For the MVP we hand-enter the
relevant Canarias ranges (starting with February 2020). A general PDF-table parser for
all available years (2013–2025) is a phase-2 task if we end up needing full automated
validation. *(The table was never filled and was dropped: see "`official_episodes`
dropped", 2026-12-09.)*

## 2026-11-26 — Enums for closed-set columns, and a new `stations.station_area`

**Decision:** map `island`, `station_type`, `dataset`, `data_status` and `dust_type` to
Python `Enum` classes (SQLAlchemy creates a native Postgres `ENUM` type for each), instead
of plain strings. The database itself then rejects any value outside the closed set,
instead of relying on application code to behave.

Checked the real values first, in `data/raw/canarias_pm10_samplingpoints.csv` (the EEA
sampling-point metadata for Canarias, 60 rows): `AirQualityStationType` is one of
`industrial` / `traffic` / `background`, but 4 of the 60 rows have none recorded — so
`stations.station_type` stays **nullable**.

**Added `stations.station_area`** (EEA's `AirQualityStationArea`: `urban` / `suburban` /
`rural-regional` / `rural-nearcity`), not originally planned. Every one of the 60 rows has
it (no nulls), and it matters for the project's own analysis: a `rural-regional` station is
more representative of a large-scale Saharan dust event than an `urban`/`traffic` one,
which picks up more local pollution. `station_type` alone does not capture that.

**Left as plain strings, deliberately:** `region` (always `"CANARIAS"` for the MVP — an
Enum for a column we only ever write one value to would be designing for scope we are not
building yet), `definition_version` (meant to grow every time the detection rule changes;
an Enum would force a migration on every change) and `source_report` (a new value every
year, e.g. `episodiosnaturales2021`).

## 2026-11-26 — `measurements.validity`, and why `value` is nullable

**Found while checking real data before running Alembic:** the EEA parquet files carry
their own `Validity` code per row (1 = valid, -1 seen so far = not valid). When
`Validity = -1`, `Value` is not a real reading — it is the sentinel `-999`. Checked 15
files (853k rows): ~5.3% of rows are this sentinel. Loading `-999` as a real µg/m³ value
would silently poison any mean or episode threshold.

**Decision:** add `measurements.validity` (the raw EEA code, kept as-is — same reasoning
as `dataset`: never lose the source's own provenance), and make `value` nullable. The
ingestion code converts the `-999` sentinel to `NULL` before inserting, instead of storing
it as a number. `validity` is NOT an Enum: the EEA's documented code list has more values
than we have evidence for in our own data so far (we have only seen `1` and `-1`); storing
the raw int keeps us from blocking ingestion on a code we have not catalogued yet.

**Out of scope for the schema:** detecting a *saturated* sensor (a valid-but-implausible
reading, e.g. pegged at the sensor's ceiling for hours) is not something the `Validity`
code captures — EEA considers it a valid reading. That is application logic (part of
episode detection), not a column we can add here.

**Also checked, no change:** CAMS's own GRIB missing-value sentinel
(`3.4028234663852886e+38`, the float32 max) is an ingestion-time check, not a schema
concern — `cams_forecasts` has no per-row validity code to preserve, there is nothing to
store besides the already-clean value.

## 2026-11-26 — Stations ingestion: source of truth, and 3 more nullable columns

**Found while building `calima-ingest stations`:** the 3 local files with station
data disagree on which stations exist, because each is a snapshot taken at a
different time and the network itself changes (stations open, close, get replaced):

| Source | Stations | Has |
|---|---|---|
| `data/raw/eea_pm10/*.parquet` (the hourly measurements, 2013-now) | **56** | nothing but the code |
| `canarias_pm10_samplingpoints.csv` (EEA station registry) | 52 | `eea_code`, `altitude_m`, `station_type`, `station_area` |
| `canarias_station_coordinates.csv` (from the MITECO 2024 shapefile) | 51 | `name`, coordinates, its own `eea_code` |

**Decision:** the measurement archive drives the table - every station code with
measurement data gets a row, because `measurements` will have a foreign key to
`stations`. The two metadata files only fill in attributes where they can. This
means some rows are missing data no local file has:

- **2 stations** (`35002003`, a new station reporting since 2025; `38024001`,
  2021-2022 only) have no `eea_code`/`station_type`/`station_area`/`altitude_m` at
  all. **9 stations** are missing just `station_area`/`station_type`/`altitude_m`.
  Made `eea_code`, `altitude_m` and `station_area` nullable (`station_type` already
  was) rather than invent a value - same reasoning as `measurements.validity`.
- **`canarias_pm10_samplingpoints.csv` has a `Longitude`/`Latitude` column that is
  empty for all 60 of its rows** - this EEA vocabulary export does not actually carry
  coordinates, despite the column being there. `canarias_station_coordinates.csv` is
  the only local source that does, and it is missing for 7 of our 56 stations.
- For those 7, fall back to another station's coordinates in the same municipality
  (first 5 digits of `station_code`) when one exists in
  `canarias_station_coordinates.csv` - closer to the truth than a town-centre lookup,
  and needs no external source. Only `38024` (Los Llanos de Aridane, La Palma) has no
  station there at all; for that one municipality, used the town's own coordinates
  (checked the EEA's live `metadata.csv` extract and its ArcGIS station service
  first - neither has this station either; the service returned a 502 at the time of
  checking).
- **`name`** stays non-nullable: falls back to `eea_code`, then to `station_code`,
  so every row has *something* displayable, clearly a placeholder rather than a
  fabricated real name.

**`island`:** assigned by nearest-centroid (7 hardcoded island centroids) instead of
mapping INE municipality codes by hand, to avoid misremembering a code. Verified
against every station name in `canarias_station_coordinates.csv` (e.g. "ARRECIFE" ->
lanzarote, "SS GOMERA" -> la_gomera) - all 51 matched.

**Idempotency:** `calima-ingest stations` upserts by `station_code`
(`INSERT ... ON CONFLICT DO UPDATE`), so re-running it after a new EEA download just
refreshes existing rows and adds any newly-measured station.

## 2026-11-26 — Backfilling `altitude_m` from Open-Elevation

**Decision:** added `calima-ingest backfill-altitude`, which fills `altitude_m` for
any station that has none, by looking up the terrain elevation at that station's own
stored coordinates via [Open-Elevation](https://www.open-elevation.com/) - a free,
no-API-key elevation service. It sends every station missing an altitude in a single
batched request, and retries on network errors (`urllib`, no new dependency).

**Why not just leave it NULL:** `canarias_pm10_samplingpoints.csv` is the only local
source with altitude, and 9 of our 56 stations aren't in it (see the stations
ingestion decision above). For 7 of those 9 we do have real coordinates (from
`canarias_station_coordinates.csv`), so the terrain elevation there is a genuine,
checkable value, not a guess - same precision level as the location point itself.
For the 2 stations whose coordinates are already an approximation (a municipality
sibling or the town centre - see above), the backfilled altitude inherits that same
approximation; it is not claimed to be the real sensor height.

**Idempotency:** the command only looks up stations where `altitude_m IS NULL`, so a
station already filled in - by this command or by a future, more precise source - is
never overwritten, and re-running after no changes makes no network call at all.

## 2026-11-27 — Measurements ingestion: dataset tag, batching, and the file-overlap finding

**Decision:** added `calima-ingest measurements`, which loads every row from
`data/raw/eea_pm10/*.parquet` (121 files, one per station, 5,468,972 rows read) into
`measurements`, upserting by `(station_code, start_utc)`.

**`dataset` is hardcoded to `Dataset.VERIFIED`:** checked the EEA's own `Verification`
column across all 121 local files - it is `1` (verified) for every single row. This
confirms all we have downloaded so far is the verified dataset (matches `CLAUDE.md`'s
own description). `Dataset.UP_TO_DATE` (the current year's preliminary, unverified data)
is a separate EEA download not fetched yet; ingesting it is a later task, not part of
this command.

**Batching, not row-by-row:** at this volume (5.47M rows), inserting one row at a time
(the pattern used for the 56 `stations` rows) would take far too long. Rows are grouped
into one multi-row `INSERT ... ON CONFLICT DO UPDATE` per 5,000 rows (`itertools.batched`,
Python 3.12), committed once per source file - still the same safe upsert, just sent in
bulk. 5,000 rows x 5 columns stays well under Postgres's bind-parameter limit.

**Found while verifying the real count:** the final row count (5,453,807) is 15,165 rows
*lower* than the rows actually read (5,468,972). Traced it to station codes that have
more than one source file - e.g. `SP_38038025_10_46.parquet` and `SP_38038025_10_A.parquet`
are both station `38038025`, just different EEA "process" codes (the last segment of
`Samplingpoint`, which we deliberately ignore - see `ingestion/stations.py`). Where two
files cover the same hour for the same station, the second file's upsert simply
overwrites the first's - expected, not a bug, and the final per-station count (56,
matching every known station) confirms no station was lost in the process.

**Idempotency:** ran the command twice against the real database; the row count was
identical both times (5,453,807).

## 2026-11-27 — `episode_islands`: one episode can span several islands

**Found while designing the episode-detection logic:** the original plan (see "Episode
definition v1" below) detects island-by-island - a day qualifies when N+ stations on the
*same* island are above the threshold. The question that came up: if the same real dust
mass crosses from one island to another over several days (e.g. Lanzarote on days 1-3,
then El Hierro on days 3-5, with Lanzarote already clear by day 5), is that one episode or
two?

**Decision:** one episode can affect several islands, and each island's own active date
range within that episode can differ from the episode's overall range. Modelled as a
separate many-to-many table, `episode_islands` (`episode_id` FK, `island`, `start_date`,
`end_date` - natural key `(episode_id, island)`), rather than a single `island` column on
`episodes`. A single column cannot represent "this episode touched 2 islands with
different sub-ranges each" - a join table can, with one row per island actually affected.

**What this means for the detection algorithm:** merging qualifying (island, day) cells
into one episode is no longer "group consecutive days within one island" alone - it also
needs to merge across islands that are geographically close enough that the same dust mass
plausibly reached both (a connected-components problem: two qualifying island-day cells
belong to the same episode if they are linked by same-island-consecutive-day steps or
neighbouring-island-overlapping-day steps). "Neighbouring" is derived from the island
centroid distances already in `ingestion/stations.py` (`ISLAND_CENTROIDS`), with a
distance threshold, rather than a hand-written list of island pairs - this is a modelling
simplification (we cannot track the real physical air mass), not a guarantee that two
geographically close qualifying periods are actually the same event; documented here as a
known limitation, not hidden in the code.

**`episodes` itself is unchanged:** `peak_value`/`peak_station_code` still describe the
single highest reading across the whole episode, regardless of how many islands it
touched - that summary does not need to be per-island.

## 2026-11-27 — CAMS forecasts: nearest grid cell, not bilinear

**Decision:** `calima-ingest cams-forecasts` extracts each station's forecast from the
**nearest** CAMS grid cell (0.4 degrees, ~44 km), not bilinear interpolation, confirmed
with a real comparison rather than picked from theory alone.

**The test:** compared both methods for El Hierro's station (the smallest island, closest
to its grid cell's edge - see the diagram in the chat log) during the February 2020
episode. On calm days the two methods were within ~1 ug/m3 of each other. On the episode's
peak days, bilinear read **12-16% lower** than nearest every time (e.g. 25 Feb: nearest
182.2 ug/m3, bilinear 152.3 ug/m3).

**Why nearest wins for this project:** bilinear blends in the station's grid cell plus up
to 3 neighbouring cells, weighted by distance. For a small island near a cell edge, at
least one of those neighbours is open ocean with less dust - so bilinear systematically
dilutes the real peak with a cell that has nothing to do with what is happening over the
island. Nearest avoids mixing in an unrelated neighbour, at the cost of being "blocky"
(a sharp jump at cell boundaries instead of a smooth gradient).

**Known limitation, not hidden:** this is a real tradeoff, not a free win - nearest can
also be wrong when a station sits near an edge and its nearest cell happens to undershoot.
We are not storing bilinear in the database for now (it would double `cams_forecasts`
and need a schema change, `(station_code, run_time, lead_time_hours, method)` as the key),
but the comparison script is proven. Open question, to revisit when the "Precisión del
pronóstico" page is built: compute bilinear on demand there, or commit to storing both
methods so the choice is transparent to whoever reads the result.

**Units:** confirmed the real NetCDF file carries `pm10` in kg/m3 (not ug/m3) - converted
with `* 1_000_000_000` at ingestion time, matching what `docs/data-sources.md` already
flagged as needing confirmation.

## Episode definition v1

A day where the daily mean PM10 is above the threshold at N or more stations on the
same island (see `CLAUDE.md`, Domain notes). The exact threshold and N are set when the
detection logic is written, not fixed here. Versioned via `episodes.definition_version`
so a later change to the rule does not silently rewrite history.

**Threshold 50 ug/m3 (EU daily limit), N = ceil(50% of that island's stations), never
below 1.** Checked against real station counts per island (1 to 22) - this keeps El
Hierro (1 station) from being structurally unable to ever qualify.

**Known limitation, found while reviewing the results:** 34 of 239 detected episodes
touch only La Gomera, and all of them are marginal (peak 50-103 ug/m3, vs. 50-1795 ug/m3
across every episode - the big, genuinely severe, archipelago-wide events always include
the eastern islands too). This is not dust skipping the east - it is that La Gomera's N
is 1 (it only has 2 stations), so a single station's local spike is enough to count,
while Lanzarote needs 2 of 4 and Fuerteventura 3 of 5. v1 cannot tell real Saharan dust
apart from local pollution (see the "Domain notes" refinement already planned: using
CAMS's dust fraction). Not fixed now - documented so the Historial page's low-peak,
single-island rows are not mistaken for a real archipelago-wide calima day.

**Known limitation, found 2026-12-09: N counts every station the island has ever had,
not the ones that reported that day.** The network changes over the years, and on any
day some stations are down. Gran Canaria has had 17 stations (N = 9), but on average
11.7 of them have a valid daily mean on a given day, so in practice a day needs 70% to
86% of the reporting stations above 50, depending on the year (86% in 2022). Tenerife
(22 stations, N = 11, about 19 reporting) is less affected. The calima days per year in
Historial therefore depend partly on how many stations worked each year. Planned as v2
of the definition: N as half the stations with a valid daily mean that day, with a
minimum number of reporting stations.

## 2026-11-27 — Forecast verification: daily means, and how a "lead time" maps to a day

**Decision:** bias, MAE, POD and FAR compare CAMS against stations at **daily-mean**
granularity, not hourly - same reasoning as nearest-vs-bilinear: a 44 km grid cell was
never trying to predict one exact hour at one exact point, so hourly comparison would
judge CAMS on something it never claimed to resolve. POD/FAR reuse the episode
definition's own 50 ug/m3 threshold - one definition of "dust day" everywhere, not two.

**A "24h/48h/72h lead time" is 8 forecast points, not 1:** CAMS runs once a day (00 UTC)
with lead times every 3 hours. "The forecast for tomorrow, made today" is the 8 points
at lead 24,27,...,45h (all the ones whose valid_time falls on that day) - averaged into
one daily value, the same way the station side is averaged from 24 hourly readings.
48h/72h buckets shift by one/two more days (48-69h, 72-93h).

**Known limitation:** the 72h bucket only has 1 of those 8 points (lead=72 itself) in
our data, because CAMS is only downloaded out to a 72h lead (see the CAMS gotchas
table) - never requested 75-93h. Its daily average is a single 3-hourly reading, not an
8-point mean like the other two buckets - noisier by construction, not a bug.

**Verified against the real database, 2018-2025:** bias ranges roughly -16 to +7 ug/m3
depending on year and lead time (CAMS mostly underpredicts, except 2024), MAE 10-20
ug/m3, POD 0.2-0.8, FAR 0.1-0.6 - plausible numbers, no crashes or NaNs outside the
documented all-calm edge case.

## 2026-11-28 — Episode detail: Time Bar component, not the classic TimeSlider widget

**Decision:** the time-lapse on the episode detail page (`/episodio/:id`) uses the
**Time Bar** web component (`<arcgis-time-bar>`, package `@arcgis/map-components`),
attached to our existing classic `MapView` via its `view` property - not the classic
`TimeSlider` widget originally planned.

**Why:** `TimeSlider` (`@arcgis/core/widgets/TimeSlider.js`) has been deprecated since
SDK version 5.0, which is exactly the version already installed (`@arcgis/core@^5.2.9`).
Esri's own docs point to the Time Bar as its replacement. The Time Bar is normally shown
nested inside the newer `<arcgis-map>` web component, but it also exposes a standalone
`view` property, which lets it attach to a classic, manually-created `MapView` instead -
so this did not require rewriting `map.ts`/`episode-detail.ts` to the declarative
`<arcgis-map>` component ecosystem.

**Neither widget filters the map by itself.** `GeoJSONLayer.timeInfo` (`startField:
"day"`) only tells ArcGIS the layer *has* a time dimension. Filtering what is actually
drawn is manual in both the old and new approach: on every `arcgisPropertyChange` event
where `timeExtent` changed, we set `layerView.featureEffect = { filter: { timeExtent },
excludedEffect: "grayscale(100%) opacity(10%)" }` ourselves. Dimming (not hiding) the
other days was a deliberate choice so the episode's full path across islands stays
visible while the current day is highlighted.

**New dependencies:** `@arcgis/map-components` and `@esri/calcite-components` (the Time
Bar's buttons/popovers are built with Calcite). Both pinned to versions matching the
already-installed `@arcgis/core@5.2.9` (Calcite per its declared peer dependency,
`^5.2.1`).

**Production build gotcha:** `ng build` fails with `No loader is configured for ".woff2"
files` unless Angular is told how to bundle the Time Bar's font files - added `"loader":
{ ".woff2": "file" }` to `angular.json`'s build options and the two packages' CSS
(`@esri/calcite-components/main.css`, `@arcgis/map-components/main.css`) to
`styles.scss`, exactly as Esri's own Angular setup guide describes. This is an
Esri-documented, not improvised, fix.

**Bundle size grew past the existing budget** (2.76 MB raw / ~585 kB gzipped total,
versus the old 1 MB error budget) - raised `angular.json`'s initial bundle budget to
2 MB warning / 3 MB error to match. `@arcgis/core` was already the dominant cost before
this change (every route is eagerly bundled, nothing is lazy-loaded yet); Time Bar +
Calcite made an existing problem more visible rather than creating a new one.
**Deferred, not fixed:** lazy-loading the `map` and `episodio/:id` routes (via Angular's
`loadComponent`) so this weight is only paid by visitors who actually open a map page -
worth doing as part of a later "polish" pass, not today's scope.

## 2026-11-29 — Ingesting EEA's up-to-date feed for the Now page

**Problem:** the EEA *verified* PM10 archive (`data/raw/eea_pm10/*.parquet`, dataset
`VERIFIED`) is what every page has used so far, but its latest row in our database was
**2026-01-01** - EEA's verification process lags by roughly a year. A "Now" page built
on it would show January data and call it current, which contradicts the project's own
honest-framing principle (see the README).

**Decision:** ingest a second EEA stream, `up_to_date` (EEA's own E2a dataset - near
real-time, not yet verified; `dataset: 1` in the EEA download API's `ParquetFile/urls`
request - confirmed in `spikes/05_eea_up_to_date.ipynb`, every row tagged
`Verification=3`). Downloaded by `spikes/src/spikes/download_eea_utd.py`, one parquet
per Canarias station, into `data/raw/eea_pm10_utd/`. Ingested by the new
`calima-ingest measurements-up-to-date` command, tagged `Dataset.UP_TO_DATE`. In
production this needs to be scheduled to re-run regularly (see CLAUDE.md's "run on a
schedule") - not set up yet, today's run was manual.

**Unlike `download_cams.py`, this script always re-downloads and overwrites every file**
instead of skipping ones that already exist. "Up to date" means the file's own content
changes every time EEA has a new hour of data - a file that "already exists" is exactly
the one that is stale. Idempotent here means "running it twice in a row gives the same
result" (the latest snapshot), not "never touch a file twice."

**Upsert precedence - verified always wins, never the other way round.**
`(station_code, start_utc)` is `measurements`'s primary key, so a verified and an
up-to-date reading for the same hour cannot coexist as two rows; once EEA eventually
verifies a batch of 2026 data, the verified version has to be able to replace the
up-to-date placeholder, but an up-to-date download must never be allowed to downgrade an
already-verified reading. Implemented with a conditional `ON CONFLICT ... DO UPDATE ...
WHERE` clause (not a plain unconditional upsert, which is what `ingest_measurements`
still uses for VERIFIED-after-VERIFIED and would be unsafe to reuse as-is for a second,
less trustworthy source):

```python
where=(Measurement.dataset != Dataset.VERIFIED) | (stmt.excluded.dataset == Dataset.VERIFIED)
```

i.e. "update unless the existing row is verified and the incoming one is not."
Verified-against-the-real-database by hand: forced a fake `UP_TO_DATE` row at a known
`VERIFIED` timestamp (rejected, value unchanged) and a real `VERIFIED` row at a known
`UP_TO_DATE` timestamp (accepted, value and dataset both updated).

**One station code the up-to-date feed returns, `35016015`, is not in our `stations`
table** - and not in either metadata source (`canarias_pm10_samplingpoints.csv`,
`canarias_station_coordinates.csv`) either, so we have no coordinates to place it on a
map. `ingest_measurements-up-to-date` skips rows for any station code not already known,
logging which ones, rather than guessing a location or crashing on the foreign key. Only
1 of the 49 Canarias stations the feed returned was affected. Revisit if/when this
station gets real metadata published.

## 2026-11-29 — Bundle budget raised again, for real this time: route lazy-loading is overdue

**What happened:** the Now page (`/`) reuses the same `@arcgis/core` map stack as
`episode-detail` and `map`, so it shouldn't add much - but it is the first page to use a
`popupTemplate`, which pulls in the Popup widget's own code. The production build grew
from 2.76 MB to **3.30 MB**, past the 3 MB error budget raised just yesterday (see the
2026-11-28 entry).

**Decision:** raised `angular.json`'s initial bundle budget again, to 3 MB warning / 4 MB
error, matching the same reasoning as yesterday - an honest number, not a arbitrarily
large one to stop the warnings.

**Not deferring the deferral this time:** every route (`now`, `stations`, `map`,
`historial`, `episodio/:id`) is still eagerly bundled together, so every visitor
downloads all of them regardless of which page they open - including the ~700 kB
transfer size that `@arcgis/core` and its Popup/Legend/Time Bar widgets add. Raising the
budget twice in two days is a sign this is no longer a "nice to have": lazy-loading each
route (Angular's `loadComponent`) should be the next infra task, before a third page adds
to this same number again. *(Done: see "Pages are lazy-loaded, and the rest preloaded
after the first", 2026-12-08.)*

## 2026-11-29 — The Now page needs its own color scale, not episode detail's

**Problem (flagged by María):** the Now page originally reused episode detail's PM10
color scale (0 / 50 / 150 / 500 µg/m³ - clear air, the EU daily limit, and two levels of
extreme episode). That scale is right for looking at an actual episode, but wrong for
"what does a normal day look like": checked against the real database, only **10 of 239
episodes since 2013** ever reached a peak of 500+ µg/m³, and the median station-day
across the whole dataset is **~19 µg/m³** (mean 26, p90 45, p99 158). On an ordinary day,
nearly every station would render as the scale's first color, with no way to tell a calm
10 µg/m³ day from a 45 µg/m³ day already brushing the WHO guideline.

**Decision:** the Now page gets its own scale, anchored to the WHO/EU reference values
already documented in CLAUDE.md rather than to the episode scale's thresholds:

```
0 µg/m³   → #2E7D32 (green)        "clear"
20 µg/m³  → #9E9D24 (olive)        historical median
45 µg/m³  → #F9A825 (amber)        WHO daily guideline
50+ µg/m³ → #D84315 (red-orange)   EU daily limit
```

A different palette from episode detail's (which stays orange-to-purple) on purpose, so
the two pages' colors are never read as the same scale. Episode detail's scale is
unchanged - it is still the right one for its own purpose.

## 2026-11-30 — Missing `@arcgis/core` theme CSS, found while moving the legend into the map

**What happened:** moving the Now page's legend from beside the map (flex row) into the
map itself (`view.ui.add(legend, 'bottom-right')`) and trying to confirm the Zoom widget
was visible surfaced that we had never imported `@arcgis/core`'s own base CSS
(`@arcgis/core/assets/esri/themes/light/main.css`) - only Calcite's and
`@arcgis/map-components`'s. Without it, `view.ui`'s corner containers have no
positioning CSS, so anything added via `view.ui.add()` (the legend, and apparently
`MapView`'s own default Zoom widget, which has been there the whole time) rendered as
plain unstyled elements stacked below the map in normal document flow instead of
floating over it - easy to miss since nothing looked "broken," just unstyled and
misplaced. Added the missing import to `styles.scss`; `Now`'s own explicit `new
Zoom({view})` was then removed again - it had only seemed necessary because the
already-there default one was invisible for the same CSS reason.

**A second, unrelated bug surfaced at the same time:** with every element in the app
genuinely transparent (checked via computed styles) and the browser pane's OS/browser
preference set to dark, Chrome's default canvas fill painted the whole page black -
nav, hero, everything - once nothing above it happened to set an opaque background.
Fixed by pinning `html, body { background: white; color-scheme: light; }` in
`styles.scss`: the app has no dark theme, so it should never silently follow the OS
preference into an unstyled dark page.

**Bundle grew again** (3.31 MB -> 3.66 MB) from the newly-added theme CSS - still under
the 4 MB error budget, no action taken, but logged per the pattern of the last two
entries: every real UI feature gets bundled into one eager chunk, and lazy-loading
routes is only becoming a bigger gap.

## 2026-12-01 — Now page: a visible loading state, one fetch instead of two, a readable popup

**Problem (reported by María, reproduced live):** the Now map's load sequence - fetch
stations, parse two GeoJSONLayers from them, initialize WebGL, fetch basemap tiles from
Esri - takes a real few seconds, and the `.map` div rendered fully blank with zero
indication anything was happening in the meantime. Caught it directly in a fresh tab:
a plain grey box, no error, nothing - exactly what "broken" looks like from outside.

**Decision:** track a `mapLoading` signal (starts `true`), resolve it once
`view.when()` resolves (the promise that means the view can actually draw, not just that
it exists), and show a "Cargando mapa..." overlay until then. Wrapped the whole
`ngAfterViewInit` body in a `try/catch` too - previously a failed `fetch` threw with no
handler, silently leaving the blank state forever with no feedback at all. A
`mapLoadError` signal now shows an explicit message instead.

**Also fixed: two GeoJSONLayers were independently fetching the exact same
`/stations/current` response.** Each `GeoJSONLayer` does its own network fetch, so
pointing `currentLayer` and `staleLayer` at the same URL downloaded the same ~56 rows
twice per page load. Now fetched once, turned into a `Blob` URL
(`URL.createObjectURL`), and both layers point at that instead - revoked in
`ngOnDestroy`.

**Popup rewritten for readability** (María's spec): "Estación de medición {name}" as the
title, then "Última medición", "Valor PM10" with a plain-language level, and the
dataset tag last, smaller. The level (`bajo`/`moderado`/`elevado`/`alto`) is computed
**server-side** (`pm10_level()` in `routers/stations.py`), using the same 0/20/45/50
boundaries as the Now page's own color scale, so there is exactly one place that defines
what "elevado" means, not a duplicate Arcade expression trying to match it.

**María's idea to also show the CAMS prediction in the same popup is a good one, not
done:** `cams_forecasts` is only ingested through 2025-12-31 (the historical backfill
goes backward to 2015, not forward to today) - showing it now would read "sin dato" for
nearly every station. Needs its own, separate ingestion of CAMS's current/latest run,
which does not exist yet.

**Her custom font wasn't rendering either:** `font-family: 'Merriweather', serif` in
`app.scss` only names a font - it does not load it. Without the actual font file
(nothing in `index.html` referenced it), the browser silently fell back to the generic
`serif` in the stack, which looks closely enough like a normal serif font that nothing
seemed obviously wrong. Added the real Google Fonts `<link>` tags for Merriweather to
`index.html`.

## 2026-12-01 — CI, and building the backend image once in CI instead of on the deploy host

Added `.github/workflows/ci.yml`: a `backend` job (migrations against a fresh PostGIS
service container, then `pytest` and `ruff`) and a `frontend` job (tests, build), on
every push and pull request to `main`. Switched the GitHub default branch from
`spike/data-source` to `main` for this - `main` already contained every commit
`spike/data-source` had (confirmed with `git merge-base`), so nothing was lost, and a
CI/CD setup needs one predictable integration branch.

**Decision: build the backend's Docker image in CI and push it to GitHub Container
Registry (ghcr.io), instead of cloning the repo and running `docker compose build` on
the DigitalOcean droplet.** The droplet only ever runs `docker compose pull && docker
compose up -d` against `docker-compose.prod.yml` - no git, no uv, no Python toolchain
needed there at all, and no risk of the droplet running a half-built or
dependency-mismatched image. Each image is tagged both `:latest` and with its commit
SHA, so a specific build can be pinned to, or rolled back to, without rebuilding
anything.

**`backend/Dockerfile`'s default `CMD` no longer passes `--reload`** - that flag makes
uvicorn watch files and restart on change, which has no purpose in an immutable,
already-built image and only costs CPU. `docker-compose.yml` (local dev only) now
passes it explicitly via its own `command:`, so local hot-reload is unaffected.
`docker-compose.prod.yml` also drops the `./backend:/app` and `/app/.venv` volumes
entirely (nothing to live-edit against a pre-built image) and does not publish `db`'s
5432 port to the host (the `api` container reaches it over the compose network by
service name; a database port has no reason to be reachable from the public internet).

**`API_BASE_URL` (frontend) and `CORS_ORIGINS` (backend) were hardcoded to
`localhost`** - harmless locally, but would have silently broken the moment either side
was deployed to a different origin. Both now read from environment variables (`.env`
locally, platform env vars in production), defaulting to the local dev values.

**Ruff added**, configured to skip `alembic/` entirely (generated migration scaffolding,
not hand-written code) and to ignore two rules that conflict with intentional patterns
already in use: `B008` (FastAPI's `Depends()` in argument defaults is how its dependency
injection is meant to be written) and `DTZ003` (this project's timestamp columns are
naive UTC on purpose - see `measurements.start_utc` in `models.py` - so
`datetime.utcnow()` is the correct call, not an oversight).

## 2026-12-01 — The basemap only broke in the real production build: raster tiles instead of a named vector basemap

**First deploy, map blank in production (both Now and episode detail), working fine in
`ng serve`:** the console showed `@arcgis/core/layers/VectorTileLayer` failing to load
("World Topo") and a generic `TypeError: e[n] is not a function` inside
`RemoteClient.js` - `@arcgis/core`'s web-worker communication bridge. Reproduced locally
by serving the actual `ng build` output (not the dev server) with a plain static file
server: confirmed the bug is specific to Angular's production (minified) build, not to
Netlify or to anything data/CORS-related.

**Root cause: `@arcgis/core` ships pre-minified from npm.** Running Angular's esbuild
minifier over it a second time breaks the internal dispatch its worker bridge relies on.
Confirmed by building with `optimization: false`: the map worked, but that setting also
collapses Angular's route-based lazy-chunk-splitting (almost the entire app - 970+
chunks - loads upfront instead of only the current route), so it is not viable as a fix.

**Ruled out before landing on the fix:**
- Swapping the named basemap (`'topo-vector'` → `'topo'`) does not help - Esri has moved
  essentially all of its named "classic" basemap styles onto the same vector-tile
  pipeline, so the layer that fails is identical either way (same title, same id).
- An Esri Community thread for a similar-looking error
  (https://community.esri.com/en/discussion/1709045) got an official reply blaming an
  Angular 20.x limitation, fixed in Angular 21.1.2+. Not applicable here - this project
  is already on Angular 22.3.0 and the bug still reproduces, so whatever that fix
  addressed is a different underlying cause than ours.
- Switching the Angular build to the legacy Webpack-based builder
  (`@angular-builders/custom-webpack` + `@angular-devkit/build-angular`, confirmed still
  Webpack-backed in v22.3.0) would have worked, matching Esri's own historical Angular
  guide, but is a much bigger change (new dependencies, a different build pipeline) for
  a problem that has a much smaller fix.

**Fix: build the basemap from a classic raster `TileLayer`
(`World_Topo_Map/MapServer`) wrapped in a `Basemap`, instead of asking for a named
basemap string.** Raster tiles are images - no vector-style parsing, no worker RPC
call that minification can break. Confirmed with the real minified production build,
console clean on both the Now and episode detail maps. No new dependencies, no build
configuration changes. The PM10 station data-visualization layers are unaffected -
`GeoJSONLayer` never used the broken code path.

## 2026-12-02 — Daily CAMS cron: the ingestion paths only worked inside a full git checkout

**Found while wiring the droplet's cron for `download-cams-latest`/`cams-forecasts`:**
`cams.py`, `cams_download.py`, `measurements.py` and `eea_download.py` each computed
their own `REPO_ROOT = Path(__file__).resolve().parents[4]` - climbing from the file to
the repo root, which only exists when the code runs from a full git checkout (local
dev: `backend/` sits next to `data/`, `spikes/`). The production image's build context
is only `backend/`, so inside that container `parents[4]` resolved to the container's
filesystem root, outside `/app` entirely - a path the non-root `app` user cannot write
to even once it exists.

**Decision:** one shared `ingestion/paths.py` exposing `DATA_DIR`, overridable via a
`CALIMA_DATA_DIR` environment variable (defaults to today's `<repo-root>/data`
behaviour, unchanged for local dev). `docker-compose.prod.yml` sets
`CALIMA_DATA_DIR=/app/data`, backed by a named volume (`ingestion_data`) so downloaded
files survive between cron runs. Also moved CAMS's own output from
`spikes/src/data/raw/cams/` to `data/raw/cams/` while at it, matching EEA's existing
convention - the `spikes/` path was never anything but a historical shortcut to reuse
`cams.py`'s original glob without touching it (see the 2026-11-29 entry).

**Credentials: environment variables, not a mounted `~/.cdsapirc`.** Confirmed directly
in the installed `cdsapi` package source (`api.py`'s `get_url_key_verify`) that it
checks `CDSAPI_URL`/`CDSAPI_KEY` *before* falling back to the dotfile - not just a
documented fallback, the actual code path. Simpler than mounting a file into the
container at the `app` user's home directory, and the same pattern the project already
uses for `POSTGRES_PASSWORD` (a droplet-only `.env`, never committed).

**A fresh named volume is root-owned; the container runs as a non-root user.** The
first real run inside the container failed with `PermissionError: [Errno 13]
Permission denied: '/app/data/raw'` - Docker initializes a brand-new named volume
owned by root, but `backend/Dockerfile` runs as `app` (uid 10001) by design (so a
compromised app process is not root). One-time fix: `docker compose run --rm --user
root api chown -R app:app /app/data`, overriding the user for just that call. The
ownership change persists on the volume, so normal (non-root) runs work from then on.

**Verified end to end on the droplet:** `download-cams-latest` then `cams-forecasts`
upserted 1,400 rows (56 stations x 25 lead times) from the day's run, matching a local
run exactly. Cron installed for 06:00 UTC daily (the droplet's system time is already
UTC) - chosen as a buffer after the 00 UTC run's nominal time, given ADS queue times
observed anywhere from ~2 minutes to several hours. *(Superseded by the 2026-12-07 entry
below: at 06:00 the day's run is not published yet.)* The EEA up-to-date feed's own
cron: same pattern, hourly at minute 15 (offset from CAMS's 06:00 so the two never
start in the same minute).

## 2026-12-02 — `GET /stations/current` was taking 5-6 seconds on every call

**Found live, in production** (María reported the Now page taking up to a minute to
load, and rendering inconsistently - sometimes only the CAMS grid, sometimes nothing -
across refreshes). Timed the endpoint directly with `curl`, three times in a row:
5-6s every time, not improving - the signature of a query doing real work on every
call, not a cold cache.

**Root cause:** the query grouped the *entire* `measurements` table by `station_code`
to find each station's `MAX(start_utc)`, then joined back to fetch that row:

```python
select(Measurement.station_code, func.max(Measurement.start_utc)).where(
    Measurement.value.is_not(None)
).group_by(Measurement.station_code)
```

`measurements` has ~5.8M rows (5.45M verified + the 369K up-to-date rows ingested
earlier today) and keeps growing hourly now that its own cron is live. The table's
primary key, `(station_code, start_utc)`, does not help the `WHERE value IS NOT NULL`
filter - `value` isn't part of it - so Postgres had to visit the heap for every single
row to check that condition, to answer a query that only ever returns 56 rows (one per
station).

**First attempt, measured and rejected: `DISTINCT ON` plus a new partial index**
(`ix_measurements_station_latest_valid` on `(station_code, start_utc DESC) WHERE value
IS NOT NULL`, added via `ab3e4d9ca333`). `EXPLAIN ANALYZE` showed Postgres choosing a
Merge Join - sorting/scanning the *entire* 5.5M-row partial index and merging it
against `stations`, applying `DISTINCT ON` only at the very end. Execution time: 3s.
Better than before (via the index instead of the heap), but still fundamentally a
full-table operation - Postgres's planner does not turn a plain `DISTINCT
ON`-over-a-join into a per-group index lookup on its own.

**Actual fix: a `LATERAL` join**, one correlated subquery per station
(`ORDER BY start_utc DESC LIMIT 1`, correlated on that station's own `station_code`):

```sql
SELECT s.station_code, m.start_utc, m.value, m.dataset
FROM stations s
CROSS JOIN LATERAL (
    SELECT start_utc, value, dataset FROM measurements
    WHERE station_code = s.station_code AND value IS NOT NULL
    ORDER BY start_utc DESC LIMIT 1
) m;
```

`EXPLAIN ANALYZE`: a `Nested Loop` over the 56 stations, each doing one `Index Scan`
on the same partial index, stopped after 1 row by the `LIMIT`. **6ms**, not 3s - this
is the form that actually turns "56 small lookups" into 56 small lookups, instead of
one operation sized to the whole table. Measured end to end through the real endpoint
(`list_stations_current`): 1.8-2.6ms after the first call (~150ms, process/connection
warmup), down from 5-6s.

**The index needs `CONCURRENTLY` in production, not a plain `CREATE INDEX`:** a normal
index build takes an exclusive lock on `measurements` for as long as it takes to scan
and sort ~5.8M rows - minutes, possibly, and this table has an hourly cron writing to
it live. `CONCURRENTLY` builds the index without blocking reads or writes, at the cost
of needing to run outside the migration's own transaction
(`op.get_context().autocommit_block()` in `ab3e4d9ca333`).

**On droplet size (María asked whether a bigger droplet would have helped):** somewhat,
but it would not have fixed this. The repeated 5-6s timings, not improving across
calls, meant Postgres wasn't benefiting from any cache - more RAM would let it cache
more of the table and run the same full scan faster in absolute terms, but it would
still be a full scan, and `measurements` grows every hour now. The real fix is
algorithmic (don't touch 5.8M rows to answer a 56-row question); droplet size only
changes how badly an inefficient query hurts, not whether it is efficient.

## 2026-12-04 — Production resilience, after the API was killed for running out of memory

**Context:** on 2026-12-03 the kernel's out-of-memory killer killed the API on the 1 GB
droplet while the hourly EEA ingestion job ran beside it, and the API stayed down for 23
hours. Full write-up, with the evidence:
[`docs/incidents/2026-12-03-api-out-of-memory.md`](incidents/2026-12-03-api-out-of-memory.md).
Four decisions came out of it.

**1. `restart: unless-stopped` on every service in `docker-compose.prod.yml`.**
Alternatives: `always` also restarts a container that was stopped on purpose, once the
Docker daemon itself restarts (after a reboot, for instance); `on-failure` restarts only
after a crash. `unless-stopped` covers crashes and reboots, and still respects a
deliberate `docker compose stop`.

**2. Swap now, measure, resize only if the numbers say so.** A 1 GB swap file was added
on the droplet instead of resizing to 2 GB straight away, which would roughly double the
monthly cost. DigitalOcean's current Ubuntu swap tutorial supports exactly this: swap as
a buffer while right-sizing, and more RAM for a server that relies on swap regularly. To
tell which case this droplet is, `ops/log-memory.sh` logs available memory, swap used,
and the kernel's swap-in/swap-out counters every 10 minutes. The decision rule, after 1-2
weeks:
- Swap used, but the counters nearly flat: idle memory parked on disk. Keep the droplet.
- Counters climbing every hour: the machine keeps moving memory to and from disk because
  it is short of RAM. Resize.

`vm.swappiness` stays at Ubuntu's default (60) for now. The tutorial suggests 10 for
general servers, but here swap is meant to park the idle API's memory and keep Postgres's
file cache, which a higher value favours. To revisit with the log's numbers.

**3. Memory-heavy ingestion steps run one at a time, under one `flock` lock**
(`ops/run-ingestion.sh`, called from `ops/crontab`; both now live in the repo instead of
only in root's crontab on the droplet).
- **EEA skips its hourly run if the lock is held.** That is safe: every run re-reads each
  station's full up-to-date file, so the next hour catches up.
- **CAMS processing waits up to 30 minutes for the lock instead.** A skipped run would
  hold the day's forecasts back until the next day's run picked the file up.
- **The CAMS download runs outside the lock.** It mostly waits in the Copernicus queue,
  which can take hours (see the 2026-12-02 CAMS cron entry), and holding the lock
  meanwhile would skip every hourly EEA run.

Alternatives considered:
- **Spacing the jobs out in the schedule alone.** No fixed schedule can guarantee anything
  when one job's duration ranges from minutes to hours.
- **`docker compose exec` into the running API container, instead of a new container per
  job.** It saves only the container overhead (a few MB), not the Python process's
  memory. It would also tie ingestion to the API: during the outage the data kept
  flowing only because the jobs had their own containers.

The scripts are tested in CI on Linux (`ops/tests/test-ops-scripts.sh`, in a new `ops`
job), with real `flock` and a fake `docker`.

**4. An external uptime check in GitHub Actions** (`.github/workflows/uptime.yml`). Every
15 minutes, GitHub's own runners call `/health` and check that the newest station reading
is under 6 hours old (normally 1-3 hours, the EEA's own publishing lag). The second check
catches the API being up while ingestion has silently stopped, which `/health` alone would
miss. A failed run emails the repo owner.

The alternative was an uptime service like UptimeRobot: faster, with one email when the
site goes down and one when it is back, but it needs an external account and has no
data-freshness check. Known limits of the GitHub Actions version:
- Scheduled runs can be delayed under load, hence minutes 7/22/37/52, off the hour.
- Every failed run sends an email while an outage lasts.
- Notifications go to whoever last edited the workflow's `cron` line.
- GitHub disables scheduled workflows in a public repo after 60 days without activity.

## 2026-12-04 — Restart the API when it hangs, not only when it exits

**The gap:** `restart: unless-stopped` (previous entry) only acts when a container
*exits*. A frozen API, alive but not answering, never exits, so Docker leaves it frozen.
That is close to what happened in the ~15 minutes before the 2026-12-03 kill
([incident report](incidents/2026-12-03-api-out-of-memory.md)). The image's health check
(`backend/Dockerfile`: every 30 seconds, 3 retries) already marks that state as
`unhealthy`, but plain Docker (unlike Swarm or Kubernetes) does nothing with it.

**Decision:** `ops/restart-unhealthy.sh`, run by cron every 5 minutes. It asks Docker for
the API container's health and, only when it is `unhealthy`, restarts it and logs the
restart to `/root/restart-unhealthy.log`. A missing container is only logged: the restart
policy and the uptime check already cover that case. Worst case from a hang to a restart
is about 6.5 minutes: ~1.5 minutes for the health check to give up, plus up to 5 until
the next cron run.

**Alternative considered:** the ready-made `autoheal` container, which does the same
thing. Rejected for this droplet:
- It is another image to trust and update.
- It costs memory on a 1 GB machine.
- It needs the Docker socket mounted inside it, which gives it full control of Docker.

The script is about 20 lines, readable in full, and tested alongside the other ops
scripts (`ops/tests/test-ops-scripts.sh`) with the same fake `docker`.

**Known risk:** an API that hangs again right after every restart would restart every 5
minutes. That is still better than staying frozen, the uptime check emails either way,
and the log makes the pattern visible.

## 2026-12-04 — Nightly database backup, with a copy off the droplet

**The gap:** the whole database lived in one Docker volume on one droplet. Losing the
droplet, the volume, or a bad migration would have meant re-ingesting 13 years of EEA data
and every CAMS forecast, which takes days, and the ADS archive is slow and rate limited.

**Decision:**
- `ops/backup-database.sh`, run by cron at 03:00 UTC, writes a `pg_dump --format=custom`
  (compressed, ~128 MB) to `/root/backups` and keeps the newest 7. It writes to a `.part`
  file first and renames it at the end, so a half-written dump never looks like a backup.
- `ops/mac/pull-backup.sh`, run by launchd on the maintainer's Mac at 11:00, copies the
  newest dump with `scp` and keeps the newest 7. A copy that stays on the droplet does not
  survive losing the droplet. launchd runs a missed job when the Mac wakes; if the Mac is
  off all day, the next run copies the newest dump, so a day is skipped, not lost.
- SSH runs with `BatchMode=yes`, so the job fails fast instead of waiting for a prompt.
  The key's passphrase is stored in the macOS Keychain, not removed.

**Alternatives considered:**
- DigitalOcean droplet backups (weekly snapshots, +20% of the droplet price): weekly is
  too coarse, and the snapshot lives with the same provider.
- Object storage (DO Spaces, S3): a better long-term home, but it adds a paid service, an
  access key on the droplet, and a CLI dependency. Worth it if the project outgrows a Mac.
- Copying the raw Postgres volume: only consistent with the database stopped.
  `pg_dump` reads a consistent snapshot while the API keeps running.

**Proof it works:** a backup only counts once it has been restored. The 2026-12-04 dump
was restored into a throwaway `postgis/postgis:16-3.6` container in 27 seconds. Row counts
matched production: 5,825,233 measurements, 239 episodes, 56 stations, 4,092,200 CAMS
forecasts. The two errors `pg_restore` reports are "already exists" for the PostGIS
extension and the `topology` schema, which the image creates itself.

**Restore recipe:** start a fresh PostGIS container, wait for the log line
`init process complete` (not only `pg_isready`: the image restarts the server once after
its setup), then `pg_restore --no-owner --no-privileges -d <db> <file>.dump`.

**Known risks:** the off-site copy depends on one laptop, and nothing alerts when a
nightly run fails. Check `/root/backup.log` and `~/Backups/calima-canarias/pull-backup.log`.
Repeat the restore test after any schema change.

## 2026-12-04 — The droplet runs a pinned backend image, not `latest`

**Before:** `docker-compose.prod.yml` used `ghcr.io/belenng/calima-canarias-backend:latest`.
CI already tags every build twice (`:latest` and `:<commit SHA>`), but `latest` moves to
the newest build on every merge. So the files on the droplet never said which code was
running, any `docker compose pull` could bring in new code without anyone deciding to
deploy it, and a rollback meant first working out which build had been running.

**Decision:** the image tag is the full commit SHA, read from `BACKEND_IMAGE_TAG` in the
droplet's `.env`. Compose refuses to start without it (`${BACKEND_IMAGE_TAG:?...}`), so it
can never silently fall back to `latest`. `ops/deploy.sh <sha>` is the only way it
changes: it pulls the image *before* touching the running API (a typo or an unpublished
build stops there, with the old tag restored), recreates the API, and logs each deploy
with the previous SHA in `/root/deploys.log`, so a rollback is `deploy.sh <previous sha>`.
The cron ingestion jobs use the same pinned image, since they run through the `api`
service.

**Alternative considered:** pinning by image digest (`@sha256:...`) instead of the SHA
tag. A digest is immutable even if someone re-pushed a tag, but it's unreadable and
doesn't map back to a commit at a glance. CI never re-pushes a SHA tag, so the SHA gives
the same guarantee in practice and reads as "this commit".

## 2026-12-04 — The hourly EEA job upserts only recent rows, not the whole year

**Before:** each EEA up-to-date file holds a station's whole year so far, and every hourly
run upserted all of it: about 371,000 rows (49 stations × ~8,000 hours), about 2 minutes,
to add roughly one new hour per station. The time and memory grew every week of the year,
on the droplet that ran out of memory on 2026-12-03
([incident report](incidents/2026-12-03-api-out-of-memory.md)).

**Decision:** before upserting, the job reads each station's newest stored `start_utc`
and keeps only rows from that hour minus a 48-hour safety margin onwards
(`rows_since_latest_stored` in `ingestion/measurements.py`). That is about 50 rows per
station, around 2,500 in all. A station with nothing stored yet keeps every row.

The newest hour per station comes from a `LATERAL` join, the same shape as
`GET /stations/current` (2026-12-02 entry): for each station, one backward read of the
primary key `(station_code, start_utc)`, stopping at the first row. A
`GROUP BY station_code` with `max(start_utc)` would read every row of the table.

**Why a margin, and why 48 hours:** the EEA feed is not strictly append-only. A station
can deliver an hour late, and a recent value can be corrected or invalidated. Re-upserting
the last two days picks those up, at a cost of about 50 rows per station.

**Known gap:** a correction to an hour more than 48 hours before a station's newest stored
hour is not picked up by the hourly run. Up-to-date values are provisional anyway: the
yearly verified dataset replaces them, and a verified row always wins over an up-to-date
one.

**Not changed:** the download step. The `/ParquetFile/urls` endpoint the job calls hands
back ready-made files, one per station for the whole year, so the job still downloads and
reads all 49 every hour. Whether the EEA service can return only recent hours is untested;
filtering before the database write is the part fully under our control.

## 2026-12-04 — Mobile layout: legends move below the map, placed by CSS

**The problem:** at 375px wide, the Now page's legend (added inside the map with
`view.ui.add`) covered 466 of the map's 500px height and two thirds of its width, and cut
off its own labels. The episode page
put a 220px legend beside the map, leaving the map 139px wide. Both tables made every
page scroll sideways, and the nav squeezed "Precisión del pronóstico" onto three lines.

**Decision:**
- The legend stays where the template puts it, next to the map container, and CSS
  places it: over the map's corner on wide screens, below the map under 960px. On the
  episode page a CSS grid does the same, with the time bar kept straight under the map
  it controls.
- Two breakpoints in `src/styles/_breakpoints.scss`: 640px (phones) for nav, padding,
  tables and map height, and 960px (tablets in portrait too) for legends only. Below
  960px a map is too narrow to give up 220-300px to a legend over or beside it.
- Wide tables scroll sideways inside their card (`.table-scroll`) instead of moving the
  whole page.
- On phones, maps are `60svh` tall rather than 500px, so there is always page left
  around the map to scroll with instead of panning the map.

**Alternative considered:** keeping `view.ui.add` and moving the legend's DOM node in and
out of the map view from TypeScript with a `matchMedia` listener. It works, but it puts
layout in two places (TypeScript and SCSS) and needs a listener cleaned up on destroy;
CSS alone does it.

## 2026-12-04 — Error reporting with Sentry: errors only, without visitor IPs

**Before:** an error in the API or a cron ingestion job left a trace only in the container
log on the droplet, which nobody reads unless something already looks broken. An error in
a visitor's browser left no trace at all.

**Decision:** Sentry (hosted, EU data region), with two projects: `calima-canarias-server`
(the API and the `calima-ingest` CLI, which share `backend/src/calima_api/monitoring.py`)
and `calima-canarias-frontend`. Two projects because the stack traces, alerts and noise
differ, and a frontend error flood shouldn't bury a failed cron job.

- **Errors only.** No tracing, profiling, logs or Session Replay.
- **Off unless configured.** Nothing is sent without `SENTRY_DSN` (backend) or
  `SENTRY_FRONTEND_DSN` (Netlify build), so tests and local runs stay silent.
- **Environment.** The Python SDK's own default is `production`. `init_sentry()` defaults
  to `development` instead, and `docker-compose.prod.yml` sets `production` explicitly, so
  a laptop run is never reported as production. The frontend uses Netlify's `CONTEXT`
  (`production`, `deploy-preview`, ...).
- **Release.** The commit SHA on both sides: `BACKEND_IMAGE_TAG` for the API (the image has
  no `.git` to read it from) and Netlify's `COMMIT_REF` for the frontend. An issue then
  shows which deploy introduced it, and both apps' errors line up per commit.

**What a report leaves out, and why.** The site has no accounts, so no report needs to
know who the visitor was.
- No user info, and request headers matching `forwarded`, `-ip`, `remote-`, `via` or
  `-user` are dropped. Turning off user info alone is not enough: Caddy passes each
  visitor's IP on in `X-Forwarded-For`, and that header would still be sent.
- No cookies.
- No local variables in stack frames. Sentry's built-in denylist hides a variable named
  `password`, but not a password inside a connection string or a dict, which is how the
  database driver holds it while connecting. File, line, function and the source lines
  around each frame are still sent, which is usually enough to find the cause.
- No location. Sentry works out an approximate location (country and city) from the
  address each report arrives from, even with all of the above off. Sentry's "Prevent
  Storing of IP Addresses" setting doesn't stop that, according to its docs. What does is
  an Advanced Data Scrubbing rule, set in both projects' settings (Security & Privacy), not
  in code: `[Remove] [Anything] from [$user.geo.**]`. Recreate it there if a project is
  ever recreated.

`backend/tests/test_monitoring.py` checks the IP header and the local variables against
events captured in memory, and each test fails if its setting is removed.

Checked on real events in Sentry: no IP address, no IP header, no cookies, 0 of 27 frames
with variables. Before the location rule, a test event stored "Santa Cruz de Tenerife";
after it, a new event in each project stored no location.

**The frontend DSN is public.** Like the ArcGIS key, it ends up in the browser. It only
allows sending events to this project, not reading them.

**Cost:** one backend dependency (`sentry-sdk`) and one frontend dependency
(`@sentry/angular`, about +100 kB on the main bundle: 3.85 MB to 3.95 MB).

**Alternatives considered:**
- Logging only (better container logs): no grouping of repeated errors, no alert, and
  still nothing from the browser.
- Self-hosted Sentry, or GlitchTip (a lighter Sentry-compatible server): no data leaves
  our own server, but self-hosted Sentry needs far more memory than the 1 GB droplet, and
  either one is another service to run, update and back up.
- Tracing, logs and Session Replay: declined for now. Replay records what visitors do on
  the page, a privacy cost this project doesn't need. Tracing adds overhead to every
  request; worth turning on when there is a performance question to answer.

**Next:**
- Sentry Crons for the EEA, CAMS and backup jobs, so a job that silently stops running
  raises an alert (today only a job that runs and fails does).
- Source maps for the frontend: the production build is minified, so its stack traces
  show one-letter names until source maps are uploaded at build time.

## 2026-12-07 — Phones navigate with a bottom tab bar; Historial shows cards

**The problem:** the first mobile pass let the nav links wrap onto two lines. That fixed
the overflow but left an 81px header that stays on screen while scrolling, no site name,
and links 21-27px tall, well under the 44px a finger needs. Historial was a six-column
table on a screen with room for two or three: station codes, island lists half a screen
wide, and a page that scrolled sideways inside its card.

**Decision:**
- Under 640px the pages are a tab bar fixed to the bottom of the screen: four 56px-tall
  tabs with an icon and a short label ("Precisión" for "Precisión del pronóstico"). The
  header keeps only "Alisios". Wider screens keep the links in the header.
- Historial is a grid of cards at every width (one column on phones, as many 18rem
  columns as fit above that). Each card shows the dates in words, the duration, the peak
  compared with the EU daily limit ("8,8× el límite diario de la UE"), a bar, and the
  islands from west to east. 12 cards at a time, with a "Mostrar más" button.
- The bar fills up to 10× the EU limit (500 µg/m³). Peaks run from 50 to almost
  1,800 µg/m³ with a median near 100, so a scale up to the highest would leave most bars
  as slivers. 10 of 239 episodes reach the cap; their exact value is printed beside it.
- Every bar uses the Now map's colour for "50+ µg/m³", since every episode is above the
  limit by definition. Grading episodes by severity (e.g. 2×, 4×) is a domain choice not
  made yet.
- The Historial link stays marked on an episode's page (`/episodio/:id`), which lives
  outside `/historial`.

**Alternatives considered:**
- A hamburger menu: one line of header, but the pages are hidden behind a tap, and
  hidden navigation tends to be used less. With only four pages, a tab bar shows them
  all, within reach of the thumb.
- Keeping the table on wide screens and cards only on phones: either two templates to
  keep in step, or both rendered and one hidden with CSS. The cards read well at every
  width, and the table had no sorting that would be lost.

**Not done here:** the station still shows as its code, because the episodes API returns
only the code, and some stations have no real name in the database (their name is a code
too). That is a data fix.

## 2026-12-07 — Pages that load data show an error and a retry, and give up after 20 s

**Context:** Historial and Precisión read the API through `toSignal(...)` with an initial
`null`, and showed "Cargando..." while the value was `null`. A request that failed or never
finished kept it `null` for good: the page said "Cargando episodios..." until a reload.
The episode page set up its legend and time bar only after its measurements loaded
(~2 s on production), with no message meanwhile, and leaving it before then logged an
`AbortError`.

**Decision:**
- Historial and Precisión load through `rxResource` (Angular's own resource API). It
  tracks loading, error and value, and has `reload()`, so a failure shows "No se pudieron
  cargar..." and a "Volver a intentar" button.
- Requests to our API carry `timeout: 20_000` (HttpClient's own option): a request the
  browser never completes turns into that error instead of loading forever.
- The episode map says "Cargando mediciones..." until the data is in, and shows an error
  with a retry if the layer fails to load (including an episode with no measurements).
  The `AbortError` from leaving mid-load is expected and ignored.

**Alternatives considered:**
- `toSignal` with `catchError` mapping the failure to an error value: works, but needs a
  hand-made state type and a way to re-subscribe for the retry, which `rxResource`
  already has.
- `httpResource`, which makes the request itself: it would move the URL out of the
  services, which the Now page and the tests use as the one place that knows the API.

## 2026-12-07 — Historial cards draw the islands, coloured by each island's own peak

**Context:** Each Historial card showed the episode's overall peak, a bar and the list of
affected islands as text. A small map of the archipelago says more at a glance: which
islands had dust, and where it was worst. Colouring each island needs a value per island,
and `/episodes` only returned the episode's overall peak.

**Decision:**
- **Outlines:** Eurostat GISCO's NUTS 2024 regions at 1:1 million. Each island is its own
  NUTS-3 region (ES703-ES709), so nothing has to be matched by hand.
  `frontend/scripts/build-island-outlines.sh` projects them to UTM 28N in PostGIS,
  simplifies them to 300 m and writes one SVG path per island (~6 KB). The card draws
  them as inline SVG, not as an ArcGIS map: twelve map views on one page would load the
  SDK, a basemap and tiles twelve times.
- **Colour:** the episode map's own scale (0 / 50 / 150 / 500 µg/m³), now shared through
  `pm10-color-scale.ts`, so an island is the same colour on the card and on the episode
  page. Islands without an episode are grey.
- **Per-island peak stored at detection:** `episode_islands.peak_value` holds the highest
  daily mean at any station on that island, within that island's dates. Detection
  computes it with the same rule as the episode's peak (a day counts with at least 18
  valid hours). `/episodes` returns it as `island_peaks`.
- **Backfill in the migration:** the migration adds the column and fills it for the
  existing episodes with one SQL statement using the same rule. Re-running detection on
  production is not needed, and so episode IDs do not change.

**Alternatives considered:**
- **Compute the per-island peaks in the `/episodes` query:** the database planned a hash
  join over every measurement, ~17 s. Rewritten with a `LATERAL` join it took ~0.2 s
  warm, plus ~1.3 s of JIT compilation on a cold run, on every Historial load. The values
  only change when detection runs, so storing them there costs nothing at read time.
- **Fetch each episode's measurements from the card:** 12 requests of 50-180 KB on every
  page of cards, ~2 s each on production.
- **Colour every affected island with the episode's peak:** no extra data, but it loses
  the information the map is for. In February 2020 Gran Canaria peaked at 1,795 µg/m³
  and Lanzarote at 438.
- **Draw the outlines by hand or take them from a generic SVG:** no known source or
  licence, and shapes that drift from the real coastline.

## 2026-12-07 — Site icon, tab titles and share preview

**Context:** the browser tab said "Frontend" with Angular's logo, and a link to the site
pasted in WhatsApp or LinkedIn showed only the bare URL. Both are the first thing someone
sees of the project, often before opening it.

**Decision:**
- Icon: a sun on the horizon, the pale sky of a calima day: Phosphor's `sun-horizon`
  glyph (MIT licence) in its bold weight, brown, with the sun filled orange on a pale
  yellow square. The bold weight because the regular one's lines are 1px wide at 16px and
  blur in a browser tab. It names the subject, Saharan dust, rather than the site's
  name. Served as SVG, with a 32px `.ico` and a 180px PNG for the iOS home screen.
- Tab titles: "Página · Alisios" (`pageTitle()` in `page-title.ts`), so the page shows
  first when tabs are narrow; the home page is "Alisios · Calima en Canarias".
- Open Graph and Twitter card tags in `index.html`, with a 1200×630 image. Link-preview
  bots don't run JavaScript, so the tags are static and every page shares the same
  preview. The image shows only facts that won't go stale: what the site does, that the
  data starts in 2013, and the highest daily mean on record (February 2020).
- The images are rendered from HTML/SVG sources in `frontend/brand` by `render.sh`,
  using the installed Chrome in headless mode and macOS `sips`: no image library added
  to the project, and the sources stay editable.

**Alternatives considered:**
- A wind icon (the "alisios" are the trade winds): ties to the name, but wind is not
  what the site measures, and the version with dust particles lost its detail at 16px.
- Our own drawing (a circle over two lines): simpler at 16px, but the Phosphor glyph,
  with its rays, reads as a sun at once and comes from a maintained icon set.
- Per-page previews (e.g. an episode's own map): needs server-side rendering or
  prerendering so bots see different tags per URL. Not worth it while the site is shared
  mostly by its home page.

**Not done here:** `og:url` and `og:image` point at the Netlify address; they change if
the site moves to its own domain. GitHub's repository preview is set by hand
(Settings → Social preview) with the same image.

## 2026-12-07 — Episodes built on unverified EEA data are saved as provisional

**Context:** Detection reads every measurement, including the EEA's `up_to_date` readings,
which are not validated yet and are replaced by the verified dataset about a year later.
`save_episodes` saved every episode as `confirmed` anyway, so recent episodes looked as
final as 2015's. Metodología also said `up_to_date` was used only for the home page.

**Decision:**
- An episode is `provisional` when any of its island-days (an island, within that
  island's own dates in the episode) has an `up_to_date` reading; otherwise `confirmed`.
  Detection works this out per episode (`_data_status`), so `save_episodes` no longer takes
  one status for the whole set.
- Re-running detection after the verified data is loaded turns them into `confirmed`.
- `/episodes` returns `data_status`. Historial labels provisional cards and, when the
  filters show one, explains the label above the grid. The default year stays 2025.

**Alternatives considered:**
- **Leave `up_to_date` out of detection:** simpler, and the old Metodología text would
  have stayed true, but Historial would miss this year's episodes until the verified data
  arrives, about a year later.
- **Provisional per day, not per episode:** more exact, but a card can only say one thing,
  and one unverified day is enough for the episode to change.


## 2026-12-07 — Detection runs daily and keeps each episode's id

**Context:** Detection only ran by hand, so production had no 2026 episodes. It also
deleted and re-inserted every episode on each run, so every id changed, and with it
every `/episodio/<id>` link. Run daily, that would break shared links every morning.

**Decision:**
- `save_episodes` matches each detected episode to an existing row by its dates and its
  set of islands. A match keeps its row and id; its peaks, status and per-island rows
  are updated. Rows that match nothing are deleted; episodes that match nothing get new
  rows. On the local data, a second run keeps all 257 ids.
- `ops/run-ingestion.sh detect`, from cron at 05:30 UTC. It waits for the shared lock,
  like CAMS, so it never runs beside another memory-heavy step on the 1 GB droplet.
- Metodología no longer says detection is compared against the MITECO/CSIC reports in
  general: only February 2020 has been checked, by hand. A year-by-year comparison
  (enter the "Africanos × Canarias" ranges from the reports, then count how many our
  detection finds) is planned for v2.

**Alternatives considered:**
- **Use the start date as the URL instead of the id:** stable while the dates hold, but
  two episodes can start the same day on distant islands, and it changes every route.
- **Match on the start date alone:** keeps an id when an episode grows by a day, but can
  pair an episode with a different one that happens to start the same day.

## 2026-12-07 — Verification metrics are stored once a day, not computed by the API

**Context:** The API computed each set of verification metrics on its first request
after starting, from every measurement and CAMS forecast (~5.4M + ~4M rows), and kept
it in memory: ~9 s locally, ~20 s on the droplet. The first visitor after every deploy
or restart waited that long, at the edge of the 20 s request timeout, and the numbers
never changed after the daily CAMS run until the next restart.

**Decision:** A `verification_results` table holds each set as JSON. The CAMS cron job
recomputes all of them (`calima-ingest compute-verification`) right after loading the
day's forecasts, still holding the ingestion lock. The API only reads the table (~4 ms).
If a set is missing, the API computes and stores it once, so a fresh database works
before the first cron run.

**Alternatives considered:**
- **Compute at startup instead of on the first request:** the first visitor no longer
  waits, but the numbers still go stale between restarts, and a 1 GB droplet would do
  the heavy work during every deploy.
- **Faster SQL (precomputed daily means):** cuts the time, but still recomputes the
  same numbers on every start, when they only change once a day.

## 2026-12-07 — The Historial chart is hand-drawn SVG, not Vega-Lite

**Context:** Historial listed episodes one year at a time, so the site never showed the
question the project starts from: how many calima days each year since 2013. One chart
answers it. `CLAUDE.md` names Vega-Lite for charts, but it was never installed.

**Decision:** An Angular component draws calima days per year as SVG bars, computed from
the episode list the page already loads (`calima-years.ts` for the numbers,
`year-chart-layout.ts` for the pixels, both tested). Each bar is a button that sets the
year filter, or clears it when its year is already selected. A day counts once however
many episodes cover it, and in its own year; an episode and its peak count in the year it
starts, like the year filter. The chart covers every island whatever the island filter
says: the API has no per-island dates, and an island's own range can be shorter than its
episode's. Provisional years are a pale bar with a dashed edge rather than a hatch
pattern, because `url(#pattern)` breaks in Safari and Firefox under `<base href="/">`.

**Alternatives considered:**
- **Vega-Lite:** axes, legend and tooltips for free, and every later chart is ~20-30
  lines of JSON. But it is three new packages (vega, vega-lite, vega-embed, ~283 KB
  gzipped) for one bar chart, its tooltips never quite match the site, and it evaluates
  expressions with `new Function`, which a strict Content-Security-Policy would block.
  Worth revisiting if the site gets time-series charts (hourly PM10 in an episode, bias
  by lead time).
- **No chart, only a sentence ("72 days in 2022, the most since 2013"):** cheaper, but
  loses the shape of the series, which is what a visitor asks about first.

## 2026-12-07 — The daily CAMS download runs at 11:00 UTC and catches up on missed days

**Found:** production had a single 2026 CAMS run, the one from 2 December, downloaded
by hand while setting up the cron. Every 06:00 run since then was rejected by the ADS
with `400 ... Request has not produced a valid combination of values`. ECMWF guarantees
the 00 UTC run on the ADS only by **10:00 UTC** ("Data availability" in the
[CAMS global forecast documentation](https://confluence.ecmwf.int/display/CKB/CAMS:+Global+atmospheric+composition+forecast+data+documentation));
until then, the day's date is not among the values the ADS accepts, so the request is
refused as invalid rather than queued. The error only reached a log file on the droplet;
the ingestion CLI reports to Sentry since the same day.

**Decision, two parts:**
1. **Cron at 11:00 UTC** (`ops/crontab`): one hour after the guarantee. The EEA job
   runs at minute 15 and episode detection at 05:30, so they still never start together,
   and the download runs outside the ingestion lock anyway (`ops/run-ingestion.sh`).
2. **`download-cams-latest` catches up**: it requests every 00 UTC run of the last 7
   days that has no file yet, oldest first, one request per day. Usually that is only
   today's run; after a missed day (ADS late, droplet down) the next run fetches it.
   If a day still fails, the others are kept and the command ends with an error, so
   Sentry hears about it and the day is retried the next morning. Before 10:00 UTC it
   stops at yesterday's run, so a manual run at any hour does not ask for an
   unpublished one.

**Alternatives considered:**
- **Only move the cron:** fixes the cause, but a single bad day (ADS later than its
  guarantee, a deploy at 11:00) would still lose that day's forecasts for good.
- **Retry inside the command until the run appears:** keeps a container alive for hours
  on a 1 GB droplet, the memory pressure behind the 2026-12-03 outage.
- **One request for the whole missing range:** a single queue wait instead of one per
  day, but if any day in the range fails, none of them arrive.
- **No limit on how far back it looks:** a wrong date or an emptied data folder could
  queue hundreds of requests. Seven days covers a realistic outage; anything older is a
  backfill, done with `spikes/src/spikes/download_cams.py` and loaded by hand.

## 2026-12-08 — Pages are lazy-loaded, and the rest preloaded after the first

**Context:** `app.routes.ts` imported the five pages at the top of the file, so the
bundler put all of them, the ArcGIS map code included, in `main.js`: every visit
downloaded every page before showing any. The initial bundle was 4.00 MB (824 kB
compressed), over the 3 MB warning budget for weeks, and the episode header went past
the 4 MB error budget, which failed the frontend build in CI and on Netlify. The
2026-11-29 budget entry had already called route lazy-loading overdue.

**Decision:** Each route uses `loadComponent: () => import(...)`, so each page is its
own chunk, fetched when its route is first opened. The router is set up with
`withPreloading(PreloadAllModules)`: once the first page is shown, it downloads the other
pages in the background, so the next click does not wait. The initial bundle is now
775 kB (147 kB compressed), under both budgets. Whatever URL a visitor opens first (a
link straight to an episode, say) is the page that loads first.

**Alternatives considered:**
- **Raise the budget to 5 MB:** one line, but the site stays as heavy, and the budget
  is there to catch exactly this.
- **Lazy loading without preloading:** downloads only the pages a visitor opens, but
  the first click to each page waits for its chunk. With five pages, most of them a few
  kB, preloading costs little: after Inicio it adds about 90 kB compressed, most of it
  the episode page.
- **Preload on hover or when a link is visible** (e.g. `ngx-quicklink`): downloads
  less, but it is a new dependency for a five-page site.

## 2026-12-09 — `official_episodes` dropped: no code used it

**Context:** `official_episodes` and its `DustType` enum were created on 2026-11-26 to
hold episode dates from the MITECO/CSIC annual reports, so our own detection could be
checked against the published record. No rows were ever entered, and no code read or
wrote the table: the February 2020 check was done by reading the report itself (see the
2026-11-26 entry).

**Decision:** remove the model and the enum, and drop the table and its `dusttype` type
in a migration. The comparison with the MITECO/CSIC record stays in phase 2, and the
table it needs will be designed then, together with the code that fills it.

**Alternative considered:** keep the table with a comment saying it is not filled yet.
It costs nothing to keep, but a schema with an empty table that nothing uses reads as a
feature that exists, and the README diagram showed it as one.

## 2026-12-09 — One daily-mean rule for detection, verification and the episode map

**Context:** three places turn hourly readings into daily means: episode detection,
forecast verification, and `GET /episodes/{id}/measurements`, which feeds the episode
map. Detection and verification each had their own copy of the query, of the 18-hour
rule and of the 50 ug/m3 limit. The episode map had no 18-hour rule at all, so it showed
555 station-days averaged from fewer hours, and 13 of them were higher than the
episode's own peak.

**Decision:** one module, `daily_means.py`, holds `MIN_VALID_HOURS`, `PM10_DAILY_LIMIT`
and the daily-mean query, and all three import it. Checked against the local database
before and after: the same 257 episodes and the same verification metrics; the daily
means differ only in the 15th decimal place on 5 of 230,785 station-days, from Postgres
summing in a different order. The episode map lost the 555 short days and nothing else.

**Still open:** the map shows every station of the episode's islands for the whole
episode, while each island's peak only counts that island's own dates. So on 9
station-days the map still shows a value above the episode's peak: one station on an
island that did not qualify that day (e.g. Fuerteventura, 2021-08-17, 213 ug/m3, in an
episode whose peak is 174). Not changed: whether the map should follow each island's
own dates is a design question, not a bug.

## 2026-12-13 — Loading skeletons, and the footer held at the bottom

**Context:** since pages are lazy-loaded (2026-12-08), on a first visit the header and
footer are drawn before the page's own code has downloaded. The footer sat right under
the header, then jumped down when the page arrived. On Inicio, the map then showed
"Cargando mapa..." in small text on a gray box for the seconds it takes to draw.

**Decision:**
- The shell is a column at least as tall as the screen, and the page (`<main>`) grows to
  fill it, so the footer stays at the bottom while a page loads, or when a page is
  shorter than the screen.
- Until the first page is on screen, `<main>` shows a skeleton shaped like Inicio's text
  and map, where most visits start. Only for the first navigation: on later ones the
  previous page stays visible until the next one is ready, and preloading keeps that
  wait short. A navigation error ends it too, so a failed download does not leave a
  skeleton loading forever.
- The map's loading text became a skeleton of the same size, so the page skeleton gives
  way to it without anything moving. Screen readers still hear "Cargando mapa…" (a
  `role="status"` with visually hidden text). The sweep animation is off for visitors who
  turn animations off in their system (`prefers-reduced-motion`).

**Alternatives considered:**
- **A spinner:** says "wait" but not what is coming. A skeleton in the page's shape also
  holds the page's space, so nothing jumps when the content arrives.
- **One skeleton per page shape:** closer to the real page on a first visit to Historial
  or an episode, but five templates to keep in step with five pages, for a moment that
  preloading makes rare.
- **Hiding the footer until the page is ready:** removes the jump, but leaves an empty
  screen under the header.

## 2026-12-27 — The Now page says when the whole network's data is old

**Context:** on 2026-12-23 Spain's PM10 data stopped updating in the EEA's up-to-date
feed, while Portugal, Ireland and France stayed current. The uptime check failed, as it
should, but the Now page kept drawing readings that were days old as if they were
current: `stale` only flags a station after 7 days without data.

**Decision:** when the newest reading across all stations is 6 or more hours old, a
notice above the map gives its time, says the map is not the current situation, and links
to MITECO's air quality index.
- 6 hours is the uptime check's limit, so the page and the alert agree. Shorter gaps in
  the feed show the notice too, which is right: the readings are old then as well.
- The notice does not name a cause. From the API's answer, a stalled EEA feed and a
  stopped ingestion cron look the same.
- `stale` stays as it is: it means one station went quiet, not the whole network.
- An error answer from `/stations/current` now shows the map's load error, instead of a
  map with no stations.

**Alternatives considered:**
- **Computing it in the API:** one definition for the page and the alert, but a new field
  and a backend deploy for one comparison. Worth revisiting if the alert learns to tell
  the two causes apart.
- **Lowering `stale` to 6 hours:** every station would turn into a "!", hiding the last
  known values, and one station's late upload would look like a fault.

## 2026-12-29 — Translations use Angular's own i18n (`@angular/localize`)

**Context:** the site is going to be in Spanish, English and German. Every text was
written directly in templates and TypeScript, with nothing marking it as translatable.

**Decision:** Angular's official i18n. Texts stay in Spanish where they are, marked with
`i18n` in templates and `$localize` in TypeScript. `ng extract-i18n` collects them into one
file to translate, and the build makes one copy of the site per language. This first step
only marks the texts; the translations and the language selector come next.
- **No fixed ids on the messages.** Angular derives each id from the Spanish text, so
  changing a text makes its old translation stop matching, and the build can fail on it,
  instead of the site showing a translation of something it no longer says.
- **One and many are separate messages** ("1 día", "3 días"), and so are the date formats:
  `$localize` has no plural rules, and all three languages only need those two forms.
- **The API keeps its Spanish level names** (`bajo`, `moderado`...). The Now page turns them
  into the page's language (`now/station-labels.ts`); the API still decides the level.
- **Numbers follow the page's language.** One visible effect already: Precisión's table now
  writes 2,4 instead of 2.4, like the rest of the site.

**Alternatives considered:**
- **Our own typed dictionaries**, as in María's Astro site: no new dependency and one
  build, but it is one more thing to maintain next to what Angular already offers.
- **Transloco:** changes language without reloading, but adds a third-party library and
  loads the texts at runtime, for a choice a visitor makes once.

## 2026-12-29 — One copy of the site per language, and a selector that remembers

**Decision:** Spanish stays at `/`, so no existing link changes; English is at `/en/` and
German at `/de/`, with the same page addresses after the prefix. The header has the same
language selector as María's other site.
- **Changing language loads the page again**, on the same address in the other copy. Each
  language is its own build, and ArcGIS takes its language from the page when it loads.
- **The choice is remembered** in the browser (`localStorage`). Only the Spanish copy sends
  a visitor to their saved language: a link to `/en/` or `/de/` already says what it wants.
- **The browser's language is not used** to choose one: a visitor stays on the address they
  opened until they pick a language.
- **A missing translation fails the build**, instead of showing Spanish in the middle of an
  English page.
- `index.html` is not covered by Angular's i18n, but link previews only read that file, so
  `scripts/localize-index.js` translates its title, description and preview tags after the
  build. The preview image itself is still in Spanish.
- `ng serve` builds one language at a time, so it hides the selector. `npm run preview`
  serves the finished build with all three.

**Alternatives considered:**
- **Translated page addresses** (`/en/history`): nicer to read, but the selector and the
  routes would need a table of equivalent addresses.
- **XLIFF files**, Angular's default: they carry the Spanish text beside each translation,
  but are far longer to read and edit by hand than JSON.
