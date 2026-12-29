import type { Metadata } from 'next';
import Link from 'next/link';
import { List, Map as MapIcon } from 'lucide-react';
import TrackView from '@/components/analytics/TrackView';
import ClinicCard from '@/components/clinic/ClinicCard';
import Filters, { SortSelect } from '@/components/search/Filters';
import ResultsMap from '@/components/search/ResultsMap';
import SearchBox from '@/components/search/SearchBox';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import Pagination from '@/components/ui/Pagination';
import { money, plural } from '@/lib/format';
import { pageMeta } from '@/lib/seo';
import { getData, optional, searchClinics } from '@/lib/server';
import type { LocationSummary, SearchResponse, TreatmentSummary } from '@/types/directory';

type Props = { searchParams: Promise<Record<string, string | string[] | undefined>> };

async function flat(searchParams: Props['searchParams']) {
  const params = Object.fromEntries(
    Object.entries(await searchParams).map(([key, value]) => [key, Array.isArray(value) ? value[0] : value]).filter(([, value]) => value),
  ) as Record<string, string>;
  // Names used by links to the older version of this page.
  if (params.city && !params.location) params.location = params.city;
  if (params.specialty && !params.q) params.q = params.specialty;
  delete params.city; delete params.specialty;
  if (params.sort === 'distance') params.sort = 'nearest';
  if (params.sort === 'price_asc') params.sort = 'lowest_price';
  return params;
}

export async function generateMetadata({ searchParams }: Props): Promise<Metadata> {
  const { page, ...rest } = await flat(searchParams);
  const number = Number(page) > 1 ? Number(page) : 1;
  return pageMeta({
    title: `Find Dental Clinics in Nepal${number > 1 ? `, page ${number}` : ''}`,
    description: 'Search dental clinics across Nepal by treatment, place, price and opening hours. Compare published prices and send an appointment request.',
    path: number > 1 ? `/clinics?page=${number}` : '/clinics',
    noindex: Object.keys(rest).length > 0,
  });
}

export default async function ClinicsPage({ searchParams }: Props) {
  const params = await flat(searchParams);
  const { map, ...search } = params;
  const showMap = map === '1';
  let problem = '';
  let result: SearchResponse | null = null;
  const [treatments, found, location] = await Promise.all([
    optional(getData<TreatmentSummary[]>('/directory/treatments/'), []),
    searchClinics({ ...search, page_size: showMap ? 100 : 18 }).catch((error: Error) => { problem = error.message; return null; }),
    params.location ? optional(getData<LocationSummary[]>('/directory/locations/'), []) : null,
  ]);
  result = found;
  if (problem && !/answered 400/.test(problem)) throw new Error(problem);

  const interpreted = result?.interpreted;
  const place = interpreted?.location?.name
    ?? location?.find((item) => item.slug === params.location)?.name ?? params.location ?? '';
  const treatment = interpreted?.treatment ?? treatments?.find((item) => item.slug === params.treatment) ?? null;
  const count = result?.count ?? 0;
  const near = params.lat ? ' near you' : '';
  const what = treatment ? `Clinics for ${treatment.name.toLowerCase()}` : 'Dental clinics';
  const heading = `${what}${near || (place ? ` in ${place}` : ' in Nepal')}`;
  const address = (changes: Record<string, string>) => {
    const next = new URLSearchParams({ ...params, ...changes });
    [...next].forEach(([key, value]) => { if (!value) next.delete(key); });
    return `/clinics${next.size ? `?${next}` : ''}`;
  };
  const understood = [
    treatment && params.q && treatment.name,
    interpreted?.location && params.q && !params.location && interpreted.location.name,
    params.q && interpreted?.price_max && `up to ${money(interpreted.price_max)}`,
    params.q && interpreted?.price_min && `from ${money(interpreted.price_min)}`,
  ].filter(Boolean);

  return (
    <div className="container-page">
      <TrackView
        event="clinic_search"
        details={{ treatment: treatment?.slug, location: interpreted?.location?.slug, results: count }}
      />
      <Breadcrumbs items={[{ name: 'Find clinics', href: '/clinics' }]} />
      <h1 className="section-heading">{heading}</h1>
      <SearchBox what={params.q ?? treatment?.name ?? ''} where={place} />

      <div className="mt-8 grid gap-8 lg:grid-cols-[17rem_1fr]">
        <aside><Filters treatments={treatments ?? []} /></aside>
        <section aria-label="Results" className="min-w-0">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
            <p className="text-gray-700" role="status">
              {plural(count, 'clinic')}{understood.length > 0 && <> for: {understood.join(', ')}</>}
            </p>
            <div className="flex items-center gap-3">
              <Link href={address({ map: showMap ? '' : '1', page: '' })} scroll={false} className="chip">
                {showMap ? <><List className="h-4 w-4" /> List only</> : <><MapIcon className="h-4 w-4" /> Map</>}
              </Link>
              <SortSelect />
            </div>
          </div>
          {interpreted?.needs_position && (
            <p className="mb-5 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">
              To list the nearest clinics first, press “Use my location” above or type your city or area.
            </p>
          )}
          {showMap && result && <ResultsMap clinics={result.results} />}
          {result && count > 0 ? (
            <>
              <div className="grid gap-5 md:grid-cols-2 2xl:grid-cols-3">
                {result.results.map((clinic) => <ClinicCard key={clinic.id} clinic={clinic} treatment={treatment} />)}
              </div>
              <Pagination page={result.current_page} pages={result.total_pages} href={(page) => address({ page: page > 1 ? String(page) : '' })} />
              <p className="mt-6 text-sm text-gray-600">
                “Recommended” looks at how complete, recently checked and well reviewed a listing is. Clinics cannot pay for a higher place.
              </p>
            </>
          ) : (
            <NoResults treatment={treatment} place={place} slug={interpreted?.location?.slug} invalid={Boolean(problem)} />
          )}
        </section>
      </div>
    </div>
  );
}

function NoResults({ treatment, place, slug, invalid }: {
  treatment: { name: string; slug: string } | null; place: string; slug?: string; invalid: boolean;
}) {
  return (
    <div className="card p-8">
      <h2 className="text-lg font-semibold">{invalid ? 'We could not use one of those filters' : 'No clinics match this search'}</h2>
      <p className="mt-2 max-w-prose text-gray-600">
        {treatment && !invalid
          ? `We list a clinic for ${treatment.name.toLowerCase()} only when the clinic says it offers it. Others may too, so it is worth asking.`
          : 'Try a wider place, or remove a filter.'}
      </p>
      <div className="mt-5 flex flex-wrap gap-2">
        {treatment && place && <Link className="chip" href={`/clinics?treatment=${treatment.slug}`}>{treatment.name} anywhere in Nepal</Link>}
        {place && slug && <Link className="chip" href={`/clinics?location=${slug}`}>All clinics in {place}</Link>}
        {treatment && <Link className="chip" href={`/treatments/${treatment.slug}`}>About {treatment.name.toLowerCase()}</Link>}
        <Link className="chip" href="/clinics">All clinics</Link>
      </div>
    </div>
  );
}
