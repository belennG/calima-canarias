import { Routes } from '@angular/router';
import { HOME_TITLE, pageTitle } from './page-title';

// Each page loads its own chunk on first visit, so the map code (ArcGIS) is not part of
// the initial bundle every page has to download.
export const routes: Routes = [
  {
    path: '',
    loadComponent: () => import('./now/now').then((module) => module.Now),
    title: HOME_TITLE,
  },
  {
    path: 'historial',
    loadComponent: () => import('./episodes/episodes-list').then((module) => module.EpisodesList),
    title: pageTitle($localize`Historial`),
  },
  {
    path: 'episodio/:id',
    loadComponent: () =>
      import('./episodes/episode-detail/episode-detail').then((module) => module.EpisodeDetail),
    title: pageTitle($localize`Episodio de calima`),
  },
  {
    path: 'precision-pronostico',
    loadComponent: () =>
      import('./forecast-accuracy/forecast-accuracy').then((module) => module.ForecastAccuracy),
    title: pageTitle($localize`Precisión del pronóstico`),
  },
  {
    path: 'metodologia',
    loadComponent: () => import('./methodology/methodology').then((module) => module.Methodology),
    title: pageTitle($localize`Metodología`),
  },
];
