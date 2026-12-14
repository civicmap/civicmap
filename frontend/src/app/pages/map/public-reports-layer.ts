import Graphic from '@arcgis/core/Graphic';
import Point from '@arcgis/core/geometry/Point';
import FeatureLayer from '@arcgis/core/layers/FeatureLayer';
import SimpleRenderer from '@arcgis/core/renderers/SimpleRenderer';
import SimpleMarkerSymbol from '@arcgis/core/symbols/SimpleMarkerSymbol';
import { MOCK_REPORTS } from '../../core/mock-reports';
import { PUBLIC_STATUSES } from '../../core/report.model';

const title = 'Raportări publice';
const outFields = ['category', 'status', 'description', 'created_at'];

function createRenderer() {
  return new SimpleRenderer({
    symbol: new SimpleMarkerSymbol({
      color: '#d32f2f',
      size: 12,
      outline: { color: '#ffffff', width: 1.5 },
    }),
  });
}

/** Stratul real dacă există un URL, altfel un strat local cu date de test. */
export function createPublicReportsLayer(url: string): FeatureLayer {
  if (url) {
    return new FeatureLayer({
      url,
      title,
      outFields,
      renderer: createRenderer(),
      // Plasă de siguranță; filtrarea reală trebuie făcută în view-ul public.
      definitionExpression: `status IN (${PUBLIC_STATUSES.map((s) => `'${s}'`).join(', ')})`,
    });
  }

  return new FeatureLayer({
    title: `${title} (date de test)`,
    outFields,
    renderer: createRenderer(),
    geometryType: 'point',
    spatialReference: { wkid: 4326 },
    objectIdField: 'OBJECTID',
    fields: [
      { name: 'OBJECTID', type: 'oid' },
      { name: 'category', type: 'string' },
      { name: 'status', type: 'string' },
      { name: 'description', type: 'string' },
      { name: 'created_at', type: 'date' },
    ],
    source: MOCK_REPORTS.map(
      ({ longitude, latitude, ...attributes }, index) =>
        new Graphic({
          geometry: new Point({ longitude, latitude }),
          attributes: { OBJECTID: index + 1, ...attributes },
        }),
    ),
  });
}
