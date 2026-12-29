import { formatReadingTime } from './data-freshness';

/** The part of a station in GET /stations/current this page reads; the map reads the rest. */
export interface CurrentStation {
  properties: { start_utc: string; level: string };
}

// The API names the level in Spanish (pm10_level in backend/.../routers/stations.py, the
// one place that decides it); here it is only put into the page's language.
const LEVEL_LABELS: Readonly<Record<string, string>> = {
  bajo: $localize`:PM10 level:bajo`,
  moderado: $localize`:PM10 level:moderado`,
  elevado: $localize`:PM10 level:elevado`,
  alto: $localize`:PM10 level:alto`,
};

/** The station plus the texts its popup shows, written in the page's language. */
export function withPopupLabels<Station extends CurrentStation>(station: Station) {
  const { start_utc: startUtc, level } = station.properties;
  return {
    ...station,
    properties: {
      ...station.properties,
      start_utc_label: formatReadingTime(startUtc),
      level_label: LEVEL_LABELS[level] ?? level,
    },
  };
}
