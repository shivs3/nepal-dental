import type { DayHours, Price, PriceStats } from '@/types/directory';

export const DAYS = [
  { key: 'sun', name: 'Sunday' }, { key: 'mon', name: 'Monday' }, { key: 'tue', name: 'Tuesday' },
  { key: 'wed', name: 'Wednesday' }, { key: 'thu', name: 'Thursday' }, { key: 'fri', name: 'Friday' },
  { key: 'sat', name: 'Saturday' },
];

const symbol = (currency = 'NPR') => currency;

export function money(value: number | string, currency?: string): string {
  return `${symbol(currency)} ${Number(value).toLocaleString('en-IN', { maximumFractionDigits: 0 })}`;
}

/** A price as text, or null when the clinic has not given an amount. */
export function priceText(price: Pick<Price, 'price_min' | 'price_max' | 'price_type' | 'currency' | 'unit'>): string | null {
  const { price_min: min, price_max: max, price_type: type, currency } = price;
  const unit = price.unit ? ` ${price.unit}` : '';
  if (min === null && max === null) return null;
  if (min !== null && max !== null && Number(min) !== Number(max)) {
    return `${money(min, currency)} – ${Number(max).toLocaleString('en-IN', { maximumFractionDigits: 0 })}${unit}`;
  }
  if (min === null) return `Up to ${money(max!, currency)}${unit}`;
  return `${type === 'fixed' || max !== null ? '' : 'From '}${money(min, currency)}${unit}`;
}

export function statsText(stats: PriceStats): string {
  return stats.low === stats.high ? money(stats.low) : `${money(stats.low)} – ${stats.high.toLocaleString('en-IN')}`;
}

export function day(value: string | null | undefined): string {
  if (!value) return '';
  return new Date(value).toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Kathmandu',
  });
}

export function clock(value: string): string {
  const [hour, minute] = value.split(':').map(Number);
  return `${hour % 12 || 12}${minute ? `:${String(minute).padStart(2, '0')}` : ''} ${hour >= 12 ? 'pm' : 'am'}`;
}

export function hoursText(hours: DayHours | undefined): string {
  if (!hours) return 'Not known';
  if (hours.is_closed) return 'Closed';
  if (!hours.open || !hours.close) return 'Not known';
  return `${clock(hours.open)} – ${clock(hours.close)}`;
}

export const plural = (count: number, one: string, many = `${one}s`) =>
  `${count.toLocaleString('en-IN')} ${count === 1 ? one : many}`;

/** Turns codes such as "root_canal" into "Root canal". */
export const label = (code: string) => {
  const text = code.replace(/[_-]+/g, ' ').trim();
  return text.charAt(0).toUpperCase() + text.slice(1);
};
