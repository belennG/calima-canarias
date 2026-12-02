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
