import {
  durationInDays,
  formatDateRange,
  formatDuration,
  formatIslands,
  formatNumber,
  formatTimesEuLimit,
  peakBarWidth,
} from './episode-format';

describe('formatDateRange', () => {
  it('shows a one-day episode as a single date', () => {
    expect(formatDateRange('2025-09-08', '2025-09-08')).toBe('8 sep 2025');
  });

  it('writes the month once when both days share it', () => {
    expect(formatDateRange('2025-12-08', '2025-12-09')).toBe('8–9 dic 2025');
  });

  it('writes both months when the episode crosses into the next one', () => {
    expect(formatDateRange('2025-06-28', '2025-07-01')).toBe('28 jun – 1 jul 2025');
  });

  it('writes both years when the episode crosses New Year', () => {
    expect(formatDateRange('2024-12-30', '2025-01-02')).toBe('30 dic 2024 – 2 ene 2025');
  });
});

describe('durationInDays', () => {
  it('counts the first and the last day', () => {
    expect(durationInDays('2025-09-08', '2025-09-08')).toBe(1);
    expect(durationInDays('2025-11-23', '2025-11-25')).toBe(3);
  });

  it('counts across a month end and a leap day', () => {
    expect(durationInDays('2024-02-28', '2024-03-01')).toBe(3);
  });

  it('is not shifted by the change to summer time', () => {
    // Spain moved its clocks forward on 2025-03-30.
    expect(durationInDays('2025-03-29', '2025-03-31')).toBe(3);
  });
});

describe('formatDuration', () => {
  it('uses the singular for one day', () => {
    expect(formatDuration('2025-07-17', '2025-07-17')).toBe('1 día');
    expect(formatDuration('2025-08-16', '2025-08-18')).toBe('3 días');
  });
});

describe('formatNumber', () => {
  it('uses a decimal comma and at most one decimal', () => {
    expect(formatNumber(78.75)).toBe('78,8');
    expect(formatNumber(441)).toBe('441');
  });
});

describe('formatTimesEuLimit', () => {
  it('compares the peak with the 50 µg/m³ EU daily limit', () => {
    expect(formatTimesEuLimit(441)).toBe('8,8× el límite diario de la UE');
    expect(formatTimesEuLimit(78.75)).toBe('1,6× el límite diario de la UE');
    expect(formatTimesEuLimit(100)).toBe('2× el límite diario de la UE');
  });
});

describe('formatIslands', () => {
  it('lists the islands from west to east, whatever order they come in', () => {
    expect(formatIslands(['lanzarote', 'fuerteventura'])).toBe('Fuerteventura · Lanzarote');
    expect(formatIslands(['tenerife', 'la_gomera'])).toBe('La Gomera · Tenerife');
  });

  it('says "Las 7 islas" when every island had the episode', () => {
    const allIslands = ['lanzarote', 'el_hierro', 'fuerteventura', 'gran_canaria', 'tenerife', 'la_palma', 'la_gomera'];
    expect(formatIslands(allIslands)).toBe('Las 7 islas');
  });
});

describe('peakBarWidth', () => {
  it('fills the bar in proportion up to 10× the EU limit', () => {
    expect(peakBarWidth(50)).toBe('10%');
    expect(peakBarWidth(250)).toBe('50%');
  });

  it('caps at a full bar above 500 µg/m³', () => {
    expect(peakBarWidth(500)).toBe('100%');
    expect(peakBarWidth(1795)).toBe('100%');
  });
});
