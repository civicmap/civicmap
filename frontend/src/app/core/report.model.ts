// Contractul de date cu Feature Layer-ul (T27) și view-ul public (T28).
// Codurile și numele câmpurilor trebuie să fie identice cu cele din ArcGIS.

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

// Singurele statusuri care apar pe harta publică.
export const PUBLIC_STATUSES: readonly ReportStatus[] = ['VALIDATA', 'IN_LUCRU', 'REZOLVATA'];

// Câmpurile view-ului public. `user_id` nu trebuie să apară aici.
export interface PublicReportAttributes {
  category: ReportCategory;
  status: ReportStatus;
  description: string;
  created_at: number; // milisecunde, ca în câmpurile de tip dată din ArcGIS
}
