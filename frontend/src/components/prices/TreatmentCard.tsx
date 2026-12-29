import Link from 'next/link';
import { plural, statsText } from '@/lib/format';
import type { TreatmentSummary } from '@/types/directory';

export default function TreatmentCard({ treatment }: { treatment: TreatmentSummary }) {
  return (
    <Link href={`/treatments/${treatment.slug}`} className="card card-hover flex h-full flex-col p-5">
      <h3 className="font-semibold text-gray-900">{treatment.name}</h3>
      {treatment.name_ne && <span lang="ne" className="text-sm text-gray-600">{treatment.name_ne}</span>}
      <span className="mt-2 text-sm text-gray-600">{treatment.summary}</span>
      <span className="mt-auto pt-4 text-sm text-gray-700">
        {treatment.price_stats
          ? <><strong className="text-gray-900">{statsText(treatment.price_stats)}</strong> at {plural(treatment.price_stats.clinics, 'clinic')}</>
          : 'Contact clinics for pricing'}
      </span>
    </Link>
  );
}
