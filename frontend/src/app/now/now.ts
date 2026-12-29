import { AfterViewInit, Component, CUSTOM_ELEMENTS_SCHEMA, ElementRef, OnDestroy, signal, viewChild } from '@angular/core';
import EsriMap from '@arcgis/core/Map.js';
import Basemap from '@arcgis/core/Basemap.js';
import MapView from '@arcgis/core/views/MapView.js';
import TileLayer from '@arcgis/core/layers/TileLayer.js';
import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer.js';
import FeatureLayer from '@arcgis/core/layers/FeatureLayer.js';
import Graphic from '@arcgis/core/Graphic.js';
import Polygon from '@arcgis/core/geometry/Polygon.js';
import SimpleFillSymbol from '@arcgis/core/symbols/SimpleFillSymbol.js';
import SimpleRenderer from '@arcgis/core/renderers/SimpleRenderer.js';
import UniqueValueRenderer from '@arcgis/core/renderers/UniqueValueRenderer.js';
import SimpleMarkerSymbol from '@arcgis/core/symbols/SimpleMarkerSymbol.js';
import TextSymbol from '@arcgis/core/symbols/TextSymbol.js';
import ColorVariable from '@arcgis/core/renderers/visualVariables/ColorVariable.js';
import esriConfig from '@arcgis/core/config.js';
import '@arcgis/map-components/components/arcgis-legend';
import { ARCGIS_API_KEY } from '../environment';
import { API_BASE_URL } from '../config';
import { formatReadingTime, newestReadingIfOutdated } from './data-freshness';
import { naturalBreaksThresholds } from './natural-breaks';
import { HeroDrawing } from './hero-drawing';
import { CurrentStation, withPopupLabels } from './station-labels';

// Matches CAMS_GRID_DEGREES in backend/src/calima_api/verification/metrics.py - CAMS's
// own grid spacing, not something this project chose, so it's fine for both sides to
// hardcode it rather than share it across the Python/TypeScript boundary.
const CAMS_GRID_DEGREES = 0.4;

interface CellMetric {
  cell_latitude: number;
  cell_longitude: number;
  station_codes: string[];
  lead_time_hours: number;
  pod: number | null;
  far: number | null;
  n: number;
}

// <arcgis-legend> is a custom element, not an Angular component, so TypeScript does not
// know its properties. This is just the part of its real API that we use here.
interface ArcgisLegendElement extends HTMLElement {
  view: MapView | undefined;
}

@Component({
  selector: 'app-now',
  imports: [HeroDrawing],
  // <arcgis-legend> is a web component Angular's template compiler does not recognize.
  schemas: [CUSTOM_ELEMENTS_SCHEMA],
  templateUrl: './now.html',
  styleUrl: './now.scss',
})
export class Now implements AfterViewInit, OnDestroy {
  private readonly mapContainer = viewChild.required<ElementRef<HTMLDivElement>>('mapContainer');
  private readonly legendRef = viewChild.required<ElementRef<ArcgisLegendElement>>('legend');
  private view?: MapView;
  private stationsBlobUrl?: string;

  // The map div renders empty the instant the page loads - the basemap tiles, the
  // station data and the WebGL view all take a few real seconds (see docs/decisions.md),
  // and with no indicator that blank time reads as broken, not loading.
  protected readonly mapLoading = signal(true);
  protected readonly mapLoadError = signal(false);

  // When the newest reading of the whole network is too old to be current, its time as
  // shown in the notice above the map; null while the data is fresh.
  protected readonly outdatedSince = signal<string | null>(null);

