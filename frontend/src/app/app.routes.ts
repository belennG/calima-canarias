import { Routes } from '@angular/router';
import { StationsList } from './stations/stations-list';
import { Map } from './map/map';
import { EpisodesList } from './episodes/episodes-list';

export const routes: Routes = [
  { path: '', component: StationsList },
  { path: 'map', component: Map },
  { path: 'historial', component: EpisodesList },
];
