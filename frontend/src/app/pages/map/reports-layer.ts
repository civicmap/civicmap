import Graphic from '@arcgis/core/Graphic';
import Point from '@arcgis/core/geometry/Point';
import FeatureLayer from '@arcgis/core/layers/FeatureLayer';
import SimpleRenderer from '@arcgis/core/renderers/SimpleRenderer';
import SimpleMarkerSymbol from '@arcgis/core/symbols/SimpleMarkerSymbol';
import { PublicReport } from '../../core/report.model';

/** Strat local cu raportările primite de la backend (view-ul din ArcGIS este privat). */
export function createReportsLayer(reports: readonly PublicReport[]): FeatureLayer {
  return new FeatureLayer({
    title: 'Raportări publice',
    outFields: ['*'],
    geometryType: 'point',
    spatialReference: { wkid: 4326 },
    objectIdField: 'OBJECTID',
    fields: [
      { name: 'OBJECTID', type: 'oid' },
      { name: 'id', type: 'string' },
      { name: 'category', type: 'string' },
      { name: 'status', type: 'string' },
      { name: 'description', type: 'string', length: 1000 },
      { name: 'created_at', type: 'date' },
    ],
    source: reports.map(
      ({ longitude, latitude, ...attributes }, index) =>
        new Graphic({
          geometry: new Point({ longitude, latitude }),
          attributes: { OBJECTID: index + 1, ...attributes },
        }),
    ),
    renderer: new SimpleRenderer({
      symbol: new SimpleMarkerSymbol({
        color: '#d32f2f',
        size: 12,
        outline: { color: '#ffffff', width: 1.5 },
      }),
    }),
  });
}
