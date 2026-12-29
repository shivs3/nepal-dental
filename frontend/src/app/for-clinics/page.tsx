import type { Metadata } from 'next';
import Link from 'next/link';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import { pageMeta } from '@/lib/seo';

export const generateMetadata = async (): Promise<Metadata> => pageMeta({
  title: 'For Dental Clinics', path: '/for-clinics',
  description: 'Add your dental clinic to NepalDental, claim an existing page, correct its details or ask us to remove it. Listing is free.',
});

const OPTIONS = [
  { kind: 'new', title: 'Add a clinic', text: 'Your clinic is not listed yet. Send its name, address, phone number, hours and treatments.' },
  { kind: 'claim', title: 'Claim your clinic’s page', text: 'The clinic is already listed and you work there or own it.' },
  { kind: 'update', title: 'Correct a page', text: 'Something is wrong or out of date, such as hours, prices or a phone number.' },
  { kind: 'removal', title: 'Remove a page', text: 'The clinic has closed, or you do not want it listed.' },
];

export default function ForClinicsPage() {
  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'For clinics', href: '/for-clinics' }]} />
      <h1 className="section-heading">For dental clinics</h1>
      <p className="section-subheading">Listing is free. Clinics cannot pay for a higher position in search.</p>
      <div className="grid gap-5 md:grid-cols-2">
        {OPTIONS.map((item) => (
          <Link key={item.kind} href={`/for-clinics/register?kind=${item.kind}`} className="card card-hover block p-6">
            <h2 className="text-xl font-semibold text-primary-800">{item.title}</h2>
            <p className="mt-2 text-gray-700">{item.text}</p>
          </Link>
        ))}
      </div>
      <section className="mt-12 max-w-3xl">
        <h2 className="section-heading">What happens next</h2>
        <ol className="list-decimal space-y-3 pl-5 text-gray-700">
          <li>We check what you sent, and may call the clinic’s listed number to confirm it.</li>
          <li>Nothing is published or changed until a person on our side approves it.</li>
          <li>If you are signed in with a clinic account when you add or claim a clinic, that account can see its appointment requests once we approve.</li>
        </ol>
        <p className="mt-6 text-gray-700">
          <Link className="text-link" href="/register?role=clinic_owner">Create a clinic account</Link> or <Link className="text-link" href="/login?next=/for-clinics">sign in</Link> first if you want to manage requests here. You do not need an account to correct a page.
        </p>
      </section>
    </div>
  );
}
