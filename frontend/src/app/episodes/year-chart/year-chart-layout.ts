import { CalimaYear } from '../calima-years';

export const YEAR_CHART_HEIGHT = 200;

// Below this width the year labels drop the century ('13 instead of 2013).
const NARROW_WIDTH = 480;
// A short label ('13) needs about this many pixels; in narrower slots only every other
// year gets one.
const MIN_LABELLED_SLOT = 26;
// Room above the bars for their value labels, and below them for the year labels.
const TOP_MARGIN = 20;
const BOTTOM_MARGIN = 24;
// Share of each year's slot the bar fills; the rest is the gap between bars.
const BAR_FILL = 0.68;
const ROUND_STEPS = [1, 2, 5, 10, 20, 25, 50, 100, 200, 500];

export interface YearBar {
  year: string;
  axisLabel: string;
  showAxisLabel: boolean;
  value: number;
  provisional: boolean;
  x: number;
  y: number;
  width: number;
  height: number;
  centerX: number;
  // The bar's whole slot, used as its click and hover area, so a short bar is as easy to
  // hit as a tall one.
  slotX: number;
  slotWidth: number;
}

export interface YearTick {
  value: number;
  y: number;
}

export interface YearChartLayout {
  width: number;
  height: number;
  plotLeft: number;
  plotRight: number;
  yearLabelY: number;
  ticks: YearTick[];
  bars: YearBar[];
}

/** The smallest round step that splits 0..maxValue into at most four intervals. */
export function axisStep(maxValue: number): number {
  const rawStep = maxValue / 4;
  return ROUND_STEPS.find((step) => step >= rawStep) ?? Math.ceil(rawStep / 1000) * 1000;
}

/**
 * Positions, in pixels, of one bar per year (calima days) and the axis gridlines, for a
 * chart drawn `width` pixels wide. The axis ends on a round number above the tallest bar:
 * 0-20-40-60-80 for a maximum of 72, not 0-18-36-54-72.
 */
export function layoutYearChart(years: readonly CalimaYear[], width: number): YearChartLayout {
  const narrow = width < NARROW_WIDTH;
  const plotLeft = narrow ? 28 : 36;
  const plotRight = width;
  const plotBottom = YEAR_CHART_HEIGHT - BOTTOM_MARGIN;
  const plotHeight = plotBottom - TOP_MARGIN;

  const maxValue = Math.max(1, ...years.map((year) => year.days));
  const step = axisStep(maxValue);
  const axisTop = Math.ceil(maxValue / step) * step;
  const yOf = (value: number) => plotBottom - (value / axisTop) * plotHeight;

  const ticks: YearTick[] = [];
  for (let value = 0; value <= axisTop; value += step) {
    ticks.push({ value, y: yOf(value) });
  }

  const slotWidth = years.length === 0 ? 0 : (plotRight - plotLeft) / years.length;
  const barWidth = slotWidth * BAR_FILL;
  const labelsEveryYear = slotWidth >= MIN_LABELLED_SLOT;
  const bars = years.map((year, index): YearBar => {
    const slotX = plotLeft + index * slotWidth;
    const x = slotX + (slotWidth - barWidth) / 2;
    const y = yOf(year.days);
    return {
      year: year.year,
      axisLabel: narrow ? `'${year.year.slice(2)}` : year.year,
      // Counted from the end, so the latest year always keeps its label.
      showAxisLabel: labelsEveryYear || (years.length - 1 - index) % 2 === 0,
      value: year.days,
      provisional: year.provisional,
      x,
      y,
      width: barWidth,
      height: plotBottom - y,
      centerX: x + barWidth / 2,
      slotX,
      slotWidth,
    };
  });

  return { width, height: YEAR_CHART_HEIGHT, plotLeft, plotRight, yearLabelY: YEAR_CHART_HEIGHT - 6, ticks, bars };
}
