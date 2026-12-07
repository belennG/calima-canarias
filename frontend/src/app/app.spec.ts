import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { App } from './app';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      // App's template now has routerLink/routerLinkActive on its nav - they need a
      // real Router in the injector, even with no routes to actually navigate to.
      providers: [provideRouter([])],
    })
      .compileComponents();
  });

  it('should create the app', () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance;
    expect(app).toBeTruthy();
  });

  it('names the author and links to her LinkedIn and to the code under every page', () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    const footer: HTMLElement = fixture.nativeElement.querySelector('.site-footer');
    const links = [...footer.querySelectorAll('a')].map((link) => link.getAttribute('href'));

    expect(footer.textContent).toContain('María Belén Gatti');
    expect(links).toEqual([
      'https://www.linkedin.com/in/maria-belen-gatti/',
      'https://github.com/belennG/calima-canarias#readme',
    ]);
  });
});
