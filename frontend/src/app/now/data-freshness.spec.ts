import { formatReadingTime, newestReadingIfOutdated } from './data-freshness';

describe('newestReadingIfOutdated', () => {
  const newest = '2026-12-23T17:00:00';

  it('returns null while the newest reading is recent', () => {
    expect(newestReadingIfOutdated([newest], new Date('2026-12-23T19:00:00Z'))).toBeNull();
  });

  it('starts at exactly 6 hours, like the uptime check', () => {
    expect(newestReadingIfOutdated([newest], new Date('2026-12-23T22:59:59Z'))).toBeNull();
    expect(newestReadingIfOutdated([newest], new Date('2026-12-23T23:00:00Z'))).toBe(newest);
  });

  it('returns the newest reading when every station is old, in any order', () => {
    const times = ['2026-12-23T16:00:00', newest, '2015-12-31T23:00:00'];

    expect(newestReadingIfOutdated(times, new Date('2026-12-27T09:00:00Z'))).toBe(newest);
  });

  it('returns null when one station is fresh, however old the others are', () => {
    const times = ['2015-12-31T23:00:00', '2026-12-27T08:00:00', newest];

    expect(newestReadingIfOutdated(times, new Date('2026-12-27T09:00:00Z'))).toBeNull();
  });

  it('returns null when there are no readings', () => {
    expect(newestReadingIfOutdated([], new Date('2026-12-27T09:00:00Z'))).toBeNull();
  });
});

describe('formatReadingTime', () => {
  it('writes the day first, without moving the hour to the local time zone', () => {
    expect(formatReadingTime('2026-12-23T17:00:00')).toBe('23/12/2026, 17:00');
  });
});
