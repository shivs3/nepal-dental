import type { Metadata } from 'next';
import Link from 'next/link';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import { pageMeta } from '@/lib/seo';
import { getData } from '@/lib/server';
import type { LocationSummary } from '@/types/directory';

export const generateMetadata = (): Metadata => pageMeta({
  title: 'Dental Clinics by City and District in Nepal',
  description: 'Browse dental clinics in Nepal by province, district and city, including Kathmandu, Lalitpur, Bhaktapur, Pokhara and Bharatpur.',
  path: '/dental-clinics',
});

export default async function PlacesPage() {
  const all = (await getData<LocationSummary[]>('/directory/locations/')) ?? [];
  const bySlug = new Map(all.map((place) => [place.slug, place]));
  const provinceOf = (place: LocationSummary) => {
    let current: LocationSummary | undefined = place;
    while (current && current.kind !== 'province') current = current.parent ? bySlug.get(current.parent) : undefined;
    return current?.name ?? 'Other places';
  };
  const groups = new Map<string, LocationSummary[]>();
  all.filter((place) => place.kind === 'city' && place.clinic_count > 0)
    .sort((a, b) => b.clinic_count - a.clinic_count)
    .forEach((place) => groups.set(provinceOf(place), [...(groups.get(provinceOf(place)) ?? []), place]));
  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'Clinics by place', href: '/dental-clinics' }]} />
      <h1 className="section-heading">Dental clinics by place</h1>
      <p className="section-subheading">The number beside each place is how many clinics we list there, not how many exist.</p>
      <div className="space-y-10">
        {[...groups].map(([province, places]) => (
          <section key={province}>
            <h2 className="text-xl font-bold">{province}</h2>
            <ul className="mt-4 flex flex-wrap gap-2">
              {places.map((place) => <li key={place.slug}><Link className="chip" href={`/dental-clinics/${place.slug}`}>{place.name} <span className="text-gray-500">{place.clinic_count}</span></Link></li>)}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}
