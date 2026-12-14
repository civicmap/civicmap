import { MOCK_REPORTS } from './mock-reports';
import { PUBLIC_STATUSES } from './report.model';

describe('MOCK_REPORTS', () => {
  it('conține doar statusuri publice', () => {
    expect(MOCK_REPORTS.every((report) => PUBLIC_STATUSES.includes(report.status))).toBe(true);
  });
});
