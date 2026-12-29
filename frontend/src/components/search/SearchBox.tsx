'use client';

import { useEffect, useId, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Clock, Hospital, Loader2, LocateFixed, MapPin, Search, Stethoscope } from 'lucide-react';
import { directoryAPI } from '@/lib/api';
import { currentPosition } from '@/lib/position';
import { addRecent, clearRecent, readRecent, recentIsOff, setRecentOff } from '@/lib/recent';
import { cn } from '@/lib/utils';
import type { Suggestion } from '@/types/directory';

type Option = { kind: Suggestion['type'] | 'recent' | 'near'; label: string; value: string };

const ICONS = { treatment: Stethoscope, location: MapPin, clinic: Hospital, recent: Clock, near: LocateFixed };

function useSuggestions(text: string, types: Suggestion['type'][], active: boolean) {
  const [items, setItems] = useState<Option[]>([]);
  const wanted = types.join();
  useEffect(() => {
    if (!active || text.trim().length < 2) {
      setItems([]);
      return;
    }
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const { data } = await directoryAPI.autocomplete(text.trim(), controller.signal);
        setItems(data.data.filter((item) => wanted.includes(item.type)).map((item) => ({ kind: item.type, label: item.label, value: item.value })));
      } catch {
        // Suggestions are a convenience; the search works without them.
      }
    }, 200);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [text, wanted, active]);
  return items;
}

function Combo({ label, placeholder, icon: Icon, text, onText, options, onPick, footer }: {
  label: string; placeholder: string; icon: typeof Search; text: string;
  onText: (value: string) => void; options: (open: boolean) => Option[];
  onPick: (option: Option) => void; footer?: React.ReactNode;
}) {
  const id = useId();
  const [open, setOpen] = useState(false);
  const [index, setIndex] = useState(-1);
  const box = useRef<HTMLDivElement>(null);
  const items = options(open);
  const shown = open && (items.length > 0 || Boolean(footer));

  const pick = (option: Option) => { onPick(option); setOpen(false); setIndex(-1); };

  return (
    <div ref={box} className="relative flex-1" onBlur={(event) => { if (!box.current?.contains(event.relatedTarget)) setOpen(false); }}>
      <label htmlFor={id} className="sr-only">{label}</label>
      <Icon className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-primary-700" aria-hidden />
      <input
        id={id}
        role="combobox"
        aria-expanded={shown}
        aria-controls={`${id}-list`}
        aria-autocomplete="list"
        aria-activedescendant={index >= 0 ? `${id}-${index}` : undefined}
        autoComplete="off"
        maxLength={150}
        className="h-14 w-full rounded-xl border border-gray-200 bg-white pl-12 pr-4 text-gray-900 placeholder-gray-500 focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-300"
        placeholder={placeholder}
        value={text}
        onFocus={() => setOpen(true)}
        onChange={(event) => { onText(event.target.value); setOpen(true); setIndex(-1); }}
        onKeyDown={(event) => {
          if (event.key === 'Escape') setOpen(false);
          else if (event.key === 'ArrowDown' && items.length) { event.preventDefault(); setOpen(true); setIndex((index + 1) % items.length); }
          else if (event.key === 'ArrowUp' && items.length) { event.preventDefault(); setIndex(index <= 0 ? items.length - 1 : index - 1); }
          else if (event.key === 'Enter' && open && index >= 0 && items[index]) { event.preventDefault(); pick(items[index]); }
        }}
      />
      {shown && (
        <div className="absolute inset-x-0 top-full z-30 mt-2 overflow-hidden rounded-xl border border-gray-200 bg-white text-left shadow-soft-lg">
          <ul id={`${id}-list`} role="listbox" aria-label={label}>
            {items.map((item, position) => {
              const ItemIcon = ICONS[item.kind];
              return (
                <li
                  key={`${item.kind}-${item.value}`}
                  id={`${id}-${position}`}
                  role="option"
                  aria-selected={position === index}
                  onMouseDown={(event) => event.preventDefault()}
                  onClick={() => pick(item)}
                  className={cn('flex cursor-pointer items-center gap-3 px-4 py-3 text-sm text-gray-800 hover:bg-primary-50', position === index && 'bg-primary-50')}
                >
                  <ItemIcon className="h-4 w-4 flex-none text-gray-500" aria-hidden />
                  <span className="truncate">{item.label}</span>
                </li>
              );
            })}
          </ul>
          {footer}
        </div>
      )}
    </div>
  );
}

