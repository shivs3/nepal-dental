import Link from 'next/link';
import type { Price } from '@/types/directory';
import { day, priceText } from '@/lib/format';

const consultation = (value: boolean | null) =>
  value === null ? null : value ? 'Consultation included' : 'Consultation charged separately';

/** Prices with where they came from and when they were checked. */
export default function PriceTable({ prices, show }: { prices: Price[]; show: 'clinic' | 'treatment' | 'both' }) {
  return (
    <div className="overflow-x-auto rounded-2xl border border-gray-100 bg-white">
      <table className="w-full min-w-[36rem] text-left text-sm">
        <thead className="bg-gray-50 text-gray-700">
          <tr>
            <th scope="col" className="px-4 py-3 font-semibold">{show === 'treatment' ? 'Treatment' : 'Clinic'}</th>
            <th scope="col" className="px-4 py-3 font-semibold">Price</th>
            <th scope="col" className="px-4 py-3 font-semibold">Source</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {prices.map((price) => (
            <tr key={price.id} className="align-top">
              <td className="px-4 py-3">
                {show !== 'treatment' ? (
                  <><Link href={`/clinics/${price.clinic_slug}`} className="font-medium text-link">{price.clinic_name}</Link><span className="block text-gray-600">{price.clinic_city}</span></>
                ) : (
                  <Link href={`/treatments/${price.treatment_slug}`} className="font-medium text-link">{price.treatment}</Link>
                )}
                {show === 'both' && <span className="mt-1 block font-medium text-gray-800">{price.treatment}</span>}
                {price.label && price.label !== price.treatment && <span className="block text-gray-700">{price.label}</span>}
                {[price.conditions, consultation(price.consultation_included)].filter(Boolean).map((note) => (
                  <span key={note} className="block text-xs text-gray-600">{note}</span>
                ))}
              </td>
              <td className="px-4 py-3">
                <span className="whitespace-nowrap font-semibold tabular-nums text-gray-900">{priceText(price) ?? 'Contact clinic for pricing'}</span>
                <span className="block text-xs text-gray-600">{price.is_confirmed ? 'Confirmed by the clinic' : 'Published, not confirmed with the clinic'}</span>
              </td>
              <td className="px-4 py-3 text-gray-700">
                {price.source_url
                  ? <a href={price.source_url} target="_blank" rel="noopener noreferrer nofollow" className="text-link">{price.source_label}</a>
                  : price.source_label}
                {price.verified_on && <span className="block text-xs text-gray-600">Checked {day(price.verified_on)}</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function PriceNote() {
  return (
    <p className="mt-3 text-sm text-gray-600">
      Prices are for guidance. The clinic decides the final cost after an examination, so confirm it before treatment starts.
    </p>
  );
}
