import { Location } from '@angular/common';
import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter, Router } from '@angular/router';
import { App } from './app';

@Component({ template: '<p>Página</p>' })
class StubPage {}

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      // A page that loads, and one whose code fails to download, as a lazy page does
      // when the network drops.
      providers: [
        provideRouter([
          { path: '', component: StubPage },
          { path: 'roto', loadComponent: () => Promise.reject(new Error('Failed to fetch dynamically imported module')) },
        ]),
      ],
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
    const authorLine: HTMLElement = fixture.nativeElement.querySelector('.site-footer p:first-child');
    const links = [...authorLine.querySelectorAll('a')].map((link) => link.getAttribute('href'));

    expect(authorLine.textContent).toContain('María Belén Gatti');
    expect(links).toEqual([
      'https://www.linkedin.com/in/maria-belen-gatti/',
      'https://github.com/belennG/calima-canarias#readme',
    ]);
  });

  it('credits the island outlines under every page, as their licence asks', () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    const credit: HTMLElement = fixture.nativeElement.querySelector('.site-footer .footer-credit');

    expect(credit.textContent).toContain('© EuroGeographics para los límites administrativos');
    expect(credit.querySelector('a')!.getAttribute('href')).toBe('https://ec.europa.eu/eurostat/web/gisco');
  });

  it('shows a skeleton in place of the page until the first page is on screen', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('.page-skeleton')).not.toBeNull();

    await TestBed.inject(Router).navigateByUrl('/');
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.page-skeleton')).toBeNull();
    expect(fixture.nativeElement.querySelector('main').textContent).toContain('Página');
  });

  it('knows the page being opened before the router has finished loading it', () => {
    TestBed.inject(Location).go('/historial');

    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.top-nav a.section-active')?.textContent).toContain('Historial');
  });

  it('removes the skeleton when the first page fails to download, instead of loading forever', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();

    await TestBed.inject(Router).navigateByUrl('/roto').catch(() => undefined);
    fixture.detectChanges();

    expect(fixture.nativeElement.querySelector('.page-skeleton')).toBeNull();
  });
});
