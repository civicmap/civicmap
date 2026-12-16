import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';
import { PublicReport } from './report.model';

@Injectable({ providedIn: 'root' })
export class ReportsService {
  private readonly http = inject(HttpClient);

  /** Raportările de pe harta publică; nu cere autentificare. */
  getPublicReports(): Observable<PublicReport[]> {
    return this.http
      .get<{ reports: PublicReport[] }>('/api/reports')
      .pipe(map(({ reports }) => reports));
  }
}
