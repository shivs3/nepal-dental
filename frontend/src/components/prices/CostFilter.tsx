'use client';

import { useRouter } from 'next/navigation';
import type { Named } from '@/types/directory';

export default function CostFilter({ treatments, locations, treatment, location }: {
  treatments: Named[]; locations: Named[]; treatment: string; location: string;
}) {
  const router = useRouter();
  const go = (change: { treatment?: string; location?: string }) => {
    const next = { treatment, location, ...change };
    const params = new URLSearchParams(Object.entries(next).filter(([, value]) => value));
    router.push(`/dental-cost-guide?${params}`, { scroll: false });
  };
  return (
    <div className="mb-5 grid gap-4 sm:max-w-xl sm:grid-cols-2">
      <label><span className="field-label">Treatment</span>
        <select className="input-field !py-2.5" value={treatment} onChange={(event) => go({ treatment: event.target.value })}>
          <option value="">All treatments</option>
          {treatments.map((item) => <option key={item.slug} value={item.slug}>{item.name}</option>)}
        </select>
      </label>
      <label><span className="field-label">City</span>
        <select className="input-field !py-2.5" value={location} onChange={(event) => go({ location: event.target.value })}>
          <option value="">All of Nepal</option>
          {locations.map((item) => <option key={item.slug} value={item.slug}>{item.name}</option>)}
        </select>
      </label>
    </div>
  );
}
