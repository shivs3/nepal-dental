import type { Metadata } from 'next';
import ClinicForm, { type Kind } from '@/components/forms/ClinicForm';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import { pageMeta } from '@/lib/seo';
import { getData, optional } from '@/lib/server';
import type { ClinicDetail, TreatmentSummary } from '@/types/directory';

const TITLES: Record<Kind, string> = {
  new: 'Add a dental clinic', claim: 'Claim a clinic’s page', update: 'Correct a clinic’s page', removal: 'Ask us to remove a clinic',
};
type Props = { searchParams: Promise<{ kind?: string; clinic?: string }> };
const kindOf = (value = 'new'): Kind => (value in TITLES ? value as Kind : 'new');

export async function generateMetadata({ searchParams }: Props): Promise<Metadata> {
  const { kind, clinic } = await searchParams;
  return pageMeta({
    title: TITLES[kindOf(kind)], path: '/for-clinics/register', noindex: Boolean(clinic) || kindOf(kind) !== 'new',
    description: 'Send your dental clinic’s details to NepalDental. We check everything before it is published.',
  });
}

export default async function RegisterClinicPage({ searchParams }: Props) {
  const { kind: raw, clinic: slug } = await searchParams;
  const kind = kindOf(raw);
  const [clinic, treatments] = await Promise.all([
    slug && kind !== 'new' ? getData<ClinicDetail>(`/clinics/${encodeURIComponent(slug)}/`) : null,
    optional(getData<TreatmentSummary[]>('/directory/treatments/'), null),
  ]);
  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'For clinics', href: '/for-clinics' }, { name: TITLES[kind], href: '/for-clinics/register' }]} />
      <div className="mx-auto max-w-3xl">
        <h1 className="mb-6 text-3xl font-bold">{TITLES[kind]}</h1>
        <ClinicForm key={`${kind}-${slug ?? ''}`} kind={kind} initial={clinic && { name: clinic.name, slug: clinic.slug }}
          treatments={(treatments ?? []).map(({ name, slug: code }) => ({ name, slug: code }))} />
      </div>
    </div>
  );
}
