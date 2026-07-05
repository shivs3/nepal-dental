import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { format, formatDistanceToNow, parseISO } from 'date-fns';

// ─── className utility ───────────────────────────────────────────────────────

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

// ─── Date utilities ──────────────────────────────────────────────────────────

export function formatDate(date: string | Date, pattern = 'MMM dd, yyyy'): string {
  try {
    const parsed = typeof date === 'string' ? parseISO(date) : date;
    return format(parsed, pattern);
  } catch {
    return '';
  }
}

export function formatDateTime(date: string | Date): string {
  return formatDate(date, 'MMM dd, yyyy • hh:mm a');
}

export function formatRelativeTime(date: string | Date): string {
  try {
    const parsed = typeof date === 'string' ? parseISO(date) : date;
    return formatDistanceToNow(parsed, { addSuffix: true });
  } catch {
    return '';
  }
}

export function formatTime(time: string): string {
  try {
    const [hours, minutes] = time.split(':');
    const h = parseInt(hours, 10);
    const suffix = h >= 12 ? 'PM' : 'AM';
    const display = h % 12 === 0 ? 12 : h % 12;
    return `${display}:${minutes} ${suffix}`;
  } catch {
    return time;
  }
}

// ─── Currency utilities ──────────────────────────────────────────────────────

export function formatCurrency(amount: number, currency = 'NPR'): string {
  if (currency === 'NPR') {
    return `NPR ${amount.toLocaleString('en-NP')}`;
  }
  return new Intl.NumberFormat('en-US', { style: 'currency', currency }).format(amount);
}

export function formatPriceRange(min: number, max: number): string {
  return `NPR ${min.toLocaleString()} – ${max.toLocaleString()}`;
}

// ─── Rating utilities ─────────────────────────────────────────────────────────

export function formatRating(rating: number): string {
  return rating.toFixed(1);
}

export function getRatingLabel(rating: number): string {
  if (rating >= 4.5) return 'Excellent';
  if (rating >= 4.0) return 'Very Good';
  if (rating >= 3.5) return 'Good';
  if (rating >= 3.0) return 'Average';
  return 'Below Average';
}

export function getRatingColor(rating: number): string {
  if (rating >= 4.5) return 'text-emerald-600';
  if (rating >= 4.0) return 'text-green-600';
  if (rating >= 3.0) return 'text-yellow-600';
  return 'text-red-500';
}

// ─── String utilities ────────────────────────────────────────────────────────

export function getInitials(name: string): string {
  return name
    .split(' ')
    .map((n) => n.charAt(0).toUpperCase())
    .slice(0, 2)
    .join('');
}

export function truncate(str: string, length = 100): string {
  if (str.length <= length) return str;
  return str.slice(0, length).trimEnd() + '…';
}

