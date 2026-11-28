import { DecimalPipe } from '@angular/common';
import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { toSignal } from '@angular/core/rxjs-interop';
import { EpisodesService } from './episodes.service';

@Component({
  selector: 'app-episodes-list',
  imports: [DecimalPipe, RouterLink],
  templateUrl: './episodes-list.html',
  styleUrl: './episodes-list.scss',
})
export class EpisodesList {
  private readonly episodesService = inject(EpisodesService);
  protected readonly episodeList = toSignal(this.episodesService.getEpisodes(), { initialValue: null });

  protected formatIslands(islands: string[]): string {
    return islands
      .map((island) =>
        island
          .split('_')
          .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
          .join(' '),
      )
      .join(', ');
  }
}
