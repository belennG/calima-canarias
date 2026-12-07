import { describeIslandMap, islandShapes, UNAFFECTED_FILL } from './island-shapes';

describe('islandShapes', () => {
  it('draws all seven islands, west to east, each with an outline', () => {
    const shapes = islandShapes(['tenerife'], { tenerife: 170.6 });

    expect(shapes.map((shape) => shape.island)).toEqual([
      'el_hierro',
      'la_palma',
      'la_gomera',
      'tenerife',
      'gran_canaria',
      'fuerteventura',
      'lanzarote',
    ]);
    expect(shapes.every((shape) => shape.path.startsWith('M '))).toBe(true);
  });

  it('colours a reached island by its own peak and leaves the rest grey', () => {
    const shapes = islandShapes(['tenerife', 'gran_canaria'], { tenerife: 50, gran_canaria: 1795.2 });
    const fillOf = (island: string) => shapes.find((shape) => shape.island === island)!.fill;

    expect(fillOf('tenerife')).toBe('#fb8c00');
    expect(fillOf('gran_canaria')).toBe('#4a148c');
    expect(fillOf('lanzarote')).toBe(UNAFFECTED_FILL);
  });

  it('gives a reached island with no stored peak the EU-limit colour', () => {
    const lanzarote = islandShapes(['lanzarote'], {}).find((shape) => shape.island === 'lanzarote')!;

    expect(lanzarote.fill).toBe('#fb8c00');
    expect(lanzarote.title).toBe('Lanzarote: por encima del límite de la UE');
  });

  it('names each island and its peak in the tooltip', () => {
    const tenerife = islandShapes(['tenerife'], { tenerife: 1399.7 }).find((shape) => shape.island === 'tenerife')!;

    expect(tenerife.title).toBe('Tenerife: pico de 1399,7 µg/m³');
  });
});

describe('describeIslandMap', () => {
  it('lists the reached islands, highest peak first', () => {
    expect(describeIslandMap(['lanzarote', 'fuerteventura'], { lanzarote: 58.6, fuerteventura: 78.8 })).toBe(
      'Islas con calima: Fuerteventura 78,8 µg/m³, Lanzarote 58,6 µg/m³.',
    );
  });

  it('uses the singular for one island', () => {
    expect(describeIslandMap(['la_gomera'], { la_gomera: 74.3 })).toBe('Isla con calima: La Gomera 74,3 µg/m³.');
  });
});
