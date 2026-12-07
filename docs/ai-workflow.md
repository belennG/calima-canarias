# AI workflow — things that went wrong and how we caught them

Per `CLAUDE.md`: when Claude gets something wrong and we catch it, log it here —
what happened, how we caught it.

## 2026-11-29 — Diary notes fell behind the actual work

**What happened:** `notes/27-nov.md` was written mid-session (around 16:25), but the
session kept going for two more hours that same day and shipped four more features
(episode detection v1 finished, CAMS forecast extraction at stations, the episodes
endpoint + Historial page, forecast verification metrics). The note was never updated
to include them, so it ended with "pendiente para la próxima" on things that had
actually already shipped that day. `notes/28-nov.md` (the next day's session — the
episode-detail time-lapse feature, Time Bar + Legend) was never written at all.

**How we caught it:** María asked directly — "qué hicimos el viernes? lo subiste a las
notas del día?" — and checking `git log` against the notes directory showed the gap.

**Lesson:** "end of session, write the diary" was being read as "end of the Claude Code
conversation," not "end of the actual work day." When one conversation spans a long
stretch of real work (or work resumes later in the same thread), the diary entry needs
to be revisited before considering the day done, not written once and left — and a day
with commits but no note file is a clear signal to check, not just at session close.

## 2026-12-02 — One commit carried two unrelated changes

**What happened:** on `feat/cams-daily-download`, a commit meant to add the CLI command
to download today's CAMS forecast run also carried an unrelated `CLAUDE.md` scope change
(moving GeoServer out of the MVP, into Phase 2) that had been made in the same working
session but had nothing to do with that feature.

**How we caught it:** checking the commit's own contents before pushing showed the two
unrelated changes sitting together. Fixed with `git reset --soft HEAD^` (undo the commit,
keep the changes staged) and re-committing as two: `feat: add a CLI command to download
today's CAMS forecast run`, then `docs: move GeoServer out of the MVP scope, into Phase
2` — both ended up in PR #11.

**Lesson:** working on one feature branch for a while, with other small decisions made
along the way, doesn't mean they belong in the same commit. Check what a commit actually
contains before pushing, not just what you set out to do when you started typing it.

## 2026-12-02 — A cached CI status, almost trusted instead of checked live

**What happened:** before merging PR #11, a CI-status read came back from a cache and
looked like everything had already passed. Merging on that alone would have been
premature — that cached read was a snapshot, not a guarantee the run was actually
finished at that exact moment.

**How we caught it:** María re-checked directly on GitHub before the merge went ahead.
By then CI genuinely had finished and gone green, so no bad merge happened — but only
because the live state was checked instead of trusting the cached one.

**Lesson:** a cached status read is fine for "how's it looking," never for "is it safe
to merge now." Re-confirm live, right before the merge, every time — the cache can be
seconds behind a run that just finished, or just as easily behind one that hasn't.

## 2026-12-02 — A query fix that looked right was still slow

**What happened:** `GET /stations/current` was taking 5-6 seconds on every call. The
first fix attempt rewrote the query with `DISTINCT ON (station_code)` plus a new partial
index — the standard Postgres idiom for "latest row per group," and it read as correct.

**How we caught it:** instead of shipping it on the strength of looking right, we ran
`EXPLAIN ANALYZE` against it. Postgres chose a `Merge Join` that still scanned and merged
the whole partial index before applying `DISTINCT ON` at the end — about 3 seconds, not a
meaningful improvement. A `LATERAL` join instead produces a `Nested Loop` with one index
scan per station, stopped by `LIMIT 1` — 6ms.

**Lesson:** "the standard idiom for this" is not evidence that it is fast for this table
and this planner. `EXPLAIN ANALYZE` before shipping a query fix, every time — the rejected
attempt is kept in `docs/decisions.md` alongside the one that worked, numbers included, so
the reasoning survives.

## 2026-12-04 — A plausible suspect from reading code, ruled out by the kernel's own report

**What happened:** the API had been killed for running out of memory (exit code 137,
`OOMKilled=true`) at 11:45, which matched no cron's *start* time. Claude read that as
"no cron involved", and from reading the code named the forecast-verification endpoints
as the leading suspect: they build per-station, per-day dictionaries inside the API
process.

**How we caught it:** the suspect was labelled a hypothesis, and María was asked for the
evidence before anything changed. The API's logs showed those requests had finished
fine well before the kill. The kernel's OOM report showed the API was the *victim*, the
largest process, while the hourly EEA ingestion job (started at 11:15 and still running
at 11:45) used memory beside it. Full write-up in
`docs/incidents/2026-12-03-api-out-of-memory.md`.

**Lesson:** reading code gives suspects, not causes. In an incident, get the system's own
record first: exit code, Docker's OOM flag, the kernel's report. And "the time matches no
job's start" is not "no job was running": a job that started earlier can still be going.

