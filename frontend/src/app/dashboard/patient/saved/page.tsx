'use client';

import Link from 'next/link';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { State } from '@/components/dashboard/parts';
import { clinicsAPI, errorMessage } from '@/lib/api';

interface Saved { id: string; name: string; slug: string; city: string }

export default function SavedPage() {
  const client = useQueryClient();
  const query = useQuery<Saved[]>({ queryKey: ['saved-clinics-page'], queryFn: () => clinicsAPI.saved().then((r) => r.data.data) });
  const remove = useMutation({
    mutationFn: (id: string) => clinicsAPI.unsave(id),
    onSuccess: () => client.invalidateQueries(),
    onError: (error) => toast.error(errorMessage(error)),
  });
  const clinics = query.data ?? [];
  return (
    <>
      <h1 className="section-heading">Saved clinics</h1>
      <State query={query} empty={clinics.length === 0 && <>Press the heart on a clinic to keep it here. <Link className="text-link" href="/clinics">Find a clinic</Link></>}>
        <ul className="space-y-3">
          {clinics.map((clinic) => (
            <li key={clinic.id} className="card flex flex-wrap items-center justify-between gap-3 p-5">
              <div><Link className="text-link font-semibold" href={`/clinics/${clinic.slug}`}>{clinic.name}</Link><p className="text-sm text-gray-600">{clinic.city}</p></div>
              <button className="btn-ghost text-sm" onClick={() => remove.mutate(clinic.id)} disabled={remove.isPending} aria-label={`Remove ${clinic.name}`}>Remove</button>
            </li>
          ))}
        </ul>
      </State>
    </>
  );
}
