import type { Metadata } from 'next';
import Link from 'next/link';
import ClinicCard from '@/components/clinic/ClinicCard';
import PriceTable, { PriceNote } from '@/components/prices/PriceTable';
import JsonLd from '@/components/seo/JsonLd';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import Faqs from '@/components/ui/Faqs';
import { plural } from '@/lib/format';
import { clinicListLd, pageMeta } from '@/lib/seo';
import { getData, getSitemap, redirectOrNotFound, searchClinics } from '@/lib/server';
import type { LocationDetail, Price, TreatmentDetail } from '@/types/directory';

type Props = { params: Promise<{ slug: string; location: string }> };

async function load(slug: string, location: string) {
  const [treatment, place] = await Promise.all([
    getData<TreatmentDetail>(`/directory/treatments/${encodeURIComponent(slug)}/`),
    getData<LocationDetail>(`/directory/locations/${encodeURIComponent(location)}/`),
  ]);
  return treatment && place ? { treatment, place } : redirectOrNotFound(`/treatments/${slug}/${location}`);
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug, location } = await params;
  const [{ treatment, place }, sitemap] = await Promise.all([load(slug, location), getSitemap()]);
  // Only pages with enough clinics to be useful are offered to search engines.
  const useful = sitemap.treatment_locations.some((pair) => pair.treatment === slug && pair.location === location);
  return pageMeta({
    title: `${treatment.name} in ${place.name}: Clinics and Prices`,
    description: `Clinics in ${place.name} that offer ${treatment.name.toLowerCase()}, with the prices they publish and how to request an appointment.`,
    path: `/treatments/${slug}/${location}`, noindex: !useful,
  });
}

export default async function TreatmentInPlacePage({ params }: Props) {
  const { slug, location } = await params;
  const { treatment, place } = await load(slug, location);
  const [clinics, costs] = await Promise.all([
    searchClinics({ treatment: slug, location, page_size: 60 }, 300),
    getData<{ prices: Price[] }>('/directory/costs/', { treatment: slug, location }),
  ]);
  const title = `${treatment.name} in ${place.name}`;
  return (
    <div className="container-page">
      <JsonLd data={clinicListLd(title, clinics.results)} />
      <Breadcrumbs items={[
        { name: 'Dental treatments', href: '/treatments' }, { name: treatment.name, href: `/treatments/${slug}` },
        { name: place.name, href: `/treatments/${slug}/${location}` },
      ]} />
      <h1 className="text-3xl font-bold md:text-4xl">{title}</h1>
      <p className="mt-4 max-w-3xl text-lg text-gray-700">
        {treatment.summary} {clinics.count > 0
          ? `We know of ${plural(clinics.count, 'clinic')} in ${place.name} offering it. Others may too.`
          : `We have not confirmed a clinic in ${place.name} that offers it, though some may.`}
      </p>
      <p className="mt-3"><Link className="text-link" href={`/treatments/${slug}`}>What the treatment involves</Link></p>

      {clinics.count > 0 && <div className="mt-8 grid gap-5 md:grid-cols-2 lg:grid-cols-3">{clinics.results.map((clinic) => <ClinicCard key={clinic.id} clinic={clinic} treatment={treatment} />)}</div>}
      <section className="mt-12">
        <h2 className="section-heading">Published prices in {place.name}</h2>
        {costs && costs.prices.length > 0
          ? <><PriceTable prices={costs.prices} show="clinic" /><PriceNote /></>
          : <p className="text-gray-600">None of these clinics publishes a price for this. Contact clinic for pricing.</p>}
      </section>
      <div className="mt-12"><Faqs faqs={treatment.faqs} /></div>
      <p className="mt-10"><Link className="btn-secondary" href={`/dental-clinics/${location}`}>All dental clinics in {place.name}</Link></p>
    </div>
  );
}