export function slugify(text: string): string {
  return text
    .toLowerCase()
    .replace(/[^\w\s-]/g, '')
    .replace(/[\s_-]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

export function capitalize(str: string): string {
  return str.charAt(0).toUpperCase() + str.slice(1).toLowerCase();
}

// ─── Distance utilities ──────────────────────────────────────────────────────

export function formatDistance(meters: number): string {
  if (meters < 1000) return `${Math.round(meters)} m`;
  return `${(meters / 1000).toFixed(1)} km`;
}

export function calculateDistance(
  lat1: number, lon1: number, lat2: number, lon2: number
): number {
  const R = 6371000;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

// ─── Data arrays ─────────────────────────────────────────────────────────────

export const SPECIALIZATIONS = [
  'General Dentistry',
  'Orthodontics',
  'Periodontics',
  'Endodontics',
  'Oral Surgery',
  'Prosthodontics',
  'Pedodontics (Kids)',
  'Cosmetic Dentistry',
  'Oral Medicine',
  'Maxillofacial Surgery',
  'Implantology',
  'Emergency Dentistry',
];

export const NEPALI_CITIES = [
  'Kathmandu',
  'Lalitpur (Patan)',
  'Bhaktapur',
  'Pokhara',
  'Biratnagar',
  'Birgunj',
  'Dharan',
  'Bharatpur',
  'Butwal',
  'Itahari',
  'Hetauda',
  'Dhangadhi',
  'Nepalgunj',
  'Tulsipur',
  'Janakpur',
  'Damak',
  'Ghorahi',
  'Siddharthanagar',
  'Mechinagar',
  'Lekhnath',
];

export const NEPAL_DISTRICTS = [
  'Kathmandu', 'Lalitpur', 'Bhaktapur', 'Kaski', 'Morang',
  'Parsa', 'Sunsari', 'Chitwan', 'Rupandehi', 'Sunsari',
  'Makwanpur', 'Kailali', 'Banke', 'Dang', 'Dhanusha',
  'Jhapa', 'Nawalparasi', 'Gulmi', 'Palpa', 'Ilam',
];

export const SERVICE_CATEGORIES = [
  {
    id: 'cleaning',
    name: 'Teeth Cleaning',
    icon: '🦷',
    description: 'Professional scaling and polishing',
    priceFrom: 800,
  },
  {
    id: 'filling',
    name: 'Tooth Filling',
    icon: '🔧',
    description: 'Composite and amalgam fillings',
    priceFrom: 1200,
  },
  {
    id: 'root-canal',
    name: 'Root Canal',
    icon: '⚕️',
    description: 'RCT for infected teeth',
    priceFrom: 3500,
  },
  {
    id: 'braces',
    name: 'Braces & Aligners',
    icon: '😁',
    description: 'Metal, ceramic, invisible aligners',
    priceFrom: 45000,
  },
  {
    id: 'whitening',
    name: 'Teeth Whitening',
    icon: '✨',
    description: 'Professional bleaching treatment',
    priceFrom: 5000,
  },
  {
    id: 'implants',
    name: 'Dental Implants',
    icon: '🦿',
    description: 'Permanent tooth replacement',
    priceFrom: 35000,
  },
  {
    id: 'emergency',
    name: 'Emergency Care',
    icon: '🚨',
    description: '24/7 urgent dental treatment',
    priceFrom: 1500,
  },
  {
    id: 'kids',
    name: 'Kids Dentistry',
    icon: '👶',
    description: 'Gentle care for children',
    priceFrom: 600,
  },
];

export const SORT_OPTIONS = [
  { value: 'rating', label: 'Top Rated' },
  { value: 'distance', label: 'Nearest' },
  { value: 'price_asc', label: 'Price: Low to High' },
  { value: 'price_desc', label: 'Price: High to Low' },
  { value: 'reviews', label: 'Most Reviewed' },
];

export const AMENITIES = [
  'Parking Available',
  'Wheelchair Accessible',
  'Air Conditioned',
  'Emergency Services',
  'X-Ray Facility',
  'Insurance Accepted',
  'Online Booking',
  'Home Visits',
];

// ─── Validation helpers ───────────────────────────────────────────────────────

export function isValidEmail(email: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

export function isValidPhone(phone: string): boolean {
  return /^(\+977)?[9][6-9]\d{8}$/.test(phone.replace(/\s/g, ''));
}

// ─── Color helpers ────────────────────────────────────────────────────────────

export function getStatusColor(status: string): string {
  const colors: Record<string, string> = {
    confirmed: 'bg-emerald-100 text-emerald-700',
    pending: 'bg-amber-100 text-amber-700',
    cancelled: 'bg-red-100 text-red-700',
    completed: 'bg-blue-100 text-blue-700',
    no_show: 'bg-gray-100 text-gray-600',
  };
  return colors[status] ?? 'bg-gray-100 text-gray-600';
}

export function getPaymentStatusColor(status: string): string {
  const colors: Record<string, string> = {
    paid: 'bg-emerald-100 text-emerald-700',
    pending: 'bg-amber-100 text-amber-700',
    failed: 'bg-red-100 text-red-700',
    refunded: 'bg-blue-100 text-blue-700',
  };
  return colors[status] ?? 'bg-gray-100 text-gray-600';
}
