import type { Metadata } from 'next';
import Link from 'next/link';
import ClinicCard from '@/components/clinic/ClinicCard';
import JsonLd from '@/components/seo/JsonLd';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import Faqs from '@/components/ui/Faqs';
import Markdown from '@/components/ui/Markdown';
import Pagination from '@/components/ui/Pagination';
import { plural } from '@/lib/format';
import { clinicListLd, pageMeta } from '@/lib/seo';
import { getData, getSitemap, optional, redirectOrNotFound, searchClinics } from '@/lib/server';
import type { LocationDetail, TreatmentSummary } from '@/types/directory';

type Props = { params: Promise<{ location: string }>; searchParams: Promise<{ page?: string }> };
const load = (slug: string) => getData<LocationDetail>(`/directory/locations/${encodeURIComponent(slug)}/`);
const pageOf = (value?: string) => Math.max(1, Math.floor(Number(value)) || 1);
const link = (slug: string, page: number) => `/dental-clinics/${slug}${page > 1 ? `?page=${page}` : ''}`;

export async function generateMetadata({ params, searchParams }: Props): Promise<Metadata> {
  const { location } = await params;
  const page = pageOf((await searchParams).page);
  const place = await load(location);
  if (!place) return redirectOrNotFound(`/dental-clinics/${location}`);
  return pageMeta({
    title: `Dental Clinics in ${place.name}${page > 1 ? `, page ${page}` : ''}`,
    description: `${plural(place.clinic_count, 'dental clinic')} in ${place.name}, Nepal. See addresses, phone numbers and published prices, and send an appointment request.`,
    path: link(location, page), seo: page > 1 ? null : place.seo, noindex: !place.indexable,
  });
}

export default async function PlacePage({ params, searchParams }: Props) {
  const { location } = await params;
  const page = pageOf((await searchParams).page);
  const place = await load(location);
  if (!place) return redirectOrNotFound(`/dental-clinics/${location}`);
  const [clinics, sitemap, treatments] = await Promise.all([
    searchClinics({ location, page, page_size: 18 }, 300),
    optional(getSitemap(), null),
    optional(getData<TreatmentSummary[]>('/directory/treatments/'), null),
  ]);
  if (page > 1 && clinics.results.length === 0) return redirectOrNotFound(`/dental-clinics/${location}/page`);
  const here = (sitemap?.treatment_locations ?? []).filter((pair) => pair.location === location)
    .map((pair) => treatments?.find((item) => item.slug === pair.treatment)).filter(Boolean) as TreatmentSummary[];
  const title = `Dental clinics in ${place.name}`;
  const children = place.children.filter((item) => item.clinic_count > 0);
  const siblings = place.siblings.filter((item) => item.clinic_count > 0);

  return (
    <div className="container-page">
      <JsonLd data={clinicListLd(title, clinics.results)} />
      <Breadcrumbs items={[
        { name: 'Clinics by place', href: '/dental-clinics' },
        ...(place.parent && place.parent_name ? [{ name: place.parent_name, href: `/dental-clinics/${place.parent}` }] : []),
        { name: place.name, href: `/dental-clinics/${location}` },
      ]} />
      <h1 className="text-3xl font-bold md:text-4xl">{title}</h1>
      {place.name_ne && <p lang="ne" className="mt-1 text-lg text-gray-600">{place.name_ne}</p>}
      <p className="mt-4 max-w-3xl text-gray-700">
        We list {plural(place.clinic_count, 'clinic')} in {place.name}. Each page shows what we know, where it came from and whether the clinic has confirmed it.
      </p>
      {page === 1 && place.intro && <div className="mt-4 max-w-3xl"><Markdown>{place.intro}</Markdown></div>}

      <div className="mt-6 flex flex-wrap gap-2">
        <Link className="chip" href={`/clinics?location=${location}&map=1`}>See on a map</Link>
        <Link className="chip" href={`/clinics?location=${location}&open_now=1`}>Open now</Link>
        <Link className="chip" href={`/clinics?location=${location}&sort=lowest_price`}>Lowest published price</Link>
        <Link className="chip" href={`/clinics?location=${location}&emergency=1`}>Emergency care</Link>
      </div>

      {here.length > 0 && page === 1 && (
        <section className="mt-10">
          <h2 className="text-xl font-bold">Treatments in {place.name}</h2>
          <ul className="mt-4 flex flex-wrap gap-2">{here.map((item) => <li key={item.slug}><Link className="chip" href={`/treatments/${item.slug}/${location}`}>{item.name} in {place.name}</Link></li>)}</ul>
        </section>
      )}

      <section className="mt-10" aria-label="Clinics">
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">{clinics.results.map((clinic) => <ClinicCard key={clinic.id} clinic={clinic} />)}</div>
        <Pagination page={page} pages={clinics.total_pages} href={(number) => link(location, number)} />
      </section>

      {[['Areas and towns', children], ['Nearby places', siblings]].map(([heading, places]) => (places as typeof children).length > 0 && (
        <section key={heading as string} className="mt-12">
          <h2 className="text-xl font-bold">{heading as string}</h2>
          <ul className="mt-4 flex flex-wrap gap-2">
            {(places as typeof children).map((item) => <li key={item.slug}><Link className="chip" href={`/dental-clinics/${item.slug}`}>{item.name} <span className="text-gray-500">{item.clinic_count}</span></Link></li>)}
          </ul>
        </section>
      ))}
      <div className="mt-12"><Faqs faqs={place.faqs} /></div>
    </div>
  );
}
