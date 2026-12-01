import { AfterViewInit, Component, CUSTOM_ELEMENTS_SCHEMA, ElementRef, OnDestroy, signal, viewChild } from '@angular/core';
import EsriMap from '@arcgis/core/Map.js';
import Basemap from '@arcgis/core/Basemap.js';
import MapView from '@arcgis/core/views/MapView.js';
import TileLayer from '@arcgis/core/layers/TileLayer.js';
import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer.js';
import SimpleRenderer from '@arcgis/core/renderers/SimpleRenderer.js';
import SimpleMarkerSymbol from '@arcgis/core/symbols/SimpleMarkerSymbol.js';
import TextSymbol from '@arcgis/core/symbols/TextSymbol.js';
import ColorVariable from '@arcgis/core/renderers/visualVariables/ColorVariable.js';
import esriConfig from '@arcgis/core/config.js';
import '@arcgis/map-components/components/arcgis-legend';
import { ARCGIS_API_KEY } from '../environment';
import { API_BASE_URL } from '../config';

// <arcgis-legend> is a custom element, not an Angular component, so TypeScript does not
// know its properties. This is just the part of its real API that we use here.
interface ArcgisLegendElement extends HTMLElement {
  view: MapView | undefined;
}

@Component({
  selector: 'app-now',
  imports: [],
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

  async ngAfterViewInit(): Promise<void> {
    esriConfig.apiKey = ARCGIS_API_KEY;

    try {
      // Fetched once and shared as a Blob URL between both layers below, since each
      // GeoJSONLayer does its own fetch otherwise.
      const stationsResponse = await fetch(`${API_BASE_URL}/api/v1/stations/current`);
      const stationsBlob = await stationsResponse.blob();
      this.stationsBlobUrl = URL.createObjectURL(stationsBlob);
    } catch {
      this.mapLoading.set(false);
      this.mapLoadError.set(true);
      return;
    }

    // start_utc and dataset are shown as-is (ISO timestamp, "verified"/"up_to_date") so a
    // station whose last reading is old or unverified is never mistaken for a live one -
    // see docs/decisions.md on the up-to-date feed and its gaps.
    const popupTemplate = {
      title: 'Estación de medición {name}',
      content:
        'Última medición: {start_utc_label} UTC<br>' +
        'Valor PM10: {value} µg/m³ ({level})<br>' +
        '<span style="font-size:0.85em;color:#666">Dato {dataset}</span>',
    };

    // Two layers over the same Blob URL, split by `stale` (docs/decisions.md): a station
    // that has gone quiet for a while gets a fixed "!" mark instead of being colored by
    // its last (possibly years-old) reading, which would misrepresent it as current.
    const currentLayer = new GeoJSONLayer({
      url: this.stationsBlobUrl,
      definitionExpression: 'stale = 0',
      title: 'PM10, última lectura (µg/m³)',
      popupTemplate,
      renderer: new SimpleRenderer({
        symbol: new SimpleMarkerSymbol({ size: 10, outline: { color: 'white', width: 0.5 } }),
        visualVariables: [
          new ColorVariable({
            field: 'value',
            // A different scale from episode detail's, on purpose (docs/decisions.md):
            // the median station-day since 2013 is ~19 µg/m³, and only 10 of 239
            // episodes ever reached 500+. Episode detail's 0/50/150/500 scale would
            // show nearly every station as the same color on a normal day. This one
            // resolves the 0-50 range, where almost every day actually falls, anchored
            // to the WHO/EU reference values already in the project (see CLAUDE.md).
            stops: [
              { value: 0, color: '#2E7D32', label: '0 µg/m³' },
              { value: 20, color: '#9E9D24', label: '20 µg/m³ (mediana histórica)' },
              { value: 45, color: '#F9A825', label: '45 µg/m³ (guía diaria OMS)' },
              { value: 50, color: '#D84315', label: '50+ µg/m³ (límite diario UE)' },
            ],
          }),
        ],
      }),
    });

    const staleLayer = new GeoJSONLayer({
      url: this.stationsBlobUrl,
      definitionExpression: 'stale = 1',
      title: 'Sin datos recientes (+7 días)',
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

    const map = new EsriMap({
      basemap: new Basemap({ baseLayers: [basemapLayer] }),
      layers: [currentLayer, staleLayer],
    });

    this.view = new MapView({
      container: this.mapContainer().nativeElement,
      map,
      center: [-15.5, 28.3], // lon, lat — centro aprox. de Canarias
      zoom: 8,
    });

    // The legend lives inside the map view itself (view.ui.add relocates the DOM node
    // there), not in a flex row beside it, so the map can take the full page width.
    // MapView's own default Zoom widget renders there too, via the theme CSS import
    // in styles.scss.
    const legend = this.legendRef().nativeElement;
    legend.view = this.view;
    this.view.ui.add(legend, 'bottom-right');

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
