// Tells whether the whole network has gone quiet, so the Now page can say its readings are
// old. A single quiet station is a different case: the API flags it (`stale`, 7 days).

/**
 * Age from which the newest reading is no longer current. The newest is normally 1-3 hours
 * old. Same limit as MAX_READING_AGE_HOURS in .github/workflows/uptime.yml, so the page
 * and the alert agree.
 */
export const MAX_READING_AGE_HOURS = 6;

const MILLISECONDS_PER_HOUR = 3_600_000;

/**
 * The newest of the readings' times if it is too old to be current, or null if the data is
 * fresh (or there are no readings to judge).
 *
 * `startTimes` are the API's `start_utc` values: UTC, but written without a time zone
 * ('2026-12-23T17:00:00').
 */
export function newestReadingIfOutdated(startTimes: readonly string[], now: Date): string | null {
  if (startTimes.length === 0) {
    return null;
  }
  // They all share one ISO format, so text order is time order.
  const newest = startTimes.reduce((latest, time) => (time > latest ? time : latest));
  // Without the "Z", the browser would read the time in the visitor's own time zone.
  const ageHours = (now.getTime() - Date.parse(`${newest}Z`)) / MILLISECONDS_PER_HOUR;
  return ageHours >= MAX_READING_AGE_HOURS ? newest : null;
}

/** "23/12/2026, 17:00", the format of the map's popups. Read as text, never through Date. */
export function formatReadingTime(startUtc: string): string {
  const [date, time] = startUtc.split('T');
  const [year, month, day] = date.split('-');
  return $localize`${day}:day:/${month}:month:/${year}:year:, ${time.slice(0, 5)}:time:`;
}