  async ngAfterViewInit(): Promise<void> {
    esriConfig.apiKey = ARCGIS_API_KEY;

    try {
      // Fetched once and shared as a Blob URL between both layers below, since each
      // GeoJSONLayer does its own fetch otherwise.
      const stationsResponse = await fetch(`${API_BASE_URL}/api/v1/stations/current`);
      if (!stationsResponse.ok) {
        throw new Error(`GET /stations/current answered ${stationsResponse.status}`);
      }
      const stations: { features: CurrentStation[] } = await stationsResponse.json();
      const newestOutdated = newestReadingIfOutdated(
        stations.features.map((station) => station.properties.start_utc),
        new Date(),
      );
      this.outdatedSince.set(newestOutdated && formatReadingTime(newestOutdated));
      const labelledStations = { ...stations, features: stations.features.map(withPopupLabels) };
      this.stationsBlobUrl = URL.createObjectURL(
        new Blob([JSON.stringify(labelledStations)], { type: 'application/json' }),
      );
    } catch {
      this.mapLoading.set(false);
      this.mapLoadError.set(true);
      return;
    }

    // The grid is a bonus layer on top of the stations the page is really about - its own
    // try/catch, so a failure here never blocks the stations the page actually needs.
    let gridLayer: FeatureLayer | undefined;
    try {
      const cellsResponse = await fetch(`${API_BASE_URL}/api/v1/verification/by-cell`);
      const { metrics }: { metrics: CellMetric[] } = await cellsResponse.json();
      // 24h only, like the rest of the app's single-number views (docs/decisions.md) -
      // three lead times on one map would add noise, not clarity. Cells with no
      // exceedance day to check (pod null) don't currently occur in the 24h/all-years
      // view, but are skipped rather than drawn with a made-up value if one ever does.
      const half = CAMS_GRID_DEGREES / 2;
      const cells = metrics.filter((cell) => cell.lead_time_hours === 24 && cell.pod !== null);

      // Baja/Media/Alta boundaries computed from these cells' own values (Jenks natural
      // breaks, the standard GIS method for grouping continuous data into map color
      // classes - see docs/decisions.md), not fixed percentages: minimises how much
      // color difference is lost within a category, rather than splitting 0-100% into
      // even thirds, which would put most of today's cells in the same "Media" bucket.
      const [lowThreshold, highThreshold] = naturalBreaksThresholds(cells.map((cell) => cell.pod!));
      const accuracyCategory = (pod: number): string =>
        pod <= lowThreshold ? 'baja' : pod <= highThreshold ? 'media' : 'alta';

      const graphics = cells.map(
        (cell, index) =>
          new Graphic({
            geometry: new Polygon({
              rings: [
                [
                  [cell.cell_longitude - half, cell.cell_latitude - half],
                  [cell.cell_longitude + half, cell.cell_latitude - half],
                  [cell.cell_longitude + half, cell.cell_latitude + half],
                  [cell.cell_longitude - half, cell.cell_latitude + half],
                  [cell.cell_longitude - half, cell.cell_latitude - half],
                ],
              ],
              spatialReference: { wkid: 4326 },
            }),
            attributes: {
              objectId: index,
              stationCount: cell.station_codes.length,
              pod: cell.pod,
              podPercent: Math.round(cell.pod! * 100),
              n: cell.n,
              accuracyCategory: accuracyCategory(cell.pod!),
            },
          }),
      );

      const categorySymbol = (color: string): SimpleFillSymbol =>
        new SimpleFillSymbol({ color, outline: { color: 'white', width: 0.5 } });

      gridLayer = new FeatureLayer({
        source: graphics,
        objectIdField: 'objectId',
        geometryType: 'polygon',
        spatialReference: { wkid: 4326 },
        fields: [
          { name: 'objectId', type: 'oid' },
          { name: 'stationCount', type: 'integer' },
          { name: 'pod', type: 'double' },
          { name: 'podPercent', type: 'integer' },
          { name: 'n', type: 'integer' },
          { name: 'accuracyCategory', type: 'string' },
        ],
        title: $localize`Precisión de CAMS por celda (24h)`,
        opacity: 0.55,
        popupTemplate: {
          title: $localize`Celda CAMS (0.4° · ~44 km)`,
          content:
            $localize`:Keep {stationCount}:{stationCount} estación/es comparten este pronóstico` +
            '<br>' +
            $localize`:Keep {podPercent}:CAMS acertó el {podPercent}% de los días que superaron 50 µg/m³` +
            '<br><span style="font-size:0.85em;color:#666">' +
            $localize`:Keep {n}:{n} días comparados` +
            '</span>',
        },
        // Same cyan as the rest of the design system's accent color, not the PM10 scale
        // - this is about forecast accuracy, a different kind of data than a PM10
        // reading, and reusing that scale would blur the two together.
        renderer: new UniqueValueRenderer({
          field: 'accuracyCategory',
          uniqueValueInfos: [
            {
              value: 'baja',
              label: $localize`Baja precisión (≤${Math.round(lowThreshold * 100)}:percent:% de los días)`,
              symbol: categorySymbol('#C7E8ED'),
            },
            {
              value: 'media',
              label: $localize`Media precisión (${Math.round(lowThreshold * 100)}:low:–${Math.round(highThreshold * 100)}:high:% de los días)`,
              symbol: categorySymbol('#67C3CF'),
            },
            {
              value: 'alta',
              label: $localize`Alta precisión (>${Math.round(highThreshold * 100)}:percent:% de los días)`,
              symbol: categorySymbol('#0891B2'),
            },
          ],
        }),
      });
    } catch {
      // No grid this time - the stations below still work on their own.
    }

    // The reading's time and its dataset ("verified"/"up_to_date") are shown so a station
    // whose last reading is old or unverified is never mistaken for a live one - see
    // docs/decisions.md on the up-to-date feed and its gaps. The value is one hour's
    // reading, and the limits on the legend apply to a day's mean, so the popup says so.
    const popupTemplate = {
      title: $localize`:Keep {name}:Estación de medición {name}`,
      content:
        $localize`:Keep {start_utc_label}:Última medición: {start_utc_label} UTC` +
        '<br>' +
        $localize`:Keep {value} and {level_label}:Valor PM10: {value} µg/m³ ({level_label})` +
        '<br><span style="font-size:0.85em;color:#666">' +
        $localize`:Keep {dataset}:Dato {dataset}. Es el valor de una hora: los límites de la OMS (45) y la UE (50) se aplican a la media del día.` +
        '</span>',
    };

    // Two layers over the same Blob URL, split by `stale` (docs/decisions.md): a station
    // that has gone quiet for a while gets a fixed "!" mark instead of being colored by
    // its last (possibly years-old) reading, which would misrepresent it as current.
    const currentLayer = new GeoJSONLayer({
      url: this.stationsBlobUrl,
      definitionExpression: 'stale = 0',
      title: $localize`PM10, última lectura (µg/m³)`,
      popupTemplate,
      renderer: new SimpleRenderer({
        symbol: new SimpleMarkerSymbol({ size: 10, outline: { color: 'white', width: 0.5 } }),
        visualVariables: [
          new ColorVariable({
            field: 'value',
            // Without a title the legend falls back to the field name, "value".
            legendOptions: { title: $localize`Por estación` },
            // A different scale from episode detail's, on purpose (docs/decisions.md):
            // the median station-day since 2013 is ~19 µg/m³, and only 10 of 239
            // episodes ever reached 500+. Episode detail's 0/50/150/500 scale would
            // show nearly every station as the same color on a normal day. This one
            // resolves the 0-50 range, where almost every day actually falls, anchored
            // to the WHO/EU reference values already in the project (see CLAUDE.md).
            stops: [
              { value: 0, color: '#2E7D32', label: '0 µg/m³' },
              { value: 20, color: '#9E9D24', label: $localize`20 µg/m³ (mediana histórica)` },
              { value: 45, color: '#F9A825', label: $localize`45 µg/m³ (guía diaria OMS)` },
              { value: 50, color: '#D84315', label: $localize`50+ µg/m³ (límite diario UE)` },
            ],
          }),
        ],
      }),
    });

    const staleLayer = new GeoJSONLayer({
      url: this.stationsBlobUrl,
      definitionExpression: 'stale = 1',
      title: $localize`Sin datos recientes (+7 días)`,
      popupTemplate,
      // A hollow circle (same size as the colored dots, no fill) with the "!" as a
      // label centered on top of it - a marker symbol alone can't combine a shape with
      // a text glyph inside it, so the "!" is a second label class, not part of the
      // point symbol itself.
      renderer: new SimpleRenderer({
        symbol: new SimpleMarkerSymbol({
          style: 'circle',
          color: 'transparent',
          size: 10,
          outline: { color: '#B71C1C', width: 1.5 },
        }),
      }),
      // Only the "!" is labeled by default - the station name only shows up when a
      // station is selected/clicked (via the popup), not for every station at once.
      labelingInfo: [
        {
          labelExpressionInfo: { expression: "'!'" }, // Arcade string literal, not the character alone
          labelPlacement: 'center-center',
          symbol: new TextSymbol({
            color: '#B71C1C',
            font: { size: 8, weight: 'bold' },
          }),
        },
      ],
      labelsVisible: true,
    });

    // Classic raster tiles (images), not a named vector basemap - minified production
    // builds break @arcgis/core's vector-tile worker loading (see docs/decisions.md).
    const basemapLayer = new TileLayer({
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer',
    });

    // Grid first, stations on top - the point data needs to stay readable over the cell
    // fill colors, not the other way round.
    const map = new EsriMap({
      basemap: new Basemap({ baseLayers: [basemapLayer] }),
      layers: gridLayer ? [gridLayer, currentLayer, staleLayer] : [currentLayer, staleLayer],
    });

    this.view = new MapView({
      container: this.mapContainer().nativeElement,
      map,
      center: [-15.5, 28.3], // lon, lat — centro aprox. de Canarias
      zoom: 8,
    });

    // The legend stays where the template puts it, beside the map container, and
    // now.scss places it: over the map's bottom-right corner on wide screens, below the
    // map on phones, where it would otherwise cover most of the map. view.ui.add would
    // move the node inside the view, where CSS can no longer take it out of the map.
    const legend = this.legendRef().nativeElement;
    legend.view = this.view;

    try {
      await this.view.when(); // resolves once the view can actually draw, not just once it exists
      this.mapLoading.set(false);
    } catch {
      this.mapLoading.set(false);
      this.mapLoadError.set(true);
    }
  }

  ngOnDestroy(): void {
    this.view?.destroy(); // limpieza obligatoria: si no, queda la vista viva en memoria
    if (this.stationsBlobUrl) {
      URL.revokeObjectURL(this.stationsBlobUrl);
    }
  }
}
