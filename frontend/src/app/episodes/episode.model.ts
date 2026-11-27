export interface Episode {
  id: number;
  start_date: string;
  end_date: string;
  peak_value: number;
  peak_station_code: string;
  islands: string[];
}

export interface EpisodeList {
  episodes: Episode[];
}
