'use client';

import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import { State, Status, when } from '@/components/dashboard/parts';
import { dashboardAPI } from '@/lib/api';
import { useAuthStore } from '@/store/auth';

interface Visit { id: string; clinic_name: string; dentist_name: string; scheduled_at: string; status: string; service_name: string | null }
const LINKS = [
  ['/dashboard/patient/appointments', 'Appointments', 'Times booked with clinics here'],
  ['/dashboard/patient/saved', 'Saved clinics', 'Clinics you want to come back to'],
  ['/dashboard/patient/notifications', 'Notifications', 'Messages about your appointments'],
  ['/dashboard/patient/settings', 'Settings', 'Your name, phone and password'],
];

export default function PatientDashboard() {
  const user = useAuthStore((state) => state.user);
  const query = useQuery<{ upcoming_appointments: Visit[] }>({ queryKey: ['patient-dashboard'], queryFn: () => dashboardAPI.patient().then((r) => r.data.data) });
  const visits = query.data?.upcoming_appointments ?? [];
  return (
    <>
      <h1 className="section-heading">Hello{user?.first_name && `, ${user.first_name}`}</h1>
      <section className="mt-6">
        <h2 className="mb-4 text-xl font-semibold">Coming up</h2>
        <State query={query} empty={visits.length === 0 && <>You have no upcoming appointments. <Link className="text-link" href="/clinics">Find a clinic</Link></>}>
          <ul className="space-y-3">
            {visits.map((visit) => (
              <li key={visit.id} className="card flex flex-wrap items-center justify-between gap-3 p-5">
                <div><p className="font-semibold">{visit.clinic_name}</p><p className="text-sm text-gray-600">{when(visit.scheduled_at)}{visit.dentist_name && `, ${visit.dentist_name}`}</p></div>
                <Status value={visit.status} />
              </li>
            ))}
          </ul>
        </State>
        <p className="mt-3 text-sm text-gray-600">Requests you sent by WhatsApp, email or phone are not shown here.</p>
      </section>
      <nav aria-label="My account" className="mt-10 grid gap-4 sm:grid-cols-2">
        {LINKS.map(([href, title, text]) => <Link key={href} href={href} className="card card-hover block p-5"><span className="block font-semibold text-gray-900">{title}</span><span className="text-sm text-gray-600">{text}</span></Link>)}
      </nav>
    </>
  );
}
