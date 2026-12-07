import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Observable, of, throwError } from 'rxjs';
import { ForecastAccuracy } from './forecast-accuracy';
import { VerificationMetricList } from './verification-metric.model';
import { VerificationService } from './verification.service';

const METRIC_LIST: VerificationMetricList = {
  metrics: [{ lead_time_hours: 24, year: 2025, bias: -3.2, mae: 9.1, pod: 0.6, far: 0.3, n: 4000 }],
};

describe('ForecastAccuracy', () => {
  let responses: Observable<VerificationMetricList>[];
  let fixture: ComponentFixture<ForecastAccuracy>;

  async function render(...queuedResponses: Observable<VerificationMetricList>[]): Promise<HTMLElement> {
    responses = queuedResponses;
    TestBed.configureTestingModule({
      imports: [ForecastAccuracy],
      providers: [{ provide: VerificationService, useValue: { getMetrics: () => responses.shift()! } }],
    });
    fixture = TestBed.createComponent(ForecastAccuracy);
    await fixture.whenStable();
    return fixture.nativeElement;
  }

  it('shows an error with a retry button when the request fails, and loads again on retry', async () => {
    const page = await render(throwError(() => new Error('timeout')), of(METRIC_LIST));

    expect(page.textContent).not.toContain('Cargando tabla...');
    expect(page.querySelector('[role="alert"]')?.textContent).toContain('No se pudo cargar la tabla.');

    page.querySelector<HTMLButtonElement>('.load-error button')!.click();
    await fixture.whenStable();

    expect(page.querySelector('[role="alert"]')).toBeNull();
    expect(page.querySelectorAll('tbody tr').length).toBe(1);
  });
});
