import { DecimalPipe } from '@angular/common';
import { Component, computed, inject, signal } from '@angular/core';
import { rxResource } from '@angular/core/rxjs-interop';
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
  // Same pattern as Historial: a resource, so a failed request can show an error and retry.
  protected readonly metricsResource = rxResource({ stream: () => this.verificationService.getMetrics() });
  protected readonly metricList = computed(() =>
    this.metricsResource.hasValue() ? this.metricsResource.value() : null,
  );

  protected readonly leadTimes = LEAD_TIMES;
  protected readonly selectedLeadTime = signal(LEAD_TIMES[0]);

  // Only the selected lead time's rows, most recent year first (same convention as
  // Historial) - makes it easy to see that one lead time's trend across CAMS model
  // versions, which is the whole point of reporting per year (CAMS upgrades its model
  // about once a year, see CLAUDE.md).
  protected selectedMetrics(): VerificationMetric[] {
    const metrics = this.metricList()?.metrics ?? [];
    return metrics
      .filter((metric) => metric.lead_time_hours === this.selectedLeadTime())
      .sort((a, b) => b.year - a.year);
  }

  // null means "no real or predicted events that year" (see docs/decisions.md), not 0% -
  // shown as a dash so it is never misread as "CAMS caught nothing."
  protected formatPercent(value: number | null): string {
    return value === null ? '—' : `${Math.round(value * 100)}%`;
  }

  // The current year's comparison count looks tiny next to full years - flagging it
  // avoids reading that as a data quality problem rather than a year still in progress.
  protected isCurrentYear(year: number): boolean {
    return year === new Date().getFullYear();
  }
}
