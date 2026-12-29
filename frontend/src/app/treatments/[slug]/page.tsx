import type { Metadata } from 'next';
import Link from 'next/link';
import ClinicCard from '@/components/clinic/ClinicCard';
import PriceTable, { PriceNote } from '@/components/prices/PriceTable';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import Faqs from '@/components/ui/Faqs';
import Markdown from '@/components/ui/Markdown';
import Sources, { EducationNote, ReviewStatus } from '@/components/ui/Sources';
import { day, plural, statsText } from '@/lib/format';
import { pageMeta } from '@/lib/seo';
import { getData, getSitemap, optional, redirectOrNotFound, searchClinics } from '@/lib/server';
import type { LocationSummary, TreatmentDetail } from '@/types/directory';

type Props = { params: Promise<{ slug: string }> };
const load = (slug: string) => getData<TreatmentDetail>(`/directory/treatments/${encodeURIComponent(slug)}/`);

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const item = await load(slug);
  if (!item) return redirectOrNotFound(`/treatments/${slug}`);
  return pageMeta({
    title: `${item.name} in Nepal: Cost, What to Expect and Clinics`,
    description: `${item.summary} ${item.price_stats ? `Published prices run from ${statsText(item.price_stats)}.` : 'See clinics that offer it.'}`,
    path: `/treatments/${item.slug}`, seo: item.seo,
  });
}

export default async function TreatmentPage({ params }: Props) {
  const { slug } = await params;
  const item = await load(slug);
  if (!item) return redirectOrNotFound(`/treatments/${slug}`);
  const [clinics, sitemap, locations] = await Promise.all([
    optional(searchClinics({ treatment: slug, page_size: 6 }, 300), null),
    optional(getSitemap(), null),
    optional(getData<LocationSummary[]>('/directory/locations/'), null),
  ]);
  const places = (sitemap?.treatment_locations ?? []).filter((pair) => pair.treatment === slug)
    .map((pair) => locations?.find((place) => place.slug === pair.location)).filter(Boolean) as LocationSummary[];

  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'Dental treatments', href: '/treatments' }, { name: item.name, href: `/treatments/${slug}` }]} />
      <header className="max-w-3xl">
        <h1 className="text-3xl font-bold md:text-4xl">{item.name}</h1>
        {item.name_ne && <p lang="ne" className="mt-1 text-lg text-gray-600">{item.name_ne}</p>}
        <p className="mt-4 text-lg text-gray-700">{item.summary}</p>
        <div className="mt-3"><ReviewStatus review={item.medical_review} updated={item.updated_at} /></div>
      </header>

      <div className="mt-8 grid gap-10 lg:grid-cols-[1fr_20rem]">
        <div className="min-w-0 space-y-10">
          <Markdown>{item.content}</Markdown>
          <EducationNote />
          <section id="prices" className="scroll-mt-24">
            <h2 className="section-heading">What clinics charge for {item.name.toLowerCase()}</h2>
            {item.prices.length > 0
              ? <><PriceTable prices={item.prices} show="clinic" /><PriceNote /></>
              : <p className="text-gray-600">We have not found a published price yet. Contact clinic for pricing.</p>}
          </section>
          <Faqs faqs={item.faqs} />
          <Sources references={item.references} />
        </div>
        <aside className="space-y-6">
          <div className="card p-5">
            <h2 className="text-lg font-semibold">Published prices</h2>
            {item.price_stats ? (
              <>
                <p className="mt-2 text-2xl font-bold text-gray-900">{statsText(item.price_stats)}</p>
                <p className="mt-1 text-sm text-gray-600">Lowest and highest at {plural(item.price_stats.clinics, 'clinic')}, last checked {day(item.price_stats.last_checked)}. This is not an average for Nepal.</p>
              </>
            ) : <p className="mt-2 text-sm text-gray-600">Contact clinic for pricing.</p>}
            <Link href={`/clinics?treatment=${slug}`} className="btn-primary mt-5 w-full !py-2.5 text-sm">Find a clinic</Link>
          </div>
          {places.length > 0 && (
            <nav aria-label="By place" className="card p-5">
              <h2 className="text-lg font-semibold">By place</h2>
              <ul className="mt-3 space-y-2 text-sm">{places.map((place) => <li key={place.slug}><Link className="text-link" href={`/treatments/${slug}/${place.slug}`}>{item.name} in {place.name}</Link></li>)}</ul>
            </nav>
          )}
          {item.articles.length > 0 && (
            <nav aria-label="Related articles" className="card p-5">
              <h2 className="text-lg font-semibold">Read more</h2>
              <ul className="mt-3 space-y-2 text-sm">{item.articles.map((post) => <li key={post.slug}><Link className="text-link" href={`/blog/${post.slug}`}>{post.title}</Link></li>)}</ul>
            </nav>
          )}
        </aside>
      </div>

      {clinics && clinics.count > 0 && (
        <section className="mt-14">
          <h2 className="section-heading">Clinics that offer {item.name.toLowerCase()}</h2>
          <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">{clinics.results.map((clinic) => <ClinicCard key={clinic.id} clinic={clinic} treatment={item} />)}</div>
          {clinics.count > clinics.results.length && <Link className="btn-secondary mt-6" href={`/clinics?treatment=${slug}`}>See all {clinics.count}</Link>}
        </section>
      )}
    </div>
  );
}
