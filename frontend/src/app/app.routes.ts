import { Routes } from '@angular/router';
import { Now } from './now/now';
import { EpisodesList } from './episodes/episodes-list';
import { EpisodeDetail } from './episodes/episode-detail/episode-detail';
import { ForecastAccuracy } from './forecast-accuracy/forecast-accuracy';
import { Methodology } from './methodology/methodology';
import { HOME_TITLE, pageTitle } from './page-title';

export const routes: Routes = [
  { path: '', component: Now, title: HOME_TITLE },
  { path: 'historial', component: EpisodesList, title: pageTitle('Historial') },
  { path: 'episodio/:id', component: EpisodeDetail, title: pageTitle('Episodio de calima') },
  { path: 'precision-pronostico', component: ForecastAccuracy, title: pageTitle('Precisión del pronóstico') },
  { path: 'metodologia', component: Methodology, title: pageTitle('Metodología') },
];
