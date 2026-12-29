'use client';

import dynamic from 'next/dynamic';
import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import type { AxiosError } from 'axios';
import { Stat, State, Status, when } from '@/components/dashboard/parts';
import { dashboardAPI, directoryAPI } from '@/lib/api';
import { money } from '@/lib/format';
import type { Named } from '@/types/directory';

const RevenueChart = dynamic(() => import('@/components/dashboard/RevenueChart'), { ssr: false });

interface Data {
  clinic: Named; today_appointments: number; pending_appointments: number; this_month_revenue: string | null;
  total_patients: number; average_rating: number | null; pending_reviews: number;
  recent_appointments: { id: string; patient_name: string | null; dentist_name: string | null; scheduled_at: string; status: string; service_name: string | null }[];
  revenue_chart_data: { date: string; revenue: string }[]; appointment_stats_by_status: { status: string; count: number }[];
}

export default function ClinicDashboard() {
  const query = useQuery<Data, AxiosError>({ queryKey: ['clinic-dashboard'], queryFn: () => dashboardAPI.clinic().then((r) => r.data.data), retry: false });
  const requests = useQuery<number>({ queryKey: ['owner-requests-new'], queryFn: () => directoryAPI.ownerRequests({ status: 'new', page_size: 1 }).then((r) => r.data.count), retry: false });
  const data = query.data;

  if (query.error?.response?.status === 403) {
    return (
      <>
        <h1 className="section-heading">Clinic dashboard</h1>
        <div className="card max-w-2xl p-6 text-gray-700">
          <p>No clinic is linked to this account yet. Add your clinic or claim its page while you are signed in. If you already did, we are still checking it.</p>
          <div className="mt-5 flex flex-wrap gap-3"><Link className="btn-primary !px-5 !py-2.5 text-sm" href="/for-clinics/register?kind=claim">Claim a page</Link><Link className="btn-secondary !px-5 !py-2 text-sm" href="/for-clinics/register?kind=new">Add a clinic</Link></div>
        </div>
      </>
    );
  }
  return (
    <>
      <h1 className="section-heading">{data?.clinic.name ?? 'Clinic dashboard'}</h1>
      <State query={query}>
        {data && (
          <div className="space-y-10">
            <div className="flex flex-wrap gap-3">
              <Link className="btn-primary !px-5 !py-2.5 text-sm" href="/dashboard/clinic/requests">Appointment requests{requests.data ? ` (${requests.data} new)` : ''}</Link>
              <Link className="btn-secondary !px-5 !py-2 text-sm" href={`/clinics/${data.clinic.slug}`}>See the public page</Link>
              <Link className="btn-secondary !px-5 !py-2 text-sm" href={`/for-clinics/register?kind=update&clinic=${data.clinic.slug}`}>Correct the details</Link>
            </div>
            <dl className="grid grid-cols-2 gap-4 lg:grid-cols-4">
              <Stat name="Appointments today" value={data.today_appointments} />
              <Stat name="Waiting for your answer" value={data.pending_appointments} />
              <Stat name="Patients booked here" value={data.total_patients} />
              <Stat name="Patient rating" value={data.average_rating?.toFixed(1) ?? 'None yet'} />
            </dl>
            {data.revenue_chart_data.length > 0 && (
              <section className="card p-6">
                <h2 className="text-xl font-semibold">Payments received here, last 30 days</h2>
                {data.this_month_revenue && <p className="mb-4 text-gray-600">{money(data.this_month_revenue)} this month</p>}
                <RevenueChart rows={data.revenue_chart_data} />
              </section>
            )}
            <section>
              <h2 className="mb-1 text-xl font-semibold">Booked times</h2>
              {data.appointment_stats_by_status.length > 0 && <p className="mb-4 flex flex-wrap gap-3 text-sm text-gray-700">{data.appointment_stats_by_status.map((item) => <span key={item.status}><Status value={item.status} /> {item.count}</span>)}</p>}
              {data.recent_appointments.length === 0 ? <p className="card p-6 text-gray-700">No patient has booked a time through NepalDental yet.</p> : (
                <div className="card overflow-x-auto">
                  <table className="w-full min-w-[36rem] text-sm">
                    <thead><tr className="border-b border-gray-100 text-left text-gray-600">{['Patient', 'Treatment', 'Dentist', 'Time', 'Status'].map((name) => <th key={name} className="px-5 py-3 font-medium">{name}</th>)}</tr></thead>
                    <tbody>{data.recent_appointments.map((item) => <tr key={item.id} className="border-b border-gray-100 last:border-0"><td className="px-5 py-3">{item.patient_name ?? 'Not given'}</td><td className="px-5 py-3">{item.service_name ?? 'Not given'}</td><td className="px-5 py-3">{item.dentist_name ?? 'Not given'}</td><td className="px-5 py-3">{when(item.scheduled_at)}</td><td className="px-5 py-3"><Status value={item.status} /></td></tr>)}</tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        )}
      </State>
    </>
  );
}
