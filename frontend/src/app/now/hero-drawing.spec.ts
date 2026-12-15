import { TestBed } from '@angular/core/testing';
import { ISLAND_MAP_HEIGHT, ISLAND_MAP_WIDTH, ISLAND_OUTLINES } from '../episodes/island-map/island-outlines';
import { dustParticles, HeroDrawing } from './hero-drawing';

describe('dustParticles', () => {
  const particles = dustParticles(200, 7, ISLAND_MAP_WIDTH, ISLAND_MAP_HEIGHT);

  it('scatters the same particles every time for the same seed', () => {
    expect(dustParticles(200, 7, ISLAND_MAP_WIDTH, ISLAND_MAP_HEIGHT)).toEqual(particles);
    expect(dustParticles(200, 8, ISLAND_MAP_WIDTH, ISLAND_MAP_HEIGHT)).not.toEqual(particles);
  });

  it('keeps the dust on the east side, inside the drawing from top to bottom', () => {
    for (const particle of particles) {
      expect(particle.x).toBeGreaterThanOrEqual(ISLAND_MAP_WIDTH * 0.5);
      expect(particle.x).toBeLessThanOrEqual(ISLAND_MAP_WIDTH * 1.05);
      expect(particle.y).toBeGreaterThanOrEqual(ISLAND_MAP_HEIGHT * 0.05);
      expect(particle.y).toBeLessThanOrEqual(ISLAND_MAP_HEIGHT * 0.95);
    }
  });

  it('puts most of the dust near the east edge, where it comes in from', () => {
    const nearEastEdge = particles.filter((particle) => particle.x > ISLAND_MAP_WIDTH * 0.8);

    expect(nearEastEdge.length / particles.length).toBeGreaterThan(0.5);
  });

  it('gives every particle a visible size and a soft opacity', () => {
    for (const particle of particles) {
      expect(particle.radius).toBeGreaterThanOrEqual(4);
      expect(particle.radius).toBeLessThanOrEqual(11);
      expect(particle.opacity).toBeGreaterThanOrEqual(0.2);
      expect(particle.opacity).toBeLessThanOrEqual(0.55);
    }
  });
});

describe('HeroDrawing', () => {
  it('draws all seven islands and hides the decoration from screen readers', () => {
    const fixture = TestBed.createComponent(HeroDrawing);
    fixture.detectChanges();
    const svg: SVGElement = fixture.nativeElement.querySelector('svg');

    expect(svg.getAttribute('aria-hidden')).toBe('true');
    expect(svg.querySelectorAll('.islands path').length).toBe(Object.keys(ISLAND_OUTLINES).length);
  });
});
