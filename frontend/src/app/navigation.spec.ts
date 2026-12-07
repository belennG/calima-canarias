import { isHistorySection } from './navigation';

describe('isHistorySection', () => {
  it('includes the episode list and each episode page', () => {
    expect(isHistorySection('/historial')).toBe(true);
    expect(isHistorySection('/episodio/259')).toBe(true);
  });

  it('ignores the query string and fragment', () => {
    expect(isHistorySection('/historial?anio=2025')).toBe(true);
    expect(isHistorySection('/episodio/259#mapa')).toBe(true);
  });

  it('excludes the other pages, and paths that only start with the same letters', () => {
    expect(isHistorySection('/')).toBe(false);
    expect(isHistorySection('/precision-pronostico')).toBe(false);
    expect(isHistorySection('/metodologia')).toBe(false);
    expect(isHistorySection('/historiales')).toBe(false);
  });
});