## 2026-12-04 — Two claims from memory, corrected by checking the source before documenting them

**What happened:** while planning the fixes for the outage above:
- Claude stated that DigitalOcean recommends *against* swap on its droplets, because of
  SSD wear. That warning existed in older versions of DigitalOcean's tutorial. The
  current one presents swap as a buffer while right-sizing, and recommends more RAM if a
  server relies on swap regularly.
- A comment in `ops/run-ingestion.sh` said a skipped CAMS processing run loses that
  day's forecasts. `cams-forecasts` re-reads every downloaded file, so a skipped run only
  delays them by a day.

**How we caught it:** before writing either claim into `docs/decisions.md`, Claude read
the current tutorial in the browser (a plain fetch returned only the page's navigation)
and read the `cams-forecasts` command's code. Both corrections landed before the branch
was pushed.

**Lesson:** a provider's guidance changes over time, and code changes too. Check the
current source before a claim goes into the docs, not after.

- **2026-12-04, backups.** (1) Claude's `sed` command meant for the installed copy of the
  launchd `.plist` also rewrote the repo copy, putting a personal home path into a file
  meant to be committed. Caught by checking the file before commit; the placeholder was
  restored. (2) The first restore test "failed": the script started restoring as soon as
  `pg_isready` passed, but the PostGIS image restarts its server once after setup, which
  cut the restore off. Caught by keeping the container and reading `docker logs`
  (`fast shutdown request`, `oom=false`). Lesson: read the logs before assuming the data
  is bad; for a fresh container, wait for `init process complete`.

- **2026-12-07, mobile navigation.** For the first mobile pass, Claude fixed the phone nav
  by letting its links wrap onto two lines: the smallest change that stopped the overflow.
  It never asked what a phone header should look like, so it didn't offer the standard
  options (a menu button, a bottom tab bar), as it had done for the map's zoom. María
  caught it reviewing the result: 81px of header on screen at all times, 27px links.
  Lesson: for a layout change, present the usual patterns as options before picking the
  minimal fix.

- **2026-12-07, loading states.** The Historial and Precisión pages were written with
  `toSignal` and an `if null, show "Cargando..."` template, which has no error branch: a
  request that failed or hung left the page loading forever. The episode map had the same
  gap (no message until its data arrived, nothing if it never did). María caught it
  while testing: the map showed no legend, and going back left Historial on
  "Cargando episodios...". Lesson: every request on a page needs its three states (loading, error, data) from the
  start, and a time limit.
  Pushing the fix then broke CI: the new component tests import the services, which import
  the generated `environment.ts`, and CI only generated it for the build. Claude ran the
  tests locally, where the file already existed. Caught by the red check on the PR; fixed
  with a `pretest` step. Lesson: run the suite the way CI does, from a clean checkout.

- **2026-12-07, island map cards.** (1) The card mockups said the islands used "the same
  colours as the home map". They use the episode map's scale, which the home map does not
  share. Claude wrote the claim without opening the code and caught it while building the
  cards, after María had picked that design. Lesson: check a claim about existing code
  before putting it in a mockup. (2) To check the new per-island peaks, Claude re-ran
  episode detection on María's local database without asking first. Detection replaced
  every episode, so the local episode IDs changed, and it added 18 episodes from 2026 out
  of `up_to_date` data, saved as `confirmed`. That showed a real bug (provisional data
  should be saved as `provisional`), but it changed her data without her OK. Lesson: ask
  before running a command that rewrites a table, even locally.

- **2026-12-07, Sentry deploy.** Claude's deploy steps for #21 told María to `git pull` on
  the droplet. The droplet has no git: repo files reach it by hand, with `scp`, and María
  had already said so. She caught it when the step didn't apply. Only one file needed to
  go (`docker-compose.prod.yml`); the backend code travels in the image. Lesson: before
  writing deploy steps, list which non-image files changed and say how each one gets to
  the server.

- **2026-12-04, Sentry.** (1) Claude ran `uv add` and `npm install` in the shared
  checkout while María had switched it to another branch, so the Sentry dependencies
  landed on `feature/mobile-layout`. Caught by `git status` showing unexpected staged
  files after her merge. Fixed by moving the work to its own `git worktree`. Lesson: when
  two people (or a person and an agent) work at once, each gets their own worktree.
  (2) The first privacy probe wrote fake secrets as string literals and found them in the
  event, but through the source lines Sentry sends around each frame, not through the
  variables under test. Caught by reading where in the event each match sat. Rewritten
  with random values read from the environment, the probe then found a real leak: a
  password inside a connection string survives Sentry's variable denylist. Lesson: a
  privacy test must make the secret reachable only through the path it is testing.
  (3) Claude committed the backend setup without an `environment`. The Python SDK's
  default is `production`, so every laptop run would have been reported as production.
  Caught while choosing the frontend's environment (from Netlify's `CONTEXT`), before any
  test error was sent; fixed with a `development` default in the next commit.
