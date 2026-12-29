import { ChangeDetectionStrategy, Component } from '@angular/core';
import {
  ISLAND_MAP_HEIGHT,
  ISLAND_MAP_WIDTH,
  ISLAND_OUTLINES,
} from '../episodes/island-map/island-outlines';

export interface DustParticle {
  x: number;
  y: number;
  radius: number;
  opacity: number;
}

/**
 * Where the drawing's dust particles go: thick on the east (right) side, where the Saharan
 * air comes in, and thinning out westwards across the archipelago. A fixed seed gives the
 * same drawing on every visit, instead of a new scatter on each load.
 */
export function dustParticles(count: number, seed: number, width: number, height: number): DustParticle[] {
  let state = seed;
  // A linear congruential generator: repeatable, which is all scattering dots needs.
  const next = (): number => {
    state = (state * 9301 + 49297) % 233280;
    return state / 233280;
  };
  const round = (value: number, decimals: number): number => Number(value.toFixed(decimals));

  return Array.from({ length: count }, () => ({
    // 1 - r² leans towards 1, so most particles land near the east edge.
    x: round(width * (0.5 + 0.55 * (1 - next() ** 2)), 1),
    y: round(height * (0.05 + 0.9 * next()), 1),
    radius: round(4 + 7 * next(), 1),
    opacity: round(0.2 + 0.35 * next(), 2),
  }));
}

// The story the text beside it tells: the trade winds (alisios) blow from the northeast
// most of the year, and calima is Saharan dust that comes in from the east when they
// weaken. Real island outlines, the same ones Historial draws, on the same coordinates;
// their credit is in the site footer (app.html).
@Component({
  selector: 'app-hero-drawing',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <svg viewBox="-40 -90 1130 540" aria-hidden="true" focusable="false">
      <defs>
        <marker id="hero-drawing-wind-head" viewBox="0 0 10 10" refX="5" refY="5" markerUnits="userSpaceOnUse" markerWidth="22" markerHeight="22" orient="auto">
          <path d="M 0 0 L 10 5 L 0 10 z" fill="#0891b2" fill-opacity="0.55" />
        </marker>
        <marker id="hero-drawing-dust-head" viewBox="0 0 10 10" refX="5" refY="5" markerUnits="userSpaceOnUse" markerWidth="22" markerHeight="22" orient="auto">
          <path d="M 0 0 L 10 5 L 0 10 z" fill="#f9a825" fill-opacity="0.8" />
        </marker>
      </defs>

      <g class="dust">
        @for (particle of particles; track $index) {
          <circle [attr.cx]="particle.x" [attr.cy]="particle.y" [attr.r]="particle.radius" [attr.fill-opacity]="particle.opacity" />
        }
      </g>

      <g class="islands">
        @for (outline of outlines; track $index) {
          <path [attr.d]="outline" />
        }
      </g>

      <g class="wind" marker-end="url(#hero-drawing-wind-head)">
        <path d="M 560 -75 C 450 -40 330 0 200 50" />
        <path d="M 700 -55 C 600 -15 490 30 370 85" />
        <path d="M 860 -20 C 750 30 640 80 500 150" />
      </g>
      <path class="dust-arrow" d="M 1075 325 L 965 325" marker-end="url(#hero-drawing-dust-head)" />

      <text class="label" x="875" y="-48" i18n>Alisios</text>
      <text class="label" x="1080" y="405" text-anchor="end" i18n>Calima</text>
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
    }

    .islands path {
      fill: #cbd5e1;
    }

    .dust circle {
      fill: #f9a825;
    }

    .wind path,
    .dust-arrow {
      fill: none;
      stroke-width: 5;
      stroke-linecap: round;
    }

    .wind path {
      stroke: #0891b2;
      stroke-opacity: 0.55;
    }

    .dust-arrow {
      stroke: #f9a825;
      stroke-opacity: 0.8;
    }

    // In the drawing's own units: about 15px on screen at its narrowest (400px wide).
    .label {
      font-family: var(--font-sans);
      font-size: 40px;
      fill: var(--color-text-muted);
    }
  `,
})
export class HeroDrawing {
  protected readonly outlines = Object.values(ISLAND_OUTLINES);
  protected readonly particles = dustParticles(60, 7, ISLAND_MAP_WIDTH, ISLAND_MAP_HEIGHT);
}
