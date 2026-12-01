import { DecimalPipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { toSignal } from '@angular/core/rxjs-interop';
import { EpisodesService } from './episodes.service';
import { Episode } from './episode.model';

@Component({
  selector: 'app-episodes-list',
  imports: [DecimalPipe, RouterLink],
  templateUrl: './episodes-list.html',
  styleUrl: './episodes-list.scss',
})
export class EpisodesList {
  private readonly episodesService = inject(EpisodesService);
  protected readonly episodeList = toSignal(this.episodesService.getEpisodes(), { initialValue: null });

  // null means "every island" - no filter applied on that axis. The year starts on the
  // most recent year with confirmed episodes rather than "every year", since 2026 is
  // still in progress and showing every year by default buries it under older data.
  protected readonly selectedYear = signal<string | null>('2025');
  protected readonly selectedIsland = signal<string | null>(null);

  protected formatIslands(islands: string[]): string {
    return islands.map((island) => this.formatIsland(island)).join(', ');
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

  protected filteredEpisodes(): Episode[] {
    const episodes = this.episodeList()?.episodes ?? [];
    const year = this.selectedYear();
    const island = this.selectedIsland();
    return episodes.filter(
      (episode) =>
        (year === null || episode.start_date.startsWith(year)) &&
        (island === null || episode.islands.includes(island)),
    );
  }
}
