import type { MetadataRoute } from 'next';
import { absolute } from '@/lib/seo';
import { getSitemap } from '@/lib/server';

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const data = await getSitemap();
  const list = (items: { slug: string; updated_at: string }[], prefix: string) =>
    items.map((item) => ({ url: absolute(`${prefix}/${item.slug}`), lastModified: item.updated_at }));
  return [
    ...['/', '/clinics', '/dental-clinics', '/treatments', '/dental-cost-guide', '/blog', '/for-clinics', '/emergency', '/request-appointment',
      ...(data.dentists.length ? ['/dentists'] : [])].map((path) => ({ url: absolute(path) })),
    ...list(data.locations, '/dental-clinics'),
    ...list(data.treatments, '/treatments'),
    ...data.treatment_locations.map((pair) => ({ url: absolute(`/treatments/${pair.treatment}/${pair.location}`) })),
    ...list(data.articles, '/blog'),
    ...list(data.clinics, '/clinics'),
    ...list(data.dentists, '/dentists'),
    ...list(data.pages, ''),
  ];
}
