import { Location } from '@angular/common';
import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NavigationEnd, NavigationError, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter, map, take } from 'rxjs';
import { LanguageSelector } from './language-selector/language-selector';
import { hasEveryLanguage } from './locale';
import { isHistorySection } from './navigation';

@Component({
  imports: [RouterOutlet, RouterLink, RouterLinkActive, LanguageSelector],
  selector: 'app-root',
  styleUrl: './app.scss',
  templateUrl: './app.html',
})
export class App {
  private readonly router = inject(Router);

  protected readonly hasOtherLanguages = hasEveryLanguage();

  protected readonly currentUrl = toSignal(
    this.router.events.pipe(
      filter((event) => event instanceof NavigationEnd),
      map((event) => event.urlAfterRedirects),
    ),
    // Not router.url, which says '/' until the first page has loaded: the language selector
    // is already on screen by then, and must link to the page being opened.
    { initialValue: inject(Location).path(true) || '/' },
  );

  // Marks Historial in both navs on an episode's page too (see navigation.ts). A class of
  // its own, not `active`, which RouterLinkActive already adds and removes on that link.
  protected readonly inHistorySection = computed(() => isHistorySection(this.currentUrl()));

  // True until the first page is on screen, while the skeleton in app.html stands in for it.
  // Only the first: on later navigations the previous page stays visible until the next
  // one is ready. A navigation error ends it too, so a failed download does not leave a
  // skeleton loading forever.
  protected readonly firstPageLoading = toSignal(
    this.router.events.pipe(
      filter((event) => event instanceof NavigationEnd || event instanceof NavigationError),
      take(1),
      map(() => false),
    ),
    { initialValue: true },
  );
}
