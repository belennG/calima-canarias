import { Episode } from './episode.model';
import { formatNumber } from './episode-format';

const MILLISECONDS_PER_DAY = 86_400_000;

/** One year of the Historial chart, built from the episode list. */
export interface CalimaYear {
  year: string;
  /** Calendar days of this year on which at least one island was in an episode. */
  days: number;
  /** Episodes that start this year: the same ones the year filter lists. */
  episodes: number;
  /** Highest peak among those episodes (µg/m³), or null when none starts this year. */
  peak: number | null;
  /** Whether any of this year's days comes from an episode built on unvalidated data. */
  provisional: boolean;
}

// Every day from start to end, both included, as 'YYYY-MM-DD'. Date.parse reads a
// date-only string as UTC midnight and toISOString writes UTC, so the visitor's time zone
// never moves a day.
function episodeDays(startDate: string, endDate: string): string[] {
  const days: string[] = [];
  const end = Date.parse(endDate);
  for (let time = Date.parse(startDate); time <= end; time += MILLISECONDS_PER_DAY) {
    days.push(new Date(time).toISOString().slice(0, 10));
  }
  return days;
}

/**
 * Calima days, episodes and peak per year, oldest first, with no gaps between the first
 * and the last year.
 *
 * A day counts once however many episodes cover it (two islands can be in separate
 * episodes on the same day), and in its own year: an episode from 30 Dec to 2 Jan adds two
 * days to each year. The episode itself, and its peak, count in the year it starts.
 */
export function calimaYears(episodes: readonly Episode[]): CalimaYear[] {
  const daysByYear = new Map<string, Set<string>>();
  const provisionalYears = new Set<string>();
  const startsByYear = new Map<string, Episode[]>();

  for (const episode of episodes) {
    const provisional = episode.data_status === 'provisional';
    for (const day of episodeDays(episode.start_date, episode.end_date)) {
      const year = day.slice(0, 4);
      const days = daysByYear.get(year) ?? new Set<string>();
      days.add(day);
      daysByYear.set(year, days);
      if (provisional) {
        provisionalYears.add(year);
      }
    }
    const startYear = episode.start_date.slice(0, 4);
    startsByYear.set(startYear, [...(startsByYear.get(startYear) ?? []), episode]);
  }

  const years = [...daysByYear.keys()].map(Number);
  if (years.length === 0) {
    return [];
  }

  const result: CalimaYear[] = [];
  for (let yearNumber = Math.min(...years); yearNumber <= Math.max(...years); yearNumber++) {
    const year = String(yearNumber);
    const starts = startsByYear.get(year) ?? [];
    result.push({
      year,
      days: daysByYear.get(year)?.size ?? 0,
      episodes: starts.length,
      peak: starts.length === 0 ? null : Math.max(...starts.map((episode) => episode.peak_value)),
      provisional: provisionalYears.has(year),
    });
  }
  return result;
}

/** ["72 días con calima", "22 episodios", "pico 1049 µg/m³"], plus a note when provisional. */
export function yearFacts(year: CalimaYear): string[] {
  const facts = [
    year.days === 1 ? $localize`1 día con calima` : $localize`${year.days}:days: días con calima`,
    year.episodes === 1 ? $localize`1 episodio` : $localize`${year.episodes}:episodes: episodios`,
  ];
  if (year.peak !== null) {
    facts.push($localize`pico ${formatNumber(Math.round(year.peak))}:peak: µg/m³`);
  }
  if (year.provisional) {
    facts.push($localize`datos provisionales`);
  }
  return facts;
}
