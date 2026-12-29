import type { Metadata } from 'next';
import TreatmentCard from '@/components/prices/TreatmentCard';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import { pageMeta } from '@/lib/seo';
import { getData } from '@/lib/server';
import type { TreatmentSummary } from '@/types/directory';

export const generateMetadata = (): Metadata => pageMeta({
  title: 'Dental Treatments in Nepal: What They Involve and Cost',
  description: 'Plain guides to dental treatments in Nepal, from check-ups and fillings to braces and implants, with the prices clinics publish.',
  path: '/treatments',
});

export default async function TreatmentsPage() {
  const treatments = (await getData<TreatmentSummary[]>('/directory/treatments/')) ?? [];
  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'Dental treatments', href: '/treatments' }]} />
      <h1 className="section-heading">Dental treatments</h1>
      <p className="section-subheading">What each treatment involves, how long it takes, and what clinics in Nepal publish as their price.</p>
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{treatments.map((item) => <TreatmentCard key={item.slug} treatment={item} />)}</div>
    </div>
  );
}
