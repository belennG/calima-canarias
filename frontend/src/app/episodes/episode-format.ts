// Plain-language formatting for an episode card. Pure functions on the API's values, so
// each rule is tested on its own (episode-format.spec.ts).

import { LOCALE } from '../locale';
import { Episode } from './episode.model';

/** EU daily limit for PM10, the reference every episode is compared with (µg/m³). */
export const EU_DAILY_LIMIT = 50;

// West to east, the order the islands sit on a map, so lists read the same everywhere.
export const ISLANDS_WEST_TO_EAST = [
  'el_hierro',
  'la_palma',
  'la_gomera',
  'tenerife',
  'gran_canaria',
  'fuerteventura',
  'lanzarote',
];

export const ISLAND_NAMES: Record<string, string> = {
  el_hierro: 'El Hierro',
  la_palma: 'La Palma',
  la_gomera: 'La Gomera',
  tenerife: 'Tenerife',
  gran_canaria: 'Gran Canaria',
  fuerteventura: 'Fuerteventura',
  lanzarote: 'Lanzarote',
};

const MONTHS = [
  $localize`:Short month name:ene`,
  $localize`:Short month name:feb`,
  $localize`:Short month name:mar`,
  $localize`:Short month name:abr`,
  $localize`:Short month name:may`,
  $localize`:Short month name:jun`,
  $localize`:Short month name:jul`,
  $localize`:Short month name:ago`,
  $localize`:Short month name:sep`,
  $localize`:Short month name:oct`,
  $localize`:Short month name:nov`,
  $localize`:Short month name:dic`,
];

// Dates come as 'YYYY-MM-DD' and are read as text, never through Date, so the visitor's
// time zone can never move a day.
function dateParts(isoDate: string): { day: number; month: string; year: string } {
  return {
    day: Number(isoDate.slice(8, 10)),
    month: MONTHS[Number(isoDate.slice(5, 7)) - 1],
    year: isoDate.slice(0, 4),
  };
}

/** "8 sep 2025", "8–9 dic 2025", "28 jun – 1 jul 2025", "30 dic 2024 – 2 ene 2025". */
export function formatDateRange(startDate: string, endDate: string): string {
  const start = dateParts(startDate);
  const end = dateParts(endDate);
  if (startDate === endDate) {
    return $localize`${start.day}:day: ${start.month}:month: ${start.year}:year:`;
  }
  if (start.year !== end.year) {
    return $localize`${start.day}:startDay: ${start.month}:startMonth: ${start.year}:startYear: – ${end.day}:endDay: ${end.month}:endMonth: ${end.year}:endYear:`;
  }
  if (start.month !== end.month) {
    return $localize`${start.day}:startDay: ${start.month}:startMonth: – ${end.day}:endDay: ${end.month}:endMonth: ${end.year}:year:`;
  }
  return $localize`${start.day}:startDay:–${end.day}:endDay: ${end.month}:month: ${end.year}:year:`;
}

/** Days the episode lasted, counting both the first and the last day. */
export function durationInDays(startDate: string, endDate: string): number {
  const millisecondsPerDay = 86_400_000;
  return Math.round((Date.parse(endDate) - Date.parse(startDate)) / millisecondsPerDay) + 1;
}

export function formatDuration(startDate: string, endDate: string): string {
  const days = durationInDays(startDate, endDate);
  return days === 1 ? $localize`1 día` : $localize`${days}:days: días`;
}

/** A number the way the page's language writes it, with at most one decimal. */
export function formatNumber(value: number): string {
  return value.toLocaleString(LOCALE, { maximumFractionDigits: 1 });
}

/** "8,8× el límite diario de la UE", rounded to one decimal. */
export function formatTimesEuLimit(peakValue: number): string {
  const times = Math.round((peakValue / EU_DAILY_LIMIT) * 10) / 10;
  return $localize`${formatNumber(times)}:times:× el límite diario de la UE`;
}

/** "Las 7 islas", or the islands from west to east, joined with a middle dot. */
export function formatIslands(islands: string[]): string {
  const known = ISLANDS_WEST_TO_EAST.filter((island) => islands.includes(island));
  if (known.length === ISLANDS_WEST_TO_EAST.length) {
    return $localize`Las 7 islas`;
  }
  return known.map((island) => ISLAND_NAMES[island]).join(' · ');
}

/** "Gran Canaria": the island with the highest peak, or null when no peaks are known. */
export function formatPeakIsland(islandPeaks: Readonly<Record<string, number>>): string | null {
  const ranked = Object.entries(islandPeaks).sort(([, a], [, b]) => b - a);
  return ranked.length === 0 ? null : (ISLAND_NAMES[ranked[0][0]] ?? null);
}

/** What the episode page says above its map. */
export interface EpisodeSummary {
  dates: string;
  duration: string;
  islands: string;
  peak: string;
  provisional: boolean;
}

/** "1049 µg/m³ en Gran Canaria, 21× el límite diario de la UE", and the rest of the header. */
export function episodeSummary(episode: Episode): EpisodeSummary {
  const peakIsland = formatPeakIsland(episode.island_peaks ?? {});
  const peakPlace = peakIsland ? $localize` en ${peakIsland}:island:` : '';
  return {
    dates: formatDateRange(episode.start_date, episode.end_date),
    duration: formatDuration(episode.start_date, episode.end_date),
    islands: formatIslands(episode.islands),
    peak: `${formatNumber(episode.peak_value)} µg/m³${peakPlace}, ${formatTimesEuLimit(episode.peak_value)}`,
    provisional: episode.data_status === 'provisional',
  };
}
