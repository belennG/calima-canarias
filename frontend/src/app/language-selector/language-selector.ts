import { NgTemplateOutlet } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  computed,
  ElementRef,
  inject,
  input,
  viewChild,
} from '@angular/core';
import { LOCALE } from '../locale';
import { Language, LANGUAGES, localizedPath, saveLanguage } from './languages';

// Same selector as María's other site: a native <details>, so opening it with the mouse,
// the keyboard or a screen reader needs no code. Each language is a separate build of the
// site, so its options are plain links that load the same page in the other copy.
@Component({
  selector: 'app-language-selector',
  imports: [NgTemplateOutlet],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './language-selector.html',
  styleUrl: './language-selector.scss',
  host: {
    '(document:click)': 'closeFromOutside($event)',
    '(keydown.escape)': 'closeWithEscape()',
  },
})
export class LanguageSelector {
  /** The current page, without the language's own prefix ('/historial'). */
  readonly path = input.required<string>();

  private readonly details = viewChild.required<ElementRef<HTMLDetailsElement>>('details');

  protected readonly current = LANGUAGES.find(({ code }) => code === LOCALE) ?? LANGUAGES[0];
  protected readonly options = computed(() =>
    LANGUAGES.map((language) => ({ ...language, href: localizedPath(language.code, this.path()) })),
  );

  protected remember(language: Language): void {
    saveLanguage(language);
  }

  protected closeFromOutside(event: Event): void {
    const details = this.details().nativeElement;
    if (!details.contains(event.target as Node)) {
      details.open = false;
    }
  }

  protected closeWithEscape(): void {
    const details = this.details().nativeElement;
    if (details.open) {
      details.open = false;
      details.querySelector('summary')?.focus();
    }
  }
}
