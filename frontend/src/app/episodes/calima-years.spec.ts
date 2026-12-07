import { calimaYears, yearFacts } from './calima-years';
import { Episode } from './episode.model';

function episode(startDate: string, endDate: string, peakValue = 100, dataStatus?: Episode['data_status']): Episode {
  return {
    id: 1,
    start_date: startDate,
    end_date: endDate,
    peak_value: peakValue,
    peak_station_code: 'ES1914A',
    islands: ['tenerife'],
    island_peaks: { tenerife: peakValue },
    data_status: dataStatus,
  };
}

describe('calimaYears', () => {
  it('counts a day once when two episodes cover it', () => {
    const years = calimaYears([episode('2022-01-27', '2022-01-29', 300), episode('2022-01-28', '2022-01-30', 1049)]);

    expect(years).toEqual([{ year: '2022', days: 4, episodes: 2, peak: 1049, provisional: false }]);
  });

  it('splits the days of an episode over New Year, but counts the episode in the year it starts', () => {
    const years = calimaYears([episode('2024-12-30', '2025-01-02', 300)]);

    expect(years).toEqual([
      { year: '2024', days: 2, episodes: 1, peak: 300, provisional: false },
      { year: '2025', days: 2, episodes: 0, peak: null, provisional: false },
    ]);
  });

  it('marks a year provisional when any of its days comes from a provisional episode', () => {
    const years = calimaYears([
      episode('2025-03-01', '2025-03-01'),
      episode('2026-03-31', '2026-04-02', 1519, 'provisional'),
      episode('2026-05-01', '2026-05-01', 80, 'confirmed'),
    ]);

    expect(years.map((year) => [year.year, year.provisional])).toEqual([
      ['2025', false],
      ['2026', true],
    ]);
  });

  it('adds a year with no episodes as zero, so the years have no gaps', () => {
    const years = calimaYears([episode('2013-06-01', '2013-06-02'), episode('2015-02-10', '2015-02-10')]);

    expect(years.map((year) => year.year)).toEqual(['2013', '2014', '2015']);
    expect(years[1]).toEqual({ year: '2014', days: 0, episodes: 0, peak: null, provisional: false });
  });

  it('returns no years for no episodes', () => {
    expect(calimaYears([])).toEqual([]);
  });
});

describe('yearFacts', () => {
  it('lists days, episodes and the rounded peak', () => {
    expect(yearFacts({ year: '2022', days: 72, episodes: 22, peak: 1049.4, provisional: false })).toEqual([
      '72 días con calima',
      '22 episodios',
      'pico 1049 µg/m³',
    ]);
  });

  it('uses the singular for one, leaves out a missing peak and notes provisional data', () => {
    expect(yearFacts({ year: '2026', days: 1, episodes: 1, peak: null, provisional: true })).toEqual([
      '1 día con calima',
      '1 episodio',
      'datos provisionales',
    ]);
  });
});
