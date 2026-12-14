import { Component, CUSTOM_ELEMENTS_SCHEMA, signal } from '@angular/core';

import '@arcgis/map-components/components/arcgis-map';
import '@arcgis/map-components/components/arcgis-zoom';
import EsriMap from '@arcgis/core/Map';

import { environment } from '../../../environments/environment';
import { createPublicReportsLayer } from './public-reports-layer';

@Component({
  selector: 'app-map',
  templateUrl: './map.component.html',
  styleUrl: './map.component.scss',
  schemas: [CUSTOM_ELEMENTS_SCHEMA], // pentru elementele <arcgis-*>
})
export class MapComponent {
  protected readonly center = [26.1025, 44.4268]; // București
  protected readonly zoom = 12;
  protected readonly usesMockData = !environment.publicReportsLayerUrl;
  protected readonly layerFailed = signal(false);

  private readonly reportsLayer = createPublicReportsLayer(environment.publicReportsLayerUrl);

  // Basemap-ul OpenStreetMap nu are nevoie de cheie ArcGIS.
  protected readonly map = new EsriMap({ basemap: 'osm', layers: [this.reportsLayer] });

  constructor() {
    this.reportsLayer.load().catch((error: unknown) => {
      console.error('Stratul cu raportări nu s-a încărcat:', error);
      this.layerFailed.set(true);
    });
  }
}
