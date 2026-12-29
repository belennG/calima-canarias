import {
  AfterViewInit,
  Component,
  CUSTOM_ELEMENTS_SCHEMA,
  ElementRef,
  OnDestroy,
  computed,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import { rxResource } from '@angular/core/rxjs-interop';
import { ActivatedRoute } from '@angular/router';
import EsriMap from '@arcgis/core/Map.js';
import Basemap from '@arcgis/core/Basemap.js';
import MapView from '@arcgis/core/views/MapView.js';
import TileLayer from '@arcgis/core/layers/TileLayer.js';
import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer.js';
import type GeoJSONLayerView from '@arcgis/core/views/layers/GeoJSONLayerView.js';
import SimpleRenderer from '@arcgis/core/renderers/SimpleRenderer.js';
import SimpleMarkerSymbol from '@arcgis/core/symbols/SimpleMarkerSymbol.js';
import ColorVariable from '@arcgis/core/renderers/visualVariables/ColorVariable.js';
import TimeInterval from '@arcgis/core/time/TimeInterval.js';
import TimeExtent from '@arcgis/core/time/TimeExtent.js';
import esriConfig from '@arcgis/core/config.js';
import { isAbortError } from '@arcgis/core/core/promiseUtils.js';
import '@arcgis/map-components/components/arcgis-time-bar';
import '@arcgis/map-components/components/arcgis-legend';
import { ARCGIS_API_KEY } from '../../environment';
import { API_BASE_URL } from '../../config';
import { EPISODE_PM10_COLOR_STOPS } from '../pm10-color-scale';
import { EpisodesService } from '../episodes.service';
import { episodeSummary } from '../episode-format';

// <arcgis-time-bar> and <arcgis-legend> are custom elements, not Angular components, so
// TypeScript does not know their properties. This is just the part of their real API
// that we use here.
interface ArcgisTimeBarElement extends HTMLElement {
  view: MapView | undefined;
  fullTimeExtent: TimeExtent | undefined;
  stops: { interval: TimeInterval } | undefined;
  timeExtent: TimeExtent | undefined;
  componentOnReady(): Promise<unknown>;
}

interface ArcgisLegendElement extends HTMLElement {
  view: MapView | undefined;
}

// Close enough to see one island whole, not a single street.
const MAX_EPISODE_ZOOM = 9;

@Component({
  selector: 'app-episode-detail',
  imports: [],
  // <arcgis-time-bar> is a web component Angular's template compiler does not recognize.
  schemas: [CUSTOM_ELEMENTS_SCHEMA],
  templateUrl: './episode-detail.html',
  styleUrl: './episode-detail.scss',
})
export class EpisodeDetail implements AfterViewInit, OnDestroy {
  private readonly route = inject(ActivatedRoute);
  private readonly mapContainer = viewChild.required<ElementRef<HTMLDivElement>>('mapContainer');
  private readonly timeBarRef = viewChild.required<ElementRef<ArcgisTimeBarElement>>('timeBar');
  private readonly legendRef = viewChild.required<ElementRef<ArcgisLegendElement>>('legend');
  private view?: MapView;

  protected readonly episodeId = this.route.snapshot.paramMap.get('id');

  // The header (dates, islands, peak) comes from the same episode list Historial loads:
  // the API has no single-episode endpoint. If that request fails, the header falls back
  // to a plain title; the map below has its own loading and error states.
  private readonly episodesService = inject(EpisodesService);
  private readonly episodes = rxResource({ stream: () => this.episodesService.getEpisodes() });
  protected readonly summary = computed(() => {
    const episode = this.episodes.value()?.episodes.find((candidate) => String(candidate.id) === this.episodeId);
    return episode ? episodeSummary(episode) : null;
  });

  // The legend and the time bar can only be set up once the measurements have loaded
  // (~2 s on production). Until then the page says so, and if they never load it says
  // that too, instead of showing a bare map.
  protected readonly mapLoading = signal(true);
  protected readonly mapLoadError = signal(false);

  ngAfterViewInit(): void {
    esriConfig.apiKey = ARCGIS_API_KEY;
    void this.showMap();
  }

  protected retry(): void {
    this.view?.destroy();
    this.mapLoadError.set(false);
    this.mapLoading.set(true);
    void this.showMap();
  }

  // Opens the map on the episode's own stations: an episode only in La Gomera would
  // otherwise start off-screen on a phone. Capped, so two stations side by side still
  // show the island around them.
  private async fitToStations(layer: GeoJSONLayer): Promise<void> {
    const view = this.view;
    if (!view || !layer.fullExtent) {
      return;
    }
    try {
      await view.goTo(layer.fullExtent.clone().expand(1.5), { animate: false });
      if (view.zoom > MAX_EPISODE_ZOOM) {
        await view.goTo({ center: view.center, zoom: MAX_EPISODE_ZOOM }, { animate: false });
      }
    } catch (error) {
      if (isAbortError(error)) {
        return;
      }
      throw error;
    }
  }

  private async showMap(): Promise<void> {
    const measurementsLayer = new GeoJSONLayer({
      url: `${API_BASE_URL}/api/v1/episodes/${this.episodeId}/measurements`,
      title: $localize`PM10 medio diario (µg/m³)`,
      timeInfo: {
        startField: 'day',
        interval: new TimeInterval({ value: 1, unit: 'days' }),
      },
      renderer: new SimpleRenderer({
        symbol: new SimpleMarkerSymbol({ size: 10, outline: { color: 'white', width: 0.5 } }),
        visualVariables: [
          new ColorVariable({
            field: 'value',
            // Without a title the legend falls back to the field name, "value".
            legendOptions: { title: $localize`Media diaria por estación` },
            // PM10 in µg/m³: clear air, the EU daily limit, and two levels of extreme episode.
            // Shared with the Historial cards (pm10-color-scale.ts).
            stops: EPISODE_PM10_COLOR_STOPS.map((stop) => ({ ...stop })),
          }),
        ],
      }),
    });

    // Classic raster tiles (images), not a named vector basemap - minified production
    // builds break @arcgis/core's vector-tile worker loading (see docs/decisions.md).
    const basemapLayer = new TileLayer({
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer',
    });

    const map = new EsriMap({
      basemap: new Basemap({ baseLayers: [basemapLayer] }),
      layers: [measurementsLayer],
    });

    this.view = new MapView({
      container: this.mapContainer().nativeElement,
      map,
      center: [-15.5, 28.3], // lon, lat — centro aprox. de Canarias
      zoom: 8,
      // Each measurement's `day` is a calendar date, read as midnight UTC. The time bar
      // steps and filters by whole days in the view's time zone, so it must be UTC too:
      // in the browser's own zone (Canary summer time is UTC+1), a day would start an hour
      // before its measurements and the map would show none.
      timeZone: 'UTC',
    });

    let layerView: GeoJSONLayerView;
    let fullTimeExtent: TimeExtent;
    try {
      await measurementsLayer.load();
      layerView = await this.view.whenLayerView(measurementsLayer);
      // null when the episode has no measurements: treated as a failed load below.
      fullTimeExtent = measurementsLayer.timeInfo!.fullTimeExtent!.expandTo('days', 'UTC');
    } catch (error) {
      // Leaving the page destroys the view, which aborts whatever it was still loading.
      // That is the expected way out, not a failure to report.
      if (isAbortError(error)) {
        return;
      }
      this.mapLoading.set(false);
      this.mapLoadError.set(true);
      return;
    }
    this.mapLoading.set(false);
    await this.fitToStations(measurementsLayer);

    const legend = this.legendRef().nativeElement;
    legend.view = this.view;

    const timeBar = this.timeBarRef().nativeElement;
    await timeBar.componentOnReady();
    timeBar.view = this.view;
    timeBar.fullTimeExtent = fullTimeExtent;
    timeBar.stops = { interval: new TimeInterval({ value: 1, unit: 'days' }) };
    timeBar.timeExtent = new TimeExtent({ start: fullTimeExtent.start, end: fullTimeExtent.start });

    // The Time Bar only tracks its own timeExtent - it does not filter the map by itself.
    // We apply the current day's extent to the layer view ourselves on every change, dimming
    // (instead of hiding) the days outside of it so the episode's full path stays visible.
    timeBar.addEventListener('arcgisPropertyChange', (event: Event) => {
      const changedProperty = (event as CustomEvent<{ name: string }>).detail.name;
      if (changedProperty === 'timeExtent') {
        layerView.featureEffect = {
          filter: { timeExtent: timeBar.timeExtent },
          excludedEffect: 'grayscale(100%) opacity(10%)',
        };
      }
    });
  }

  ngOnDestroy(): void {
    this.view?.destroy(); // limpieza obligatoria: si no, queda la vista viva en memoria
  }
}
