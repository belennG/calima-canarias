import { ISLAND_NAMES, ISLANDS_WEST_TO_EAST, formatNumber } from '../episode-format';
import { EPISODE_PM10_COLOR_STOPS, pm10Color } from '../pm10-color-scale';
import { ISLAND_OUTLINES } from './island-outlines';

export interface IslandShape {
  island: string;
  path: string;
  fill: string;
  affected: boolean;
  title: string;
}

// An island the episode reached but with no stored peak (a row saved before peaks were
// stored per island) still went over the EU limit, by the definition of an episode.
const LIMIT_COLOR = pm10Color(EPISODE_PM10_COLOR_STOPS[1].value);
export const UNAFFECTED_FILL = '#e2e8f0';

/** One shape per island, west to east, coloured by that island's peak in this episode. */
export function islandShapes(islands: readonly string[], islandPeaks: Readonly<Record<string, number>>): IslandShape[] {
  return ISLANDS_WEST_TO_EAST.map((island) => {
    const name = ISLAND_NAMES[island];
    const peak = islandPeaks[island];
    const affected = islands.includes(island);
    let fill = UNAFFECTED_FILL;
    let title = $localize`${name}:island:: sin episodio`;
    if (affected && peak !== undefined) {
      fill = pm10Color(peak);
      title = $localize`${name}:island:: pico de ${formatNumber(peak)}:peak: µg/m³`;
    } else if (affected) {
      fill = LIMIT_COLOR;
      title = $localize`${name}:island:: por encima del límite de la UE`;
    }
    return { island, path: ISLAND_OUTLINES[island], fill, affected, title };
  });
}

/** The map in words, for screen readers: the islands reached, highest peak first. */
export function describeIslandMap(islands: readonly string[], islandPeaks: Readonly<Record<string, number>>): string {
  const reached = ISLANDS_WEST_TO_EAST.filter((island) => islands.includes(island)).sort(
    (a, b) => (islandPeaks[b] ?? 0) - (islandPeaks[a] ?? 0),
  );
  const parts = reached.map((island) =>
    islandPeaks[island] === undefined
      ? ISLAND_NAMES[island]
      : `${ISLAND_NAMES[island]} ${formatNumber(islandPeaks[island])} µg/m³`,
  );
  const intro = reached.length === 1 ? $localize`Isla con calima` : $localize`Islas con calima`;
  return `${intro}: ${parts.join(', ')}.`;
}
