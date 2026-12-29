import 'server-only';
import { connection } from 'next/server';
import { notFound, permanentRedirect, unstable_rethrow } from 'next/navigation';
import { API_URL, withVersion } from './config';
import type { Paginated, SearchResponse, SiteData, SitemapData } from '@/types/directory';

const PUBLIC_ORIGIN = new URL(API_URL).origin;
const SERVER_URL = withVersion(process.env.INTERNAL_API_URL || API_URL);
const INTERNAL_HOST = new URL(SERVER_URL).host;

type Params = Record<string, string | number | boolean | undefined | null>;

export function query(params?: Params): string {
  const search = new URLSearchParams();
  Object.entries(params ?? {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') search.set(key, String(value));
  });
  const text = search.toString();
  return text ? `?${text}` : '';
}

/**
 * Reads from the Django API while rendering on the server.
 * Returns null when the API answers 404 and throws on any other failure.
 * `revalidate` is how many seconds an answer may be reused; 0 means never.
 */
async function read<T>(path: string, params?: Params, revalidate = 60): Promise<T | null> {
  // Pages are rendered on request, so the site can be built while the API is off.
  await connection();
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (process.env.INTERNAL_API_KEY) headers['X-Internal-Key'] = process.env.INTERNAL_API_KEY;
  if (process.env.INTERNAL_API_URL) headers['X-Forwarded-Proto'] = 'https';

  const response = await fetch(`${SERVER_URL}${path}${query(params)}`, {
    headers,
    signal: AbortSignal.timeout(10_000),
    ...(revalidate ? { next: { revalidate } } : { cache: 'no-store' as const }),
  });
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`The API answered ${response.status} for ${path}`);

  let text = await response.text();
  // Picture addresses are built from the host that was asked; visitors need the public one.
  if (process.env.INTERNAL_API_URL) {
    text = text.replaceAll(`https://${INTERNAL_HOST}`, PUBLIC_ORIGIN).replaceAll(`http://${INTERNAL_HOST}`, PUBLIC_ORIGIN);
  }
  return JSON.parse(text) as T;
}

/** For endpoints that answer `{success, data}`. */
export async function getData<T>(path: string, params?: Params, revalidate?: number): Promise<T | null> {
  const body = await read<{ data: T }>(path, params, revalidate);
  return body ? body.data : null;
}

/** For lists, which answer with the page details at the top level. */
export async function getPage<T>(path: string, params?: Params, revalidate?: number): Promise<Paginated<T>> {
  const body = await read<Paginated<T>>(path, params, revalidate);
  return body ?? { count: 0, next: null, previous: null, total_pages: 1, current_page: 1, results: [] };
}

export async function searchClinics(params: Params, revalidate = 0): Promise<SearchResponse> {
  return (await getPage('/clinics/', params, revalidate)) as SearchResponse;
}

/** Runs a read whose failure should leave a gap in the page, not break it. */
export async function optional<T, F>(promise: Promise<T>, fallback: F): Promise<T | F> {
  try {
    return await promise;
  } catch (error) {
    // Next signals "render on request", redirects and 404s by throwing; those must pass through.
    unstable_rethrow(error);
    console.error(error);
    return fallback;
  }
}

const EMPTY_SITE: SiteData = {
  config: {
    default_meta_title: '', default_meta_description: '', og_image: null, contact_email: '',
    contact_phone: '', contact_address: '', facebook_url: '', instagram_url: '',
    ga4_measurement_id: '', gtm_container_id: '', google_site_verification: '',
  },
  banners: [], sections: [], testimonials: [], faqs: [],
  counts: { clinics: 0, verified_clinics: 0, cities: 0 },
};

export async function getSite(): Promise<SiteData> {
  return (await optional(getData<SiteData>('/directory/site/'), null)) ?? EMPTY_SITE;
}

export async function getSitemap(): Promise<SitemapData> {
  return (
    (await getData<SitemapData>('/directory/sitemap/', undefined, 600)) ?? {
      clinics: [], locations: [], treatments: [], treatment_locations: [], articles: [], dentists: [], pages: [],
    }
  );
}

/** Sends old addresses on to their new page, and shows "not found" for the rest. */
export async function redirectOrNotFound(path: string): Promise<never> {
  const redirects = await optional(
    getData<{ old_path: string; new_path: string }[]>('/directory/redirects/', undefined, 300), null,
  );
  const clean = path.replace(/\/+$/, '') || '/';
  const match = redirects?.find((item) => (item.old_path.replace(/\/+$/, '') || '/') === clean);
  if (match) permanentRedirect(match.new_path);
  notFound();
}
