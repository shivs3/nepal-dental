import type { Metadata } from 'next';
import Link from 'next/link';
import { Phone } from 'lucide-react';
import ClinicCard from '@/components/clinic/ClinicCard';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import { pageMeta } from '@/lib/seo';
import { getPage, optional, searchClinics } from '@/lib/server';

interface EmergencyClinic {
  id: number; clinic_slug: string; clinic_name: string; clinic_city: string; clinic_address: string;
  clinic_phone: string; emergency_phone: string; is_24_hours: boolean;
}

export const generateMetadata = async (): Promise<Metadata> => pageMeta({
  title: 'Dental Emergency in Nepal: What to Do and Who to Call', path: '/emergency',
  description: 'When a dental problem needs hospital care, what to do first, and clinics in Nepal that say they see dental emergencies.',
});

export default async function EmergencyPage() {
  const [lines, listed] = await Promise.all([
    optional(getPage<EmergencyClinic>('/emergency/clinics/'), null),
    optional(searchClinics({ emergency: 1, page_size: 6 }, 300), null),
  ]);
  const clinics = listed?.results ?? [];
  const direct = lines?.results ?? [];
  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'Dental emergency', href: '/emergency' }]} />
      <h1 className="section-heading">Dental emergency</h1>
      <section className="rounded-2xl border border-red-200 bg-red-50 p-6">
        <h2 className="text-xl font-bold text-red-800">Go to a hospital now if there is</h2>
        <ul className="mt-3 list-disc space-y-1 pl-5 text-gray-800">
          <li>trouble breathing or swallowing</li>
          <li>swelling that is spreading to the eye, neck or floor of the mouth</li>
          <li>bleeding that does not stop with firm pressure</li>
          <li>a head injury, or a jaw that may be broken</li>
          <li>fever with swelling in the face, and feeling very unwell</li>
        </ul>
        <a href="tel:102" className="mt-5 inline-flex items-center gap-2 rounded-xl bg-red-700 px-6 py-3 font-semibold text-white hover:bg-red-800"><Phone className="h-5 w-5" aria-hidden /> Call 102 for an ambulance</a>
      </section>
      <section className="mt-10 max-w-3xl">
        <h2 className="section-heading">A knocked-out adult tooth</h2>
        <p className="text-gray-700">Hold it by the white part, not the root. If it is dirty, rinse it briefly in milk or clean water. Put it back in its place if you can, or keep it in milk, and see a dentist at once. Do not put a baby tooth back.</p>
        <p className="mt-4"><Link className="text-link" href="/blog/dental-emergency-what-to-do">Read the full guide, with its sources</Link></p>
      </section>
      <section className="mt-10">
        <h2 className="section-heading">Clinics that say they see emergencies</h2>
        <p className="mb-5 text-gray-700">Call before you travel. We cannot promise that a clinic is open or can see you now.</p>
        {direct.length > 0 && (
          <ul className="mb-6 grid gap-4 md:grid-cols-2">
            {direct.map((item) => {
              const phone = item.emergency_phone || item.clinic_phone;
              return (
                <li key={item.id} className="card p-5">
                  <Link className="text-link font-semibold" href={`/clinics/${item.clinic_slug}`}>{item.clinic_name}</Link>
                  <p className="text-sm text-gray-600">{[item.clinic_address, item.clinic_city].filter(Boolean).join(', ')}{item.is_24_hours && '. States it is open 24 hours.'}</p>
                  {phone && <a className="btn-primary mt-3 !px-4 !py-2 text-sm" href={`tel:${phone.replace(/[^\d+]/g, '')}`}>Call {phone}</a>}
                </li>
              );
            })}
          </ul>
        )}
        {clinics.length > 0
          ? <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">{clinics.map((clinic) => <ClinicCard key={clinic.id} clinic={clinic} />)}</div>
          : direct.length === 0 && <p className="card p-6 text-gray-700">No clinic has told us that it sees emergencies yet. Try a clinic that is open now, or a hospital.</p>}
        <div className="mt-6"><Link className="btn-secondary !px-5 !py-2 text-sm" href="/clinics?open_now=1">Clinics open now</Link></div>
      </section>
    </div>
  );
}
