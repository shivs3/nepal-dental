'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Loader2, LocateFixed } from 'lucide-react';
import ClinicCard from '@/components/clinic/ClinicCard';
import { clinicsAPI, errorMessage } from '@/lib/api';
import { currentPosition } from '@/lib/position';
import type { ClinicSummary } from '@/types/directory';

export default function NearbyClinics() {
  const [clinics, setClinics] = useState<ClinicSummary[] | null>(null);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);

  const find = async () => {
    setBusy(true); setNote('');
    const position = await currentPosition();
    if ('error' in position) { setNote(position.error); setBusy(false); return; }
    try {
      const { data } = await clinicsAPI.list({ ...position, sort: 'nearest', page_size: 3 });
      setClinics(data.results);
      if (data.results.length === 0) setNote('We do not list a clinic near you yet.');
    } catch (error) {
      setNote(errorMessage(error));
    }
    setBusy(false);
  };

  return (
    <div>
      {clinics && clinics.length > 0 ? (
        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">{clinics.map((clinic) => <ClinicCard key={clinic.id} clinic={clinic} />)}</div>
      ) : (
        <div className="card flex flex-col items-start gap-4 p-6 sm:flex-row sm:items-center">
          <button type="button" onClick={find} disabled={busy} className="btn-primary !px-5 !py-2.5 text-sm">
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <LocateFixed className="h-4 w-4" />} Use my location
          </button>
          <p className="text-sm text-gray-700" role="status">
            {note || 'Your browser asks before sharing it, and we do not save it.'}{' '}
            You can also <Link href="/dental-clinics" className="text-link">choose a city</Link>.
          </p>
        </div>
      )}
    </div>
  );
}
