import { Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { calimaYears } from './calima-years';
import { IslandMap } from './island-map/island-map';
import { EPISODE_PM10_COLOR_STOPS } from './pm10-color-scale';
import { YearChart } from './year-chart/year-chart';
import { rxResource } from '@angular/core/rxjs-interop';
import { EpisodesService } from './episodes.service';
import { Episode } from './episode.model';
import { formatDateRange, formatDuration, formatNumber, formatPeakIsland, formatTimesEuLimit } from './episode-format';

// Cards shown at first and added by each "Mostrar más": a multiple of 1, 2 and 3, so the
// grid's last row is full at any number of columns.
const PAGE_SIZE = 12;

interface EpisodeCard {
  id: number;
  dates: string;
  duration: string;
  peak: string;
  timesEuLimit: string;
  islands: string[];
  islandPeaks: Record<string, number>;
  peakIsland: string | null;
  provisional: boolean;
}

@Component({
  selector: 'app-episodes-list',
  imports: [RouterLink, IslandMap, YearChart],
  templateUrl: './episodes-list.html',
  styleUrl: './episodes-list.scss',
})
export class EpisodesList {
  private readonly episodesService = inject(EpisodesService);
  // A resource rather than toSignal: besides the value it tracks loading and error, and
  // can reload - so a failed request shows a message and a retry button instead of
  // leaving the page on "Cargando..." for good.
  protected readonly episodesResource = rxResource({ stream: () => this.episodesService.getEpisodes() });
  // value() throws while the resource is in its error state, so everything else reads
  // the list through here.
  protected readonly episodeList = computed(() =>
    this.episodesResource.hasValue() ? this.episodesResource.value() : null,
  );

  // The legend under the filters: the same stops as the map, evenly spaced as the map's own
  // legend draws them.
  protected readonly legendStops = EPISODE_PM10_COLOR_STOPS;
  protected readonly legendGradient = `linear-gradient(90deg, ${EPISODE_PM10_COLOR_STOPS.map(
    (stop, index) => `${stop.color} ${(index / (EPISODE_PM10_COLOR_STOPS.length - 1)) * 100}%`,
  ).join(', ')})`;

  // The chart above the filters covers every island and every year, whatever is filtered.
  protected readonly calimaYears = computed(() => calimaYears(this.episodeList()?.episodes ?? []));

  // null means "every island" - no filter applied on that axis. The year starts on the
  // most recent year with confirmed episodes rather than "every year", since 2026 is
  // still in progress and showing every year by default buries it under older data.
  protected readonly selectedYear = signal<string | null>('2025');
  protected readonly selectedIsland = signal<string | null>(null);
  protected readonly visibleCount = signal(PAGE_SIZE);

  protected readonly filteredEpisodes = computed(() => {
    const episodes = this.episodeList()?.episodes ?? [];
    const year = this.selectedYear();
    const island = this.selectedIsland();
    return episodes.filter(
      (episode) =>
        (year === null || episode.start_date.startsWith(year)) &&
        (island === null || episode.islands.includes(island)),
    );
  });

  protected readonly cards = computed(() =>
    this.filteredEpisodes().slice(0, this.visibleCount()).map((episode) => this.toCard(episode)),
  );

  // Whether to explain the "Provisional" label: only when the current filters show one.
  protected readonly hasProvisional = computed(() =>
    this.filteredEpisodes().some((episode) => episode.data_status === 'provisional'),
  );

  protected readonly remainingCount = computed(() => this.filteredEpisodes().length - this.cards().length);
  protected readonly nextBatchSize = computed(() => Math.min(PAGE_SIZE, this.remainingCount()));

  protected readonly summary = computed(() => {
    const count = this.filteredEpisodes().length;
    const total = this.episodeList()?.episodes.length ?? 0;
    const year = this.selectedYear();
    const episodes = count === 1 ? $localize`1 episodio` : $localize`${count}:episodes: episodios`;
    const when = year === null ? $localize`desde 2013` : $localize`en ${year}:year:`;
    return count === total ? `${episodes} ${when}` : `${episodes} ${when} · ${$localize`${total}:total: en total`}`;
  });

  protected selectYear(value: string): void {
    this.selectedYear.set(value || null);
    this.visibleCount.set(PAGE_SIZE);
  }

  protected selectIsland(value: string): void {
    this.selectedIsland.set(value || null);
    this.visibleCount.set(PAGE_SIZE);
  }

  protected showMore(): void {
    this.visibleCount.update((count) => count + PAGE_SIZE);
  }

  protected formatIsland(island: string): string {
    return island
      .split('_')
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
      .join(' ');
  }

  // Years with at least one episode, most recent first - built from the data itself
  // rather than a hardcoded range, so it never drifts from what's actually there.
  protected availableYears(): string[] {
    const episodes = this.episodeList()?.episodes ?? [];
    const years = new Set(episodes.map((episode) => episode.start_date.slice(0, 4)));
    return [...years].sort((a, b) => b.localeCompare(a));
  }

  // Same idea for islands, but sorted alphabetically (by formatted name) since there is
  // no natural "most recent" order for a place.
  protected availableIslands(): string[] {
    const episodes = this.episodeList()?.episodes ?? [];
    const islands = new Set(episodes.flatMap((episode) => episode.islands));
    return [...islands].sort((a, b) => this.formatIsland(a).localeCompare(this.formatIsland(b)));
  }

  private toCard(episode: Episode): EpisodeCard {
    return {
      id: episode.id,
      dates: formatDateRange(episode.start_date, episode.end_date),
      duration: formatDuration(episode.start_date, episode.end_date),
      peak: formatNumber(episode.peak_value),
      timesEuLimit: formatTimesEuLimit(episode.peak_value),
      islands: episode.islands,
      islandPeaks: episode.island_peaks ?? {},
      peakIsland: formatPeakIsland(episode.island_peaks ?? {}),
      provisional: episode.data_status === 'provisional',
    };
  }
}
