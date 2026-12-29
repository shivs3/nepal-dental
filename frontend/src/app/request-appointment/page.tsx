import type { Metadata } from 'next';
import Link from 'next/link';
import AppointmentForm from '@/components/forms/AppointmentForm';
import SearchBox from '@/components/search/SearchBox';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import { pageMeta } from '@/lib/seo';
import { getData, optional } from '@/lib/server';
import type { ClinicDetail, TreatmentSummary } from '@/types/directory';

type Props = { searchParams: Promise<{ clinic?: string; treatment?: string }> };

export const generateMetadata = async ({ searchParams }: Props): Promise<Metadata> => pageMeta({
  title: 'Request a Dental Appointment', path: '/request-appointment', noindex: Boolean((await searchParams).clinic),
  description: 'Choose a dental clinic in Nepal and prepare an appointment request to send by WhatsApp, email or phone.',
});

export default async function RequestPage({ searchParams }: Props) {
  const { clinic: slug = '', treatment = '' } = await searchParams;
  const [clinic, treatments] = await Promise.all([
    slug ? getData<ClinicDetail>(`/clinics/${encodeURIComponent(slug)}/`) : null,
    optional(getData<TreatmentSummary[]>('/directory/treatments/'), null),
  ]);
  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'Request an appointment', href: '/request-appointment' }]} />
      <div className="mx-auto max-w-2xl">
        <h1 className="text-3xl font-bold">{clinic ? `Request an appointment at ${clinic.name}` : 'Request an appointment'}</h1>
        {clinic ? (
          <>
            <p className="mb-6 mt-3 text-gray-700">
              {[clinic.address, clinic.city].filter(Boolean).join(', ')}{' '}
              {clinic.accepts_online_requests && clinic.dentists.length > 0
                && <Link className="text-link" href={`/book?clinic=${clinic.slug}`}>See free times instead</Link>}
            </p>
            <AppointmentForm key={clinic.slug} clinic={{ name: clinic.name, slug: clinic.slug }} treatments={(treatments ?? []).map(({ name, slug: code }) => ({ name, slug: code }))} treatment={treatment} />
          </>
        ) : (
          <>
            <p className="mb-6 mt-3 text-gray-700">
              {slug ? 'We could not find that clinic. ' : ''}First choose a clinic. Search below, then press “Request appointment” beside the clinic you want.
            </p>
            <SearchBox />
          </>
        )}
      </div>
    </div>
  );
}
