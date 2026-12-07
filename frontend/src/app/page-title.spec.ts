import { HOME_TITLE, pageTitle } from './page-title';

describe('pageTitle', () => {
  it('puts the page first and the site name last', () => {
    expect(pageTitle('Historial')).toBe('Historial · Alisios');
  });
});

describe('HOME_TITLE', () => {
  it('leads with the site name and says what the site is about', () => {
    expect(HOME_TITLE).toBe('Alisios · Calima en Canarias');
  });
});