export default function SearchBox({ what = '', where = '' }: {
  what?: string; where?: string;
}) {
  const router = useRouter();
  const [text, setText] = useState(what);
  const [treatment, setTreatment] = useState('');
  const [place, setPlace] = useState(where);
  const [placeSlug, setPlaceSlug] = useState('');
  const [recent, setRecent] = useState<string[]>([]);
  const [off, setOff] = useState(false);
  const [locating, setLocating] = useState(false);
  const [note, setNote] = useState('');

  useEffect(() => { setRecent(readRecent()); setOff(recentIsOff()); }, []);
  useEffect(() => { setText(what); setPlace(where); setTreatment(''); setPlaceSlug(''); }, [what, where]);

  const whatItems = useSuggestions(text, ['treatment', 'clinic'], text !== what);
  const whereItems = useSuggestions(place, ['location'], place !== where);

  const go = (params: Record<string, string>) => {
    const search = new URLSearchParams(Object.entries(params).filter(([, value]) => value));
    router.push(`/clinics?${search}`);
  };

  const submit = (event?: React.FormEvent) => {
    event?.preventDefault();
    const typed = text.trim();
    if (typed) { addRecent(typed); setRecent(readRecent()); }
    go({
      ...(treatment ? { treatment } : { q: typed }),
      location: placeSlug || place.trim(),
    });
  };

  const nearMe = async () => {
    setLocating(true);
    setNote('');
    const result = await currentPosition();
    setLocating(false);
    if ('error' in result) return setNote(result.error);
    go({ ...(treatment ? { treatment } : { q: text.trim() }), lat: result.lat, lng: result.lng, sort: 'nearest' });
  };

  const showRecent = text.trim() === '' && recent.length > 0;

  return (
    <form onSubmit={submit} role="search" className="rounded-2xl bg-white p-3 shadow-soft-lg">
      <div className="flex flex-col gap-3 md:flex-row">
        <Combo
          label="Treatment or clinic name"
          placeholder="Treatment or clinic name"
          icon={Search}
          text={text}
          onText={(value) => { setText(value); setTreatment(''); }}
          options={() => (showRecent ? recent.map((item) => ({ kind: 'recent' as const, label: item, value: item })) : whatItems)}
          onPick={(option) => {
            if (option.kind === 'clinic') router.push(`/clinics/${option.value}`);
            else { setText(option.label); setTreatment(option.kind === 'treatment' ? option.value : ''); }
          }}
          footer={text.trim() === '' && (recent.length > 0 || off) ? (
            <p className="flex justify-between gap-4 border-t border-gray-100 px-4 py-2 text-xs text-gray-600">
              <span>{off ? 'Recent searches are off.' : 'Kept only in this browser.'}</span>
              <span className="flex gap-3">
                {!off && <button type="button" className="underline" onClick={() => { clearRecent(); setRecent([]); }}>Clear</button>}
                <button type="button" className="underline" onClick={() => { setRecentOff(!off); setOff(!off); setRecent([]); }}>
                  {off ? 'Turn on' : 'Turn off'}
                </button>
              </span>
            </p>
          ) : undefined}
        />
        <Combo
          label="City, area or district"
          placeholder="City, area or district"
          icon={MapPin}
          text={place}
          onText={(value) => { setPlace(value); setPlaceSlug(''); }}
          options={() => whereItems}
          onPick={(option) => { setPlace(option.label.split(',')[0]); setPlaceSlug(option.value); }}
        />
        <button type="submit" className="btn-primary h-14 md:px-8">Search</button>
      </div>
      <div className="flex flex-wrap items-center gap-x-3 px-1 pt-3 text-sm">
        <button type="button" onClick={nearMe} disabled={locating} className="inline-flex items-center gap-1.5 font-medium text-primary-700 hover:underline">
          {locating ? <Loader2 className="h-4 w-4 animate-spin" /> : <LocateFixed className="h-4 w-4" />} Use my location
        </button>
        <span className="text-gray-600" role="status">{note || 'Your browser asks first. We do not save your position.'}</span>
      </div>
    </form>
  );
}
