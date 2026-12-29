import {
  afterNextRender,
  ChangeDetectionStrategy,
  Component,
  computed,
  DestroyRef,
  ElementRef,
  inject,
  input,
  output,
  signal,
} from '@angular/core';
import { CalimaYear, yearFacts } from '../calima-years';
import { layoutYearChart } from './year-chart-layout';

// The width drawn until the real one is measured, and in tests, where nothing has a size.
const FALLBACK_WIDTH = 640;

// Calima days per year as bars. Each bar is also a button: it selects its year in the
// Historial filter, or clears the filter when that year is already selected.
@Component({
  selector: 'app-year-chart',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './year-chart.html',
  styleUrl: './year-chart.scss',
})
export class YearChart {
  readonly years = input.required<readonly CalimaYear[]>();
  readonly selectedYear = input<string | null>(null);
  /** The year whose bar was clicked, or null when it was the selected one. */
  readonly yearSelected = output<string | null>();

  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly width = signal(FALLBACK_WIDTH);
  protected readonly hoveredYear = signal<string | null>(null);

  protected readonly layout = computed(() => layoutYearChart(this.years(), this.width()));
  protected readonly hasProvisional = computed(() => this.years().some((year) => year.provisional));
  protected readonly descriptions = computed(
    () => new Map(this.years().map((year) => [year.year, `${year.year}: ${yearFacts(year).join(', ')}`])),
  );

  // Under the chart: the year under the pointer or keyboard focus, else the selected one.
  protected readonly readout = computed(() => {
    const year = this.hoveredYear() ?? this.selectedYear();
    const shown = this.years().find((item) => item.year === year);
    return shown ? `${shown.year} · ${yearFacts(shown).join(' · ')}` : $localize`Cada barra muestra los episodios de ese año.`;
  });

  constructor() {
    const destroyRef = inject(DestroyRef);
    // Drawn at the container's real width in pixels, so labels keep their size on a phone
    // instead of shrinking with a scaled-down viewBox.
    afterNextRender(() => {
      if (typeof ResizeObserver === 'undefined') {
        return;
      }
      const observer = new ResizeObserver(([entry]) => {
        const width = Math.floor(entry.contentRect.width);
        if (width > 0) {
          this.width.set(width);
        }
      });
      observer.observe(this.host.nativeElement);
      destroyRef.onDestroy(() => observer.disconnect());
    });
  }

  protected select(year: string): void {
    this.yearSelected.emit(year === this.selectedYear() ? null : year);
  }
}
