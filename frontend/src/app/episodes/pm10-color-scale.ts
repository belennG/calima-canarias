// The episode map's PM10 colour scale, shared with the Historial cards: a card colours its
// islands exactly as the map does after "Ver en el mapa".

export interface Pm10ColorStop {
  value: number;
  color: string;
  label: string;
}

export const EPISODE_PM10_COLOR_STOPS: readonly Pm10ColorStop[] = [
  { value: 0, color: '#FFF3B0', label: '0 µg/m³' },
  { value: 50, color: '#FB8C00', label: $localize`50 µg/m³ (límite diario UE)` },
  { value: 150, color: '#B71C1C', label: '150 µg/m³' },
  { value: 500, color: '#4A148C', label: '500+ µg/m³' },
];

function toRgb(hexColor: string): [number, number, number] {
  return [1, 3, 5].map((start) => parseInt(hexColor.slice(start, start + 2), 16)) as [number, number, number];
}

function toHex(rgb: number[]): string {
  return `#${rgb.map((channel) => Math.round(channel).toString(16).padStart(2, '0')).join('')}`;
}

/**
 * The colour for a PM10 value: blended in a straight line between the two stops around it
 * (as ArcGIS's ColorVariable does on the map), and the end colours beyond the first and
 * last stops.
 */
export function pm10Color(value: number, stops: readonly Pm10ColorStop[] = EPISODE_PM10_COLOR_STOPS): string {
  if (value <= stops[0].value) {
    return toHex(toRgb(stops[0].color));
  }
  for (let index = 1; index < stops.length; index++) {
    const lower = stops[index - 1];
    const upper = stops[index];
    if (value <= upper.value) {
      const fraction = (value - lower.value) / (upper.value - lower.value);
      const lowerRgb = toRgb(lower.color);
      const upperRgb = toRgb(upper.color);
      return toHex(lowerRgb.map((channel, channelIndex) => channel + (upperRgb[channelIndex] - channel) * fraction));
    }
  }
  return toHex(toRgb(stops[stops.length - 1].color));
}
