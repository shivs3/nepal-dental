'use client';

import { usePathname, useRouter, useSearchParams } from 'next/navigation';
import { useMemo } from 'react';
import ClinicMap from '@/components/clinic/ClinicMap';
import type { ClinicSummary } from '@/types/directory';

export function toPins(clinics: Pick<ClinicSummary, 'slug' | 'name' | 'latitude' | 'longitude' | 'address' | 'city'>[]) {
  return clinics.filter((clinic) => clinic.latitude && clinic.longitude).map((clinic) => ({
    slug: clinic.slug, name: clinic.name, detail: clinic.address || clinic.city,
    latitude: Number(clinic.latitude), longitude: Number(clinic.longitude),
  }));
}

export default function ResultsMap({ clinics }: { clinics: ClinicSummary[] }) {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const pins = useMemo(() => toPins(clinics), [clinics]);
  const missing = clinics.length - pins.length;

  return (
    <div className="mb-6">
      <div className="h-[28rem]">
        <ClinicMap
          pins={pins}
          onSearchArea={(lat, lng, radius) => {
            const next = new URLSearchParams(params);
            ['location', 'city', 'page'].forEach((key) => next.delete(key));
            next.set('lat', lat); next.set('lng', lng); next.set('radius_km', String(radius));
            router.push(`${pathname}?${next}`);
          }}
        />
      </div>
      {missing > 0 && (
        <p className="mt-2 text-sm text-gray-600">
          {missing} of the clinics listed below {missing === 1 ? 'is' : 'are'} not on the map because we do not have an exact position.
        </p>
      )}
    </div>
  );
}
