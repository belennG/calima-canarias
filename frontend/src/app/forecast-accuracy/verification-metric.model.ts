export interface VerificationMetric {
  lead_time_hours: number;
  year: number;
  bias: number;
  mae: number;
  pod: number | null;
  far: number | null;
  n: number;
}

export interface VerificationMetricList {
  metrics: VerificationMetric[];
}
