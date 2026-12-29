import { localizedPath, savedLanguagePath } from './languages';

describe('localizedPath', () => {
  it('keeps Spanish at the root and puts the others under their code', () => {
    expect(localizedPath('es', '/historial')).toBe('/historial');
    expect(localizedPath('en', '/historial')).toBe('/en/historial');
    expect(localizedPath('de', '/')).toBe('/de/');
  });
});

describe('savedLanguagePath', () => {
  it('sends a visitor of the Spanish copy to the language they chose, on the same page', () => {
    expect(savedLanguagePath('es', 'de', '/episodio/12?x=1')).toBe('/de/episodio/12?x=1');
  });

  it('stays with no choice, with Spanish chosen, or with an unknown value', () => {
    expect(savedLanguagePath('es', null, '/')).toBeNull();
    expect(savedLanguagePath('es', 'es', '/')).toBeNull();
    expect(savedLanguagePath('es', 'fr', '/')).toBeNull();
  });

  it('stays when the Spanish copy is served at /en or /de, instead of redirecting forever', () => {
    expect(savedLanguagePath('es', 'en', '/en/')).toBeNull();
    expect(savedLanguagePath('es', 'en', '/en')).toBeNull();
    expect(savedLanguagePath('es', 'de', '/en/historial')).toBeNull();
  });

  it('never leaves /en or /de, whatever was chosen before', () => {
    expect(savedLanguagePath('en', 'de', '/historial')).toBeNull();
  });
});
