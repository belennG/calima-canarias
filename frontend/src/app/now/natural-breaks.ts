/**
 * Jenks natural breaks (k=3): the two thresholds among `values` that minimise the
 * total within-class sum of squared deviations from each class's own mean - the
 * standard GIS method for grouping continuous data into map color classes (what
 * ArcGIS itself calls "Natural Breaks (Jenks)"). Brute force over every pair of split
 * points is fine here: at most a few dozen CAMS grid cells, so trying all of them costs
 * nothing.
 */
export function naturalBreaksThresholds(values: number[]): [number, number] {
  const sorted = [...values].sort((a, b) => a - b);
  const n = sorted.length;
  if (n < 3) {
    throw new Error('naturalBreaksThresholds needs at least 3 values to form 3 classes');
  }

  const sumOfSquaredDeviations = (group: number[]): number => {
    const mean = group.reduce((sum, v) => sum + v, 0) / group.length;
    return group.reduce((sum, v) => sum + (v - mean) ** 2, 0);
  };

  let best: { cost: number; i: number; j: number } | null = null;
  for (let i = 1; i < n - 1; i++) {
    for (let j = i + 1; j < n; j++) {
      const cost =
        sumOfSquaredDeviations(sorted.slice(0, i)) +
        sumOfSquaredDeviations(sorted.slice(i, j)) +
        sumOfSquaredDeviations(sorted.slice(j, n));
      if (best === null || cost < best.cost) {
        best = { cost, i, j };
      }
    }
  }

  // Non-null by the loop above having run at least once (n >= 3 guarantees i=1, j=2 exists).
  const { i, j } = best!;

  // The threshold sits halfway between the two nearest values across the split, not on
  // a real data point - so a cell whose value equals a threshold is never ambiguous.
  return [(sorted[i - 1] + sorted[i]) / 2, (sorted[j - 1] + sorted[j]) / 2];
}
