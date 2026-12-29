import { ComponentFixture, TestBed } from '@angular/core/testing';
import { LanguageSelector } from './language-selector';

describe('LanguageSelector', () => {
  let fixture: ComponentFixture<LanguageSelector>;
  let details: HTMLDetailsElement;

  beforeEach(() => {
    fixture = TestBed.createComponent(LanguageSelector);
    fixture.componentRef.setInput('path', '/episodio/12');
    fixture.detectChanges();
    details = fixture.nativeElement.querySelector('details');
  });

  it('links to the same page in every language and marks the current one', () => {
    const links = [...details.querySelectorAll('a')];

    expect(links.map((link) => link.getAttribute('href'))).toEqual([
      '/episodio/12',
      '/en/episodio/12',
      '/de/episodio/12',
    ]);
    expect(links.map((link) => link.getAttribute('aria-current'))).toEqual(['true', null, null]);
  });

  it('closes on Escape and gives the focus back to the button', () => {
    document.body.append(fixture.nativeElement);
    details.open = true;

    details
      .querySelector('a')!
      .dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));

    expect(details.open).toBe(false);
    expect(document.activeElement).toBe(details.querySelector('summary'));
  });

  it('closes on a click outside, not on one inside', () => {
    document.body.append(fixture.nativeElement);
    details.open = true;

    details.querySelector('ul')!.click();
    expect(details.open).toBe(true);

    document.body.click();
    expect(details.open).toBe(false);
  });
});
