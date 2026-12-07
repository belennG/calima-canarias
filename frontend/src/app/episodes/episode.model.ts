export interface Episode {
  id: number;
  start_date: string;
  end_date: string;
  peak_value: number;
  peak_station_code: string;
  islands: string[];
  // Each island's own peak (µg/m³), keyed like `islands`. Empty for an episode saved
  // before peaks were stored per island.
  island_peaks: Record<string, number>;
  // "provisional" when the episode uses EEA readings that are not validated yet, so it
  // can still change. Missing from an API older than this field: read as confirmed.
  data_status?: 'provisional' | 'confirmed';
}

export interface EpisodeList {
  episodes: Episode[];
}
