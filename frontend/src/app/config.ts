export { API_BASE_URL } from './environment';

// How long a request to our API may take before the page gives up and offers a retry.
// The slowest endpoint (/verification) answers in ~5-8 s; without a limit, a request the
// browser never completes leaves the page on "Cargando..." with no way out but a reload.
export const REQUEST_TIMEOUT_MS = 20_000;
