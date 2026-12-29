import Link from 'next/link';
import { Clock, MapPin, Star } from 'lucide-react';
import type { ClinicSummary } from '@/types/directory';
import { money, plural } from '@/lib/format';
import ClinicLogo from './ClinicLogo';
import SaveButton from './SaveButton';
import TrackedLink from './TrackedLink';
import VerificationBadge from './VerificationBadge';

export function Rating({ value, count }: { value: string; count: number }) {
  if (count === 0) return <span className="text-gray-600">No reviews yet</span>;
  return (
    <span className="inline-flex items-center gap-1 text-gray-700">
      <Star className="h-4 w-4 fill-amber-400 text-amber-400" aria-hidden />
      <strong>{Number(value).toFixed(1)}</strong> from {plural(count, 'review')}
    </span>
  );
}

export default function ClinicCard({ clinic, treatment }: { clinic: ClinicSummary; treatment?: { name: string; slug: string } | null }) {
  const place = [...new Set([clinic.area, clinic.city].filter(Boolean))].join(', ');
  const where = clinic.address && place && !clinic.address.toLowerCase().includes(clinic.city.toLowerCase())
    ? `${clinic.address}, ${place}` : clinic.address || place;
  const request = `/request-appointment?clinic=${clinic.slug}${treatment ? `&treatment=${treatment.slug}` : ''}`;
  return (
    <article className="card relative flex h-full flex-col p-5">
      <div className="flex items-start gap-4">
        <ClinicLogo name={clinic.name} url={clinic.logo_url} />
        <div className="min-w-0 flex-1">
          <h3 className="text-base font-semibold leading-snug text-gray-900">
            <Link href={`/clinics/${clinic.slug}`} className="after:absolute after:inset-0 hover:text-primary-700">{clinic.name}</Link>
          </h3>
          <p className="mt-1 flex gap-1.5 text-sm text-gray-600">
            <MapPin className="mt-0.5 h-4 w-4 flex-none text-gray-400" aria-hidden />
            <span className="line-clamp-2">
              {where || 'Address not given'}{clinic.distance_km !== null && ` · ${clinic.distance_km} km away`}
            </span>
          </p>
        </div>
        <div className="relative z-10 -mr-2 -mt-2"><SaveButton id={clinic.id} name={clinic.name} /></div>
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        <VerificationBadge status={clinic.verification_status} />
        {clinic.is_open_now !== null && (
          <span className={`badge gap-1 ${clinic.is_open_now ? 'bg-primary-100 text-primary-800' : 'bg-gray-100 text-gray-700'}`}>
            <Clock className="h-3.5 w-3.5" aria-hidden /> {clinic.is_open_now ? 'Open now' : 'Closed now'}
          </span>
        )}
        {clinic.is_emergency_available && <span className="badge-error">Emergency care</span>}
      </div>

      {clinic.treatments.length > 0 && (
        <p className="mt-3 line-clamp-2 text-sm text-gray-600">{clinic.treatments.map((item) => item.name).join(', ')}</p>
      )}

      <div className="mt-auto pt-4">
        <div className="flex flex-wrap items-baseline justify-between gap-2 text-sm">
          <Rating value={clinic.average_rating} count={clinic.total_reviews} />
          <span className="text-gray-700">
            {clinic.lowest_price
              ? <>{treatment ? treatment.name : 'Prices'} from <strong>{money(clinic.lowest_price)}</strong></>
              : 'Contact clinic for pricing'}
          </span>
        </div>
        <div className="relative z-10 mt-4 flex gap-2">
          <Link href={request} className="btn-primary flex-1 !px-3 !py-2.5 text-sm">Request appointment</Link>
          {clinic.phone && (
            <TrackedLink event="phone_click" clinic={clinic.slug} href={`tel:${clinic.phone}`} className="btn-secondary !px-4 !py-2 text-sm" aria-label={`Call ${clinic.name}`}>Call</TrackedLink>
          )}
        </div>
      </div>
    </article>
  );
}
