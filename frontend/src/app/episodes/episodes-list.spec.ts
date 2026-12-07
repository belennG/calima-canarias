import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { NEVER, Observable, of, throwError } from 'rxjs';
import { EpisodeList } from './episode.model';
import { EpisodesList } from './episodes-list';
import { EpisodesService } from './episodes.service';

const EPISODE_LIST: EpisodeList = {
  episodes: [
    {
      id: 1,
      start_date: '2025-09-08',
      end_date: '2025-09-08',
      peak_value: 440,
      peak_station_code: 'ES1914A',
      islands: ['tenerife'],
      island_peaks: { tenerife: 440 },
    },
  ],
};

describe('EpisodesList', () => {
  let responses: Observable<EpisodeList>[];
  let fixture: ComponentFixture<EpisodesList>;

  // Each call to getEpisodes() answers with the next response in the list.
  function create(...queuedResponses: Observable<EpisodeList>[]): HTMLElement {
    responses = queuedResponses;
    TestBed.configureTestingModule({
      imports: [EpisodesList],
      providers: [
        provideRouter([]),
        { provide: EpisodesService, useValue: { getEpisodes: () => responses.shift()! } },
      ],
    });
    fixture = TestBed.createComponent(EpisodesList);
    return fixture.nativeElement;
  }

  async function render(...queuedResponses: Observable<EpisodeList>[]): Promise<HTMLElement> {
    const page = create(...queuedResponses);
    await fixture.whenStable();
    return page;
  }

  it('says it is loading while the request is pending', () => {
    // whenStable() would wait for the request, which never ends here.
    const page = create(NEVER);
    fixture.detectChanges();

    expect(page.textContent).toContain('Cargando episodios...');
  });

  it('shows the episodes once they arrive', async () => {
    const page = await render(of(EPISODE_LIST));

    expect(page.querySelectorAll('.episode-card').length).toBe(1);
    expect(page.textContent).toContain('8 sep 2025');
  });

  it('draws each card with the island map and names the island of the peak', async () => {
    const page = await render(of(EPISODE_LIST));
    const card = page.querySelector('.episode-card')!;

    expect(card.querySelectorAll('app-island-map path').length).toBe(7);
    expect(card.querySelector('app-island-map svg')?.getAttribute('aria-label')).toBe(
      'Isla con calima: Tenerife 440 µg/m³.',
    );
    expect(card.textContent).toContain('Pico en Tenerife');
  });

  it('labels a provisional episode and explains the label', async () => {
    const provisional: EpisodeList = {
      episodes: [{ ...EPISODE_LIST.episodes[0], start_date: '2025-03-01', end_date: '2025-03-01', data_status: 'provisional' }],
    };
    const page = await render(of(provisional));

    expect(page.querySelector('.episode-card .provisional-badge')?.textContent).toContain('Provisional');
    expect(page.querySelector('.provisional-note')?.textContent).toContain('todavía no validó');
  });

  it('shows no provisional label or note for confirmed episodes', async () => {
    const page = await render(of(EPISODE_LIST));

    expect(page.querySelector('.provisional-badge')).toBeNull();
    expect(page.querySelector('.provisional-note')).toBeNull();
  });

  describe('days-per-year chart', () => {
    const TWO_YEARS: EpisodeList = {
      episodes: [
        { ...EPISODE_LIST.episodes[0], id: 1, start_date: '2024-12-16', end_date: '2024-12-18', peak_value: 781 },
        EPISODE_LIST.episodes[0],
      ],
    };

    function bar(page: HTMLElement, year: string): SVGGElement {
      return [...page.querySelectorAll<SVGGElement>('app-year-chart .bar')].find((element) =>
        element.getAttribute('aria-label')!.startsWith(`${year}:`),
      )!;
    }

    async function clickBar(page: HTMLElement, year: string): Promise<void> {
      bar(page, year).dispatchEvent(new MouseEvent('click', { bubbles: true }));
      await fixture.whenStable();
    }

    it('draws one bar per year, with the selected year pressed', async () => {
      const page = await render(of(TWO_YEARS));

      expect(page.querySelectorAll('app-year-chart .bar').length).toBe(2);
      expect(bar(page, '2024').getAttribute('aria-label')).toBe('2024: 3 días con calima, 1 episodio, pico 781 µg/m³');
      expect(bar(page, '2025').getAttribute('aria-pressed')).toBe('true');
      expect(page.querySelector('app-year-chart .readout')?.textContent).toContain('2025 · 1 día con calima');
    });

    it('selects the year of a clicked bar, in the list and in the year filter', async () => {
      const page = await render(of(TWO_YEARS));

      await clickBar(page, '2024');

      expect(page.querySelectorAll('.episode-card').length).toBe(1);
      expect(page.textContent).toContain('16–18 dic 2024');
      expect(page.querySelector<HTMLSelectElement>('.filters select')!.value).toBe('2024');
      expect(bar(page, '2024').getAttribute('aria-pressed')).toBe('true');
    });

    it('shows every year again when the selected bar is clicked', async () => {
      const page = await render(of(TWO_YEARS));

      await clickBar(page, '2025');

      expect(page.querySelectorAll('.episode-card').length).toBe(2);
      expect(page.querySelector('.summary')?.textContent).toContain('2 episodios desde 2013');
    });
  });

  it('shows an error with a retry button instead of loading forever when the request fails', async () => {
    const page = await render(throwError(() => new Error('timeout')));

    expect(page.textContent).not.toContain('Cargando episodios...');
    expect(page.querySelector('[role="alert"]')?.textContent).toContain('No se pudieron cargar los episodios.');
    expect(page.querySelector('.load-error button')?.textContent).toContain('Volver a intentar');
  });

  it('loads again when retry is pressed', async () => {
    const page = await render(throwError(() => new Error('timeout')), of(EPISODE_LIST));

    page.querySelector<HTMLButtonElement>('.load-error button')!.click();
    await fixture.whenStable();

    expect(page.querySelector('[role="alert"]')).toBeNull();
    expect(page.querySelectorAll('.episode-card').length).toBe(1);
  });
});
