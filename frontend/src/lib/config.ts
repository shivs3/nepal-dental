/** The API address with `/api/v1` on the end, whichever way the variable was written. */
function withVersion(url: string): string {
  const base = url.replace(/\/+$/, '');
  return base.endsWith('/api/v1') ? base : `${base}/api/v1`;
}

export const API_URL = withVersion(process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000');

export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || 'https://nepaldental.com').replace(/\/+$/, '');

export const SITE_NAME = 'NepalDental';

export const MAP_TILE_URL =
  process.env.NEXT_PUBLIC_MAP_TILE_URL || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

export { withVersion };
