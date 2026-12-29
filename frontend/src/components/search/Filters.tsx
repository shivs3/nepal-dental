'use client';

import { useEffect, useState } from 'react';
import { usePathname, useRouter, useSearchParams } from 'next/navigation';
import { SlidersHorizontal, X } from 'lucide-react';
import type { Named } from '@/types/directory';

export const SORTS: [string, string][] = [
  ['recommended', 'Recommended'], ['nearest', 'Nearest'], ['rating', 'Highest rated'],
  ['lowest_price', 'Lowest price'], ['most_reviewed', 'Most reviewed'], ['recently_verified', 'Recently verified'],
];

const SWITCHES: [string, string][] = [
  ['open_now', 'Open now'], ['weekend', 'Open at weekends'], ['emergency', 'Emergency care'],
  ['verified', 'Verified clinics'], ['has_prices', 'Shows prices'], ['has_whatsapp', 'On WhatsApp'],
  ['has_website', 'Has a website'], ['online_requests', 'Answers requests here'],
];

const FIELDS = ['treatment', 'price_min', 'price_max', 'min_rating', 'min_reviews', 'radius_km', ...SWITCHES.map(([key]) => key)];

/** The filter panel. Choices live in the page address, so a search can be shared or bookmarked. */
export default function Filters({ treatments }: { treatments: Named[] }) {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const [open, setOpen] = useState(false);
  const hasPosition = Boolean(params.get('lat'));
  const active = FIELDS.filter((key) => params.get(key)).length;

  useEffect(() => {
    if (!open) return;
    const close = (event: KeyboardEvent) => event.key === 'Escape' && setOpen(false);
    document.body.style.overflow = 'hidden';
    window.addEventListener('keydown', close);
    return () => { document.body.style.overflow = ''; window.removeEventListener('keydown', close); };
  }, [open]);

  const apply = (form: HTMLFormElement) => {
    const next = new URLSearchParams(params);
    const values = new FormData(form);
    FIELDS.forEach((key) => {
      const value = String(values.get(key) ?? '');
      if (value) next.set(key, value); else next.delete(key);
    });
    next.delete('page');
    router.push(`${pathname}?${next}`, { scroll: false });
  };

  const reset = () => {
    const next = new URLSearchParams(params);
    [...FIELDS, 'page'].forEach((key) => next.delete(key));
    router.push(`${pathname}?${next}`, { scroll: false });
  };

  return (
    <>
      <button type="button" className="chip lg:hidden" onClick={() => setOpen(true)}>
        <SlidersHorizontal className="h-4 w-4" /> Filters{active > 0 && ` (${active})`}
      </button>
      <div className={open ? 'fixed inset-0 z-[60] overflow-y-auto bg-white p-5' : 'hidden lg:block'}>
        <form
          // Starts again from the address whenever it changes, for example with the back button.
          key={params.toString()}
          onSubmit={(event) => { event.preventDefault(); apply(event.currentTarget); setOpen(false); }}
          onChange={(event) => {
            const field = event.target as unknown as HTMLInputElement;
            if (!open && field.type !== 'number') apply(event.currentTarget);
          }}
          className="space-y-6 lg:card lg:p-5"
          aria-label="Filters"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold">Filters</h2>
            <span className="flex items-center gap-3">
              {active > 0 && <button type="button" onClick={reset} className="text-sm text-link">Clear all</button>}
              {open && <button type="button" onClick={() => setOpen(false)} aria-label="Close filters"><X className="h-6 w-6" /></button>}
            </span>
          </div>
          <label className="block">
            <span className="field-label">Treatment</span>
            <select name="treatment" defaultValue={params.get('treatment') ?? ''} className="input-field !py-2.5">
              <option value="">Any treatment</option>
              {treatments.map((item) => <option key={item.slug} value={item.slug}>{item.name}</option>)}
            </select>
          </label>
          {hasPosition && (
            <label className="block">
              <span className="field-label">Distance</span>
              <select name="radius_km" defaultValue={params.get('radius_km') ?? ''} className="input-field !py-2.5">
                <option value="">Any distance</option>
                {[...new Set([2, 5, 10, 25, 50, Number(params.get('radius_km')) || 2])].sort((a, b) => a - b).map((km) => <option key={km} value={km}>Within {km} km</option>)}
              </select>
            </label>
          )}
          <fieldset>
            <legend className="field-label">Price in NPR</legend>
            <div className="flex items-center gap-2">
              <input name="price_min" type="number" min="0" inputMode="numeric" placeholder="From" aria-label="Lowest price" defaultValue={params.get('price_min') ?? ''} className="input-field !px-3 !py-2.5" />
              <input name="price_max" type="number" min="0" inputMode="numeric" placeholder="To" aria-label="Highest price" defaultValue={params.get('price_max') ?? ''} className="input-field !px-3 !py-2.5" />
            </div>
            <p className="mt-1.5 text-xs text-gray-600">Only clinics that publish a price can match.</p>
          </fieldset>
          <div className="grid grid-cols-2 gap-2">
            <label>
              <span className="field-label">Rating</span>
              <select name="min_rating" defaultValue={params.get('min_rating') ?? ''} className="input-field !px-3 !py-2.5">
                <option value="">Any</option><option value="3">3 and up</option><option value="4">4 and up</option><option value="4.5">4.5 and up</option>
              </select>
            </label>
            <label>
              <span className="field-label">Reviews</span>
              <select name="min_reviews" defaultValue={params.get('min_reviews') ?? ''} className="input-field !px-3 !py-2.5">
                <option value="">Any</option><option value="1">1 or more</option><option value="5">5 or more</option><option value="20">20 or more</option>
              </select>
            </label>
          </div>
          <fieldset className="space-y-2.5">
            <legend className="field-label">Show only</legend>
            {SWITCHES.map(([key, text]) => (
              <label key={key} className="flex items-center gap-2.5 text-sm text-gray-700">
                <input type="checkbox" name={key} value="1" defaultChecked={Boolean(params.get(key))} className="h-4 w-4 accent-primary-700" /> {text}
              </label>
            ))}
          </fieldset>
          <button type="submit" className={open ? 'btn-primary w-full' : 'btn-secondary w-full !py-2.5 text-sm'}>{open ? 'Show clinics' : 'Apply price'}</button>
        </form>
      </div>
    </>
  );
}

export function SortSelect() {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const sorts = params.get('lat') ? SORTS : SORTS.filter(([key]) => key !== 'nearest');
  return (
    <label className="flex items-center gap-2 text-sm text-gray-700">
      Sort by
      <select
        value={params.get('sort') ?? 'recommended'}
        onChange={(event) => {
          const next = new URLSearchParams(params);
          next.set('sort', event.target.value); next.delete('page');
          router.push(`${pathname}?${next}`, { scroll: false });
        }}
        className="rounded-xl border border-gray-200 bg-white px-3 py-2 text-gray-800"
      >
        {sorts.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
      </select>
    </label>
  );
}
