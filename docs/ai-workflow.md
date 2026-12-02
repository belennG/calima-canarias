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
