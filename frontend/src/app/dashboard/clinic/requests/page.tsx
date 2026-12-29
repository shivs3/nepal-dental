'use client';

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { State, when } from '@/components/dashboard/parts';
import { directoryAPI, errorMessage } from '@/lib/api';
import { clock, day } from '@/lib/format';
import type { Paginated } from '@/types/directory';

interface Item {
  id: string; reference: string; clinic_name: string; treatment_name: string | null; service_text: string; name: string; phone: string;
  email: string; preferred_date: string | null; preferred_time: string | null; message: string; status: string; created_at: string;
}
const STATUSES = [['contacted', 'Patient contacted'], ['confirmed', 'Time confirmed'], ['declined', 'Declined'], ['closed', 'Closed']];

export default function RequestsPage() {
  const [page, setPage] = useState(1);
  const client = useQueryClient();
  const query = useQuery<Paginated<Item>>({ queryKey: ['owner-requests', page], queryFn: () => directoryAPI.ownerRequests({ page }).then((r) => r.data) });
  const update = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) => directoryAPI.updateOwnerRequest(id, { status }),
    onSuccess: () => { client.invalidateQueries({ queryKey: ['owner-requests'] }); client.invalidateQueries({ queryKey: ['owner-requests-new'] }); },
    onError: (error) => toast.error(errorMessage(error)),
  });
  const items = query.data?.results ?? [];
  return (
    <>
      <h1 className="section-heading">Appointment requests</h1>
      <p className="section-subheading">Call or write to the patient to agree a time. Changing the status here does not send them a message.</p>
      <State query={query} empty={items.length === 0 && 'No requests yet. They appear here when a patient fills in the request form on your page.'}>
        <ul className="space-y-4">
          {items.map((item) => (
            <li key={item.id} className="card p-5">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <h2 className="font-semibold">{item.name}</h2>
                  <p className="text-sm text-gray-600">{item.treatment_name || item.service_text || 'No treatment given'} · {item.clinic_name}</p>
                  <p className="mt-2 text-sm text-gray-800">Wants: {item.preferred_date ? day(item.preferred_date) : 'any day'}{item.preferred_time && /^\d/.test(item.preferred_time) ? `, ${clock(item.preferred_time)}` : ''}</p>
                </div>
                <label className="text-sm text-gray-700">Status
                  <select className="input-field mt-1 !py-2" value={item.status} disabled={update.isPending} onChange={(event) => update.mutate({ id: item.id, status: event.target.value })}>
                    {item.status === 'new' && <option value="new" disabled>New</option>}
                    {STATUSES.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
                  </select>
                </label>
              </div>
              {item.message && <p className="mt-3 whitespace-pre-line rounded-xl bg-gray-50 p-3 text-sm text-gray-800">{item.message}</p>}
              <div className="mt-4 flex flex-wrap items-center gap-4 text-sm">
                <a className="text-link" href={`tel:${item.phone}`}>{item.phone}</a>
                {item.email && <a className="text-link" href={`mailto:${item.email}`}>{item.email}</a>}
                <span className="text-xs text-gray-600">{item.reference}, sent {when(item.created_at)}</span>
              </div>
            </li>
          ))}
        </ul>
        {(query.data?.total_pages ?? 1) > 1 && <div className="mt-6 flex gap-4"><button className="btn-ghost" disabled={page === 1} onClick={() => setPage(page - 1)}>Newer</button><button className="btn-ghost" disabled={page >= query.data!.total_pages} onClick={() => setPage(page + 1)}>Older</button></div>}
      </State>
    </>
  );
}
