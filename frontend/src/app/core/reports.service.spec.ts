import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { PublicReport } from './report.model';
import { ReportsService } from './reports.service';

describe('ReportsService', () => {
  it('citește raportările publice din API', () => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const report: PublicReport = {
      id: 'efc4bcdc-9bba-418a-9f8e-edcca27cb2d1',
      category: 'GROAPA',
      status: 'VALIDATA',
      description: 'Groapă adâncă.',
      created_at: 1793613600000,
      longitude: 26.0496,
      latitude: 44.4386,
    };
    let received: PublicReport[] | undefined;

    TestBed.inject(ReportsService)
      .getPublicReports()
      .subscribe((reports) => (received = reports));
    TestBed.inject(HttpTestingController)
      .expectOne('/api/reports')
      .flush({ reports: [report] });

    expect(received).toEqual([report]);
  });
});
