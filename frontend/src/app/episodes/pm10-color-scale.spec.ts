import { EPISODE_PM10_COLOR_STOPS, pm10Color } from './pm10-color-scale';

describe('pm10Color', () => {
  it('gives each stop its own colour', () => {
    for (const stop of EPISODE_PM10_COLOR_STOPS) {
      expect(pm10Color(stop.value)).toBe(stop.color.toLowerCase());
    }
  });

  it('blends the two stops around a value in a straight line', () => {
    // Halfway between #FFF3B0 (0) and #FB8C00 (50).
    expect(pm10Color(25)).toBe('#fdc058');
  });

  it('keeps the end colours beyond the first and last stops', () => {
    expect(pm10Color(-5)).toBe('#fff3b0');
    expect(pm10Color(1795)).toBe('#4a148c');
  });
});
