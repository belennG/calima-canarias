export const SITE_NAME = 'Alisios';

// The home page's title, also used for the share preview in index.html.
export const HOME_TITLE = `${SITE_NAME} · ${$localize`Calima en Canarias`}`;

// Browser tab title for every other page: the page first and the site name last, so a
// row of tabs still tells the pages apart when the titles get cut off.
export function pageTitle(page: string): string {
  return `${page} · ${SITE_NAME}`;
}
