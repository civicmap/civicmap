// Contractul de date cu backend-ul. Codurile sunt cele din backend/feature_layer/schema.py.

export const REPORT_STATUSES = {
  NOUA: 'Nouă',
  VALIDATA: 'Validată',
  RESPINSA: 'Respinsă',
  IN_LUCRU: 'În lucru',
  REZOLVATA: 'Rezolvată',
} as const;

export const REPORT_CATEGORIES = {
  GROAPA: 'Groapă în asfalt',
  ILUMINAT: 'Iluminat public defect',
  TROTUAR: 'Trotuar deteriorat',
  DESEURI: 'Acumulare de deșeuri',
  ALTELE: 'Altele',
} as const;

export type ReportStatus = keyof typeof REPORT_STATUSES;
export type ReportCategory = keyof typeof REPORT_CATEGORIES;

// O raportare din `GET /api/reports`: doar VALIDATA, IN_LUCRU sau REZOLVATA, fără `user_id`.
export interface PublicReport {
  id: string;
  category: ReportCategory;
  status: ReportStatus;
  description: string;
  created_at: number; // milisecunde UTC
  longitude: number;
  latitude: number;
}
