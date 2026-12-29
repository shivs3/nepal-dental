import type { Metadata } from 'next';
import Link from 'next/link';
import DentistCard from '@/components/clinic/DentistCard';
import JsonLd from '@/components/seo/JsonLd';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import { clock, label } from '@/lib/format';
import { dentistLd, pageMeta } from '@/lib/seo';
import { getData, redirectOrNotFound } from '@/lib/server';
import type { DentistDetail } from '@/types/directory';

type Props = { params: Promise<{ slug: string }> };
const load = (slug: string) => getData<DentistDetail>(`/dentists/${encodeURIComponent(slug)}/`);

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const dentist = await load(slug);
  if (!dentist) return redirectOrNotFound(`/dentists/${slug}`);
  return pageMeta({
    title: `${dentist.full_name}, Dentist${dentist.clinic_city ? ` in ${dentist.clinic_city}` : ''}`,
    description: `${dentist.full_name}${dentist.clinic_name ? ` works at ${dentist.clinic_name}` : ''}. See training, focus and working days.`,
    path: `/dentists/${dentist.slug}`, seo: dentist.seo,
  });
}

export default async function DentistPage({ params }: Props) {
  const { slug } = await params;
  const dentist = await load(slug);
  if (!dentist) return redirectOrNotFound(`/dentists/${slug}`);
  const days = dentist.availabilities.filter((item) => item.is_available);
  return (
    <div className="container-page">
      <JsonLd data={dentistLd(dentist)} />
      <Breadcrumbs items={[{ name: 'Find a dentist', href: '/dentists' }, { name: dentist.full_name, href: `/dentists/${dentist.slug}` }]} />
      <div className="mx-auto max-w-3xl space-y-10">
        <h1 className="text-3xl font-bold">{dentist.full_name}</h1>
        <DentistCard dentist={dentist} />
        {dentist.bio && <section><h2 className="section-heading">About</h2><p className="whitespace-pre-line text-gray-700">{dentist.bio}</p></section>}
        <section>
          <h2 className="section-heading">Training and registration</h2>
          {dentist.qualifications.length > 0
            ? <ul className="space-y-2 text-gray-700">{dentist.qualifications.map((item, index) => <li key={index}><strong>{item.degree}</strong>{item.institution && `, ${item.institution}`}{item.year && ` (${item.year})`}</li>)}</ul>
            : <p className="text-gray-600">No qualifications have been given to us.</p>}
          {dentist.nmcn_number && <p className="mt-3 text-gray-700">Registration number given: {dentist.nmcn_number}</p>}
          <p className="mt-3 text-sm text-gray-600">{dentist.is_verified ? 'We have checked these details.' : 'We have not checked these details yet.'}</p>
          {dentist.languages_spoken.length > 0 && <p className="mt-3 text-gray-700">Speaks {dentist.languages_spoken.map(label).join(', ')}</p>}
        </section>
        {days.length > 0 && <section><h2 className="section-heading">Working days</h2><ul className="space-y-1 text-gray-700">{days.map((item, index) => <li key={index}>{item.day_name}: {clock(item.start_time)} – {clock(item.end_time)}</li>)}</ul></section>}
        {dentist.clinic_slug && (
          <div className="flex flex-wrap gap-3">
            <Link className="btn-primary !px-5 !py-2.5 text-sm" href={`/request-appointment?clinic=${dentist.clinic_slug}`}>Request appointment</Link>
            <Link className="btn-secondary !px-5 !py-2 text-sm" href={`/clinics/${dentist.clinic_slug}`}>See {dentist.clinic_name}</Link>
          </div>
        )}
      </div>
    </div>
  );
}
