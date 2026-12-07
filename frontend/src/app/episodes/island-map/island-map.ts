import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { ISLAND_MAP_HEIGHT, ISLAND_MAP_WIDTH } from './island-outlines';
import { describeIslandMap, islandShapes } from './island-shapes';

// The archipelago in miniature, each island coloured by its own peak in one episode, so a
// card answers "did it reach my island, and how badly?" before anything is read.
@Component({
  selector: 'app-island-map',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <svg [attr.viewBox]="viewBox" role="img" [attr.aria-label]="description()">
      @for (shape of shapes(); track shape.island) {
        <path [attr.d]="shape.path" [attr.fill]="shape.fill" [class.affected]="shape.affected">
          <title>{{ shape.title }}</title>
        </path>
      }
    </svg>
  `,
  styles: `
    :host {
      display: block;
    }

    svg {
      display: block;
      width: 100%;
      height: auto;
      overflow: visible;
    }

    path {
      stroke: #cbd5e1;
      stroke-width: 1px;
      stroke-linejoin: round;
      // The outline stays 1px however small or large the map is drawn.
      vector-effect: non-scaling-stroke;
    }

    path.affected {
      stroke: #ffffff;
    }
  `,
})
export class IslandMap {
  readonly islands = input.required<readonly string[]>();
  readonly islandPeaks = input.required<Readonly<Record<string, number>>>();

  protected readonly viewBox = `0 0 ${ISLAND_MAP_WIDTH} ${ISLAND_MAP_HEIGHT}`;
  protected readonly shapes = computed(() => islandShapes(this.islands(), this.islandPeaks()));
  protected readonly description = computed(() => describeIslandMap(this.islands(), this.islandPeaks()));
}
