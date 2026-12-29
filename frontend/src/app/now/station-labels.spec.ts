import { withPopupLabels } from './station-labels';

describe('withPopupLabels', () => {
  const station = {
    type: 'Feature',
    properties: { start_utc: '2026-12-23T17:00:00', level: 'moderado', value: 27 },
  };

  it('adds the texts the popup shows and keeps everything else', () => {
    expect(withPopupLabels(station)).toEqual({
      type: 'Feature',
      properties: {
        start_utc: '2026-12-23T17:00:00',
        level: 'moderado',
        value: 27,
        start_utc_label: '23/12/2026, 17:00',
        level_label: 'moderado',
      },
    });
  });

  it('shows a level it does not know as the API sent it', () => {
    const unknown = { properties: { start_utc: '2026-12-23T17:00:00', level: 'extremo' } };

    expect(withPopupLabels(unknown).properties.level_label).toBe('extremo');
  });
});
