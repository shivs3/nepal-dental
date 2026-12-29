'use client';

import { useState } from 'react';
import Link from 'next/link';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { State, Status } from '@/components/dashboard/parts';
import { appointmentsAPI, errorMessage } from '@/lib/api';
import { clock, day } from '@/lib/format';

export default function AppointmentsPage() {
  const [page, setPage] = useState(1);
  const client = useQueryClient();
  const query = useQuery({ queryKey: ['appointments', page], queryFn: () => appointmentsAPI.mine(page).then((r) => r.data) });
  const cancel = useMutation({
    mutationFn: (id: string) => appointmentsAPI.cancel(id),
    onSuccess: () => { toast.success('Appointment cancelled'); client.invalidateQueries({ queryKey: ['appointments'] }); client.invalidateQueries({ queryKey: ['patient-dashboard'] }); },
    onError: (error) => toast.error(errorMessage(error)),
  });
  const items = query.data?.results ?? [];
  return (
    <>
      <h1 className="section-heading">Appointments</h1>
      <State query={query} empty={items.length === 0 && <>You have not booked a time here yet. <Link className="text-link" href="/clinics">Find a clinic</Link></>}>
        <ul className="space-y-3">
          {items.map((item) => (
            <li key={item.id} className="card flex flex-wrap items-center justify-between gap-4 p-5">
              <div>
                <p className="font-semibold">{item.clinic_name}</p>
                <p className="text-sm text-gray-600">{day(item.appointment_date)}, {clock(item.appointment_time)}{item.dentist_name && `, ${item.dentist_name}`}{item.service_name && `, ${item.service_name}`}</p>
                <p className="text-xs text-gray-600">Reference {item.booking_reference}</p>
              </div>
              <div className="flex items-center gap-3">
                <Status value={item.status} />
                {['pending', 'confirmed'].includes(item.status) && <button className="btn-ghost text-sm" disabled={cancel.isPending} onClick={() => { if (window.confirm(`Cancel your appointment at ${item.clinic_name}?`)) cancel.mutate(item.id); }}>Cancel</button>}
              </div>
            </li>
          ))}
        </ul>
        {(query.data?.total_pages ?? 1) > 1 && (
          <div className="mt-6 flex items-center gap-4">
            <button className="btn-ghost" disabled={page === 1} onClick={() => setPage(page - 1)}>Newer</button>
            <button className="btn-ghost" disabled={page >= query.data!.total_pages} onClick={() => setPage(page + 1)}>Older</button>
          </div>
        )}
      </State>
    </>
  );
}
