import type { Metadata } from 'next';
import Link from 'next/link';
import CostFilter from '@/components/prices/CostFilter';
import PriceTable, { PriceNote } from '@/components/prices/PriceTable';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import { day, plural, statsText } from '@/lib/format';
import { pageMeta } from '@/lib/seo';
import { getData, optional } from '@/lib/server';
import type { LocationSummary, Price, TreatmentSummary } from '@/types/directory';

type Props = { searchParams: Promise<{ treatment?: string; location?: string }> };

export async function generateMetadata({ searchParams }: Props): Promise<Metadata> {
  const { treatment, location } = await searchParams;
  return pageMeta({
    title: 'Dental Treatment Costs in Nepal: Published Clinic Prices',
    description: 'Compare what dental clinics in Nepal publish for check-ups, fillings, root canals, braces, implants and more, with the source and date of every price.',
    path: '/dental-cost-guide', noindex: Boolean(treatment || location),
  });
}

export default async function CostGuidePage({ searchParams }: Props) {
  const { treatment = '', location = '' } = await searchParams;
  const [costs, locations] = await Promise.all([
    getData<{ prices: Price[]; treatments: TreatmentSummary[] }>('/directory/costs/', { treatment, location }),
    optional(getData<LocationSummary[]>('/directory/locations/'), null),
  ]);
  const treatments = costs?.treatments ?? [];
  const prices = costs?.prices ?? [];
  const chosen = treatments.find((item) => item.slug === treatment);
  const place = locations?.find((item) => item.slug === location);
  const cities = (locations ?? []).filter((item) => item.kind === 'city' && item.clinic_count > 0).sort((a, b) => a.name.localeCompare(b.name));

  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'Dental cost guide', href: '/dental-cost-guide' }]} />
      <h1 className="text-3xl font-bold md:text-4xl">What dental treatment costs in Nepal</h1>
      <p className="mt-4 max-w-3xl text-lg text-gray-700">
        Every price here was published by a clinic or given to us by one. We show where it came from and when we checked it,
        and we do not estimate prices for clinics that have not given any.
      </p>

      <section className="mt-10" aria-labelledby="ranges">
        <h2 id="ranges" className="section-heading">Lowest and highest published price</h2>
        <div className="overflow-x-auto rounded-2xl border border-gray-100 bg-white">
          <table className="w-full min-w-[34rem] text-left text-sm">
            <thead className="bg-gray-50 text-gray-700"><tr><th scope="col" className="px-4 py-3">Treatment</th><th scope="col" className="px-4 py-3">Published range</th><th scope="col" className="px-4 py-3">Based on</th></tr></thead>
            <tbody className="divide-y divide-gray-100">
              {treatments.map((item) => (
                <tr key={item.slug}>
                  <th scope="row" className="px-4 py-3 font-medium"><Link className="text-link" href={`/treatments/${item.slug}`}>{item.name}</Link></th>
                  <td className="px-4 py-3 tabular-nums text-gray-900">{item.price_stats ? statsText(item.price_stats) : 'Contact clinic for pricing'}</td>
                  <td className="px-4 py-3 text-gray-600">{item.price_stats ? `${plural(item.price_stats.clinics, 'clinic')}, checked ${day(item.price_stats.last_checked)}` : 'No published price yet'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-sm text-gray-600">These ranges come from few clinics, so they are not averages for the country.</p>
      </section>

      <section className="mt-12" id="compare" aria-labelledby="compare-heading">
        <h2 id="compare-heading" className="section-heading">
          Compare clinics{chosen ? ` for ${chosen.name.toLowerCase()}` : ''}{place ? ` in ${place.name}` : ''}
        </h2>
        <CostFilter treatments={treatments} locations={cities} treatment={treatment} location={location} />
        {prices.length > 0
          ? <><PriceTable prices={prices} show={chosen ? 'clinic' : 'both'} /><PriceNote /></>
          : (
            <div className="card p-6 text-gray-700">
              No clinic publishes a price for this choice. Contact clinic for pricing.{' '}
              <Link className="text-link" href={`/clinics?${new URLSearchParams({ ...(treatment && { treatment }), ...(location && { location }) })}`}>See clinics</Link>
            </div>
          )}
      </section>
      <p className="mt-10 text-sm text-gray-600">Run a clinic? <Link className="text-link" href="/for-clinics">Send us your prices</Link>.</p>
    </div>
  );
}
