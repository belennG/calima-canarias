import { Routes } from '@angular/router';
import { Now } from './now/now';
import { StationsList } from './stations/stations-list';
import { Map } from './map/map';
import { EpisodesList } from './episodes/episodes-list';
import { EpisodeDetail } from './episodes/episode-detail/episode-detail';
import { ForecastAccuracy } from './forecast-accuracy/forecast-accuracy';
import { Methodology } from './methodology/methodology';

export const routes: Routes = [
  { path: '', component: Now },
  { path: 'stations', component: StationsList },
  { path: 'map', component: Map },
  { path: 'historial', component: EpisodesList },
  { path: 'episodio/:id', component: EpisodeDetail },
  { path: 'precision-pronostico', component: ForecastAccuracy },
  { path: 'metodologia', component: Methodology },
];
