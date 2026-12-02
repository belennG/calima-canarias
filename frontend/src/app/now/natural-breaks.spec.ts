import { naturalBreaksThresholds } from './natural-breaks';

describe('naturalBreaksThresholds', () => {
  it('isolates a lone outlier into its own low class', () => {
    // Real by-cell POD values (%), 24h lead time, as of 2026-12-02: the 5% sits 32
    // points below the next value, far more than any other gap in the set.
    const values = [5, 37, 44, 47, 53, 54, 57, 57, 64, 67, 75];

    const [low, high] = naturalBreaksThresholds(values);

    expect(low).toBe(21); // halfway between 5 and 37
    expect(high).toBe(60.5); // halfway between 57 and 64
  });

  it('splits three well-separated clusters at their gaps', () => {
    const values = [1, 2, 3, 10, 11, 12, 20, 21, 22];

    const [low, high] = naturalBreaksThresholds(values);

    expect(low).toBe(6.5); // halfway between 3 and 10
    expect(high).toBe(16); // halfway between 12 and 20
  });

  it('is independent of input order', () => {
    const values = [75, 5, 57, 44, 67, 37, 54, 47, 64, 53, 57];

    expect(naturalBreaksThresholds(values)).toEqual([21, 60.5]);
  });

  it('throws with fewer than 3 values', () => {
    expect(() => naturalBreaksThresholds([1, 2])).toThrow();
  });
});
