import type { Metadata } from 'next';
import { redirect } from 'next/navigation';
import BookingForm from '@/components/booking/BookingForm';
import { getData } from '@/lib/server';
import type { ClinicDetail } from '@/types/directory';

export const metadata: Metadata = { title: 'Choose a time', robots: { index: false } };

/** For clinics that keep a calendar here. All others take a request instead. */
export default async function BookPage({ searchParams }: { searchParams: Promise<{ clinic?: string }> }) {
  const { clinic: slug = '' } = await searchParams;
  const clinic = slug ? await getData<ClinicDetail>(`/clinics/${encodeURIComponent(slug)}/`) : null;
  if (!clinic?.accepts_online_requests || clinic.dentists.length === 0) {
    redirect(clinic ? `/request-appointment?clinic=${clinic.slug}` : '/request-appointment');
  }
  const { id, name, services, dentists } = clinic;
  return (
    <div className="container-page pt-8">
      <div className="mx-auto max-w-2xl">
        <h1 className="mb-6 text-3xl font-bold">Choose a time at {name}</h1>
        <BookingForm clinic={{ id, name, slug: clinic.slug, services, dentists }} />
      </div>
    </div>
  );
}
