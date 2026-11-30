import { DecimalPipe } from '@angular/common';
import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { VerificationService } from './verification.service';
import { VerificationMetric } from './verification-metric.model';

const LEAD_TIMES = [24, 48, 72];

@Component({
  selector: 'app-forecast-accuracy',
  imports: [DecimalPipe],
  templateUrl: './forecast-accuracy.html',
  styleUrl: './forecast-accuracy.scss',
})
export class ForecastAccuracy {
  private readonly verificationService = inject(VerificationService);
  private readonly metricList = toSignal(this.verificationService.getMetrics(), { initialValue: null });

  protected readonly leadTimes = LEAD_TIMES;

  // One table per lead time, each sorted by year - makes it easy to see a single lead
  // time's trend across CAMS model versions, which is the whole point of reporting per
  // year (CAMS upgrades its model about once a year, see CLAUDE.md).
  protected readonly metricsByLeadTime = computed<Map<number, VerificationMetric[]>>(() => {
    const metrics = this.metricList()?.metrics ?? [];
    const byLeadTime = new Map<number, VerificationMetric[]>();
    for (const leadTime of LEAD_TIMES) {
      byLeadTime.set(
        leadTime,
        metrics.filter((metric) => metric.lead_time_hours === leadTime).sort((a, b) => a.year - b.year),
      );
    }
    return byLeadTime;
  });

  // null means "no real or predicted events that year" (see docs/decisions.md), not 0% -
  // shown as a dash so it is never misread as "CAMS caught nothing."
  protected formatPercent(value: number | null): string {
    return value === null ? '—' : `${Math.round(value * 100)}%`;
  }
}
