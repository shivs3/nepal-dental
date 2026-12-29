import Image from 'next/image';
import Link from 'next/link';
import { BadgeCheck, UserRound } from 'lucide-react';
import type { DentistSummary } from '@/types/directory';
import { label, plural } from '@/lib/format';

export default function DentistCard({ dentist }: { dentist: DentistSummary }) {
  return (
    <article className="card relative flex gap-4 p-5">
      {dentist.profile_photo_url
        ? <Image src={dentist.profile_photo_url} alt="" width={72} height={72} className="h-[72px] w-[72px] flex-none rounded-full object-cover" />
        : <span className="flex h-[72px] w-[72px] flex-none items-center justify-center rounded-full bg-primary-100 text-primary-800"><UserRound className="h-8 w-8" aria-hidden /></span>}
      <div className="min-w-0">
        <h3 className="font-semibold text-gray-900"><Link href={`/dentists/${dentist.slug}`} className="after:absolute after:inset-0">{dentist.full_name}</Link></h3>
        {dentist.specializations.length > 0 && <p className="text-sm text-gray-700">{dentist.specializations.map(label).join(', ')}</p>}
        {dentist.qualifications.length > 0 && <p className="text-sm text-gray-600">{dentist.qualifications.map((item) => item.degree).join(', ')}</p>}
        {dentist.clinic_name && <p className="text-sm text-gray-600">{dentist.clinic_name}{dentist.clinic_city && `, ${dentist.clinic_city}`}</p>}
        <p className="mt-1 flex flex-wrap gap-2 text-xs text-gray-600">
          {dentist.is_verified && <span className="badge-primary gap-1"><BadgeCheck className="h-3.5 w-3.5" aria-hidden /> Details checked</span>}
          {Boolean(dentist.experience_years) && <span>{plural(dentist.experience_years!, 'year')} of experience</span>}
        </p>
      </div>
    </article>
  );
}
