/**
 * Whether a URL belongs to the Historial section: the list itself or one episode's page.
 * An episode lives at /episodio/:id, outside /historial, so RouterLinkActive alone would
 * leave every nav item unmarked while a visitor reads one.
 */
export function isHistorySection(url: string): boolean {
  const path = url.split(/[?#]/)[0];
  return /^\/(historial|episodio)(\/|$)/.test(path);
}
