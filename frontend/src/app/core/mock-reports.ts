import { PublicReportAttributes } from './report.model';

export interface MockReport extends PublicReportAttributes {
  longitude: number;
  latitude: number;
}

// Raportări inventate, folosite până când există view-ul public (T28).
export const MOCK_REPORTS: readonly MockReport[] = [
  {
    category: 'GROAPA',
    status: 'VALIDATA',
    description: 'Groapă adâncă pe banda din dreapta.',
    created_at: Date.UTC(2026, 11, 1),
    longitude: 26.0496,
    latitude: 44.4386,
  },
  {
    category: 'ILUMINAT',
    status: 'IN_LUCRU',
    description: 'Trei stâlpi de iluminat nu funcționează.',
    created_at: Date.UTC(2026, 11, 3),
    longitude: 26.0864,
    latitude: 44.4355,
  },
  {
    category: 'TROTUAR',
    status: 'REZOLVATA',
    description: 'Dale lipsă pe trotuar.',
    created_at: Date.UTC(2026, 10, 20),
    longitude: 26.1025,
    latitude: 44.4268,
  },
  {
    category: 'DESEURI',
    status: 'VALIDATA',
    description: 'Saci de gunoi abandonați lângă parc.',
    created_at: Date.UTC(2026, 11, 8),
    longitude: 26.1205,
    latitude: 44.4145,
  },
  {
    category: 'ALTELE',
    status: 'IN_LUCRU',
    description: 'Indicator rutier căzut.',
    created_at: Date.UTC(2026, 11, 10),
    longitude: 26.0789,
    latitude: 44.4521,
  },
];
