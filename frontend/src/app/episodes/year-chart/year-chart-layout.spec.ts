import { CalimaYear } from '../calima-years';
import { axisStep, layoutYearChart, YEAR_CHART_HEIGHT } from './year-chart-layout';

function year(name: string, days: number): CalimaYear {
  return { year: name, days, episodes: 1, peak: 100, provisional: false };
}

const YEARS = [year('2013', 28), year('2014', 40), year('2022', 72)];

describe('axisStep', () => {
  it('picks the smallest round step that needs at most four intervals', () => {
    expect(axisStep(72)).toBe(20);
    expect(axisStep(25)).toBe(10);
    expect(axisStep(7)).toBe(2);
    expect(axisStep(1)).toBe(1);
    expect(axisStep(2500)).toBe(1000);
  });
});

describe('layoutYearChart', () => {
  it('ends the axis on a round number above the tallest bar', () => {
    const layout = layoutYearChart(YEARS, 800);

    expect(layout.ticks.map((tick) => tick.value)).toEqual([0, 20, 40, 60, 80]);
    expect(layout.ticks[0].y).toBeGreaterThan(layout.ticks[4].y);
  });

  it('gives each bar a height in proportion to its days, all from the same baseline', () => {
    const layout = layoutYearChart(YEARS, 800);
    const [, forty, seventyTwo] = layout.bars;
    const zeroLine = layout.ticks[0].y;
    const eightyLine = layout.ticks[4].y;

    expect(forty.height).toBeCloseTo((zeroLine - eightyLine) / 2);
    expect(seventyTwo.y + seventyTwo.height).toBeCloseTo(zeroLine);
    expect(seventyTwo.value).toBe(72);
  });

  it('keeps every bar inside the plot, in year order', () => {
    const layout = layoutYearChart(YEARS, 360);

    expect(layout.bars.map((bar) => bar.year)).toEqual(['2013', '2014', '2022']);
    for (const bar of layout.bars) {
      expect(bar.x).toBeGreaterThanOrEqual(layout.plotLeft);
      expect(bar.x + bar.width).toBeLessThanOrEqual(layout.plotRight);
      expect(bar.y + bar.height).toBeLessThanOrEqual(YEAR_CHART_HEIGHT);
    }
  });

  it('shortens the year labels when the chart is narrow', () => {
    expect(layoutYearChart(YEARS, 360).bars[0].axisLabel).toBe("'13");
    expect(layoutYearChart(YEARS, 800).bars[0].axisLabel).toBe('2013');
  });

  it('labels every other year, ending on the latest, when a label would not fit in each slot', () => {
    const fourteenYears = Array.from({ length: 14 }, (_, index) => year(String(2013 + index), 30));
    const labelled = (width: number) =>
      layoutYearChart(fourteenYears, width)
        .bars.filter((bar) => bar.showAxisLabel)
        .map((bar) => bar.axisLabel);

    expect(labelled(280)).toEqual(["'14", "'16", "'18", "'20", "'22", "'24", "'26"]);
    expect(labelled(800)).toHaveLength(14);
  });
});
