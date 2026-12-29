import type { Metadata } from 'next';
import Link from 'next/link';
import DentistCard from '@/components/clinic/DentistCard';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import Pagination from '@/components/ui/Pagination';
import { pageMeta } from '@/lib/seo';
import { getPage, optional } from '@/lib/server';
import type { DentistSummary } from '@/types/directory';

type Props = { searchParams: Promise<{ page?: string; q?: string }> };
const pageOf = (value?: string) => Math.max(1, Math.floor(Number(value)) || 1);

export async function generateMetadata({ searchParams }: Props): Promise<Metadata> {
  const { page, q } = await searchParams;
  const dentists = await optional(getPage<DentistSummary>('/dentists/'), null);
  return pageMeta({
    title: 'Find a Dentist in Nepal', path: pageOf(page) > 1 ? `/dentists?page=${pageOf(page)}` : '/dentists',
    description: 'Dentists in Nepal with their clinic, training and working days, as confirmed by the clinic or dentist.',
    noindex: Boolean(q) || !dentists?.count,
  });
}

export default async function DentistsPage({ searchParams }: Props) {
  const { page: raw, q = '' } = await searchParams;
  const page = pageOf(raw);
  const dentists = await getPage<DentistSummary>('/dentists/', { page, search: q.slice(0, 100), page_size: 18 });
  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'Find a dentist', href: '/dentists' }]} />
      <h1 className="section-heading">Find a dentist</h1>
      <p className="section-subheading">We list a dentist only when the dentist or their clinic gives us the details.</p>
      {(dentists.count > 0 || q) && (
        <form className="mb-8 flex max-w-xl gap-3" role="search">
          <input name="q" defaultValue={q} aria-label="Dentist’s name" placeholder="Dentist’s name" className="input-field" />
          <button className="btn-primary !px-6">Search</button>
        </form>
      )}
      {dentists.results.length > 0
        ? <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">{dentists.results.map((item) => <DentistCard key={item.id} dentist={item} />)}</div>
        : (
          <div className="card max-w-2xl p-6 text-gray-700">
            <p>{q ? 'No dentist matches that name.' : 'No dentists have been added yet. You can search for a clinic and ask who works there.'}</p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link className="btn-primary !px-5 !py-2.5 text-sm" href="/clinics">Find a clinic</Link>
              <Link className="btn-secondary !px-5 !py-2 text-sm" href="/for-clinics">Add your clinic’s dentists</Link>
            </div>
          </div>
        )}
      <Pagination page={page} pages={dentists.total_pages} href={(number) => `/dentists?${new URLSearchParams({ ...(q && { q }), page: String(number) })}`} />
    </div>
  );
}
