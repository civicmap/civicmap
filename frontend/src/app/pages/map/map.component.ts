import { Component, CUSTOM_ELEMENTS_SCHEMA, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';

import '@arcgis/map-components/components/arcgis-map';
import '@arcgis/map-components/components/arcgis-zoom';
import EsriMap from '@arcgis/core/Map';

import { ReportsService } from '../../core/reports.service';
import { createReportsLayer } from './reports-layer';

@Component({
  selector: 'app-map',
  templateUrl: './map.component.html',
  styleUrl: './map.component.scss',
  schemas: [CUSTOM_ELEMENTS_SCHEMA], // pentru elementele <arcgis-*>
})
export class MapComponent {
  protected readonly center = [26.1025, 44.4268]; // București
  protected readonly zoom = 12;
  protected readonly loadFailed = signal(false);

  // Basemap-ul OpenStreetMap nu are nevoie de cheie ArcGIS.
  protected readonly map = new EsriMap({ basemap: 'osm' });

  constructor() {
    inject(ReportsService)
      .getPublicReports()
      .pipe(takeUntilDestroyed())
      .subscribe({
        next: (reports) => this.map.add(createReportsLayer(reports)),
        error: (error: unknown) => {
          console.error('Raportările nu s-au încărcat:', error);
          this.loadFailed.set(true);
        },
      });
  }
}
