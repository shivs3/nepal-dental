export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  total_pages: number;
  current_page: number;
  results: T[];
}

export interface Named { name: string; slug: string }

export interface Seo {
  title: string; description: string; canonical: string;
  og_title: string; og_description: string; noindex: boolean; image: string | null;
}

export interface Faq { id: number; question: string; answer: string }

export interface PriceStats { low: number; high: number; clinics: number; last_checked: string }

export interface TreatmentSummary extends Named {
  name_ne: string; category: string; summary: string; clinic_count: number; price_stats: PriceStats | null;
}

export interface Reference { url: string; title: string; publisher: string }
export interface MedicalReview { name: string; slug: string | null; date: string }

export interface Price {
  id: number; treatment: string; treatment_slug: string;
  clinic_name: string; clinic_slug: string; clinic_city: string;
  label: string; price_type: string; price_min: string | null; price_max: string | null;
  currency: string; unit: string; conditions: string; consultation_included: boolean | null;
  source_type: string; source_label: string; source_url: string;
  is_confirmed: boolean; verified_on: string | null;
}

export interface TreatmentDetail extends TreatmentSummary {
  content: string; references: Reference[]; medical_review: MedicalReview | null;
  faqs: Faq[]; seo: Seo; updated_at: string; prices: Price[];
  articles: { title: string; slug: string; excerpt: string }[];
}

export interface LocationSummary extends Named {
  name_ne: string; kind: 'province' | 'district' | 'city' | 'area';
  parent: string | null; parent_name: string | null;
  latitude: string | null; longitude: string | null; clinic_count: number;
}

export interface LocationDetail extends LocationSummary {
  intro: string; seo: Seo; faqs: Faq[]; indexable: boolean;
  children: LocationSummary[]; siblings: LocationSummary[];
}

export type VerificationStatus =
  | 'unverified' | 'partially_verified' | 'verified' | 'needs_update' | 'inactive' | string;

export interface ClinicSummary extends Named {
  id: string; name_ne: string; address: string; area: string; city: string; municipality: string;
  district: string; province: string; phone: string;
  latitude: number | string | null; longitude: number | string | null;
  logo_url: string | null; cover_image_url?: string | null;
  is_verified: boolean; verification_status: VerificationStatus; last_verified_at: string | null;
  average_rating: string; total_reviews: number;
  /** null means the opening hours are not known. */
  is_open_now: boolean | null;
  is_emergency_available: boolean; accepts_insurance: boolean; parking_available: boolean;
  website: string; has_whatsapp: boolean; accepts_online_requests: boolean; is_featured: boolean;
  distance_km: number | null; lowest_price: string | null; treatments: Named[];
}

export interface DayHours { open?: string; close?: string; is_closed?: boolean }

export interface ContactChannel { type: 'whatsapp' | 'email' | 'booking_url' | 'phone'; label: string; url: string }

export interface ClinicDetail extends Omit<ClinicSummary, 'treatments' | 'has_whatsapp'> {
  description: string; email: string; ward: string; postal_code: string; established_year: number | null;
  registration_number: string; opening_hours: Record<string, DayHours>;
  emergency_hours_start: string | null; emergency_hours_end: string | null;
  phone_alt: string; whatsapp: string; facebook_url: string; instagram_url: string;
  google_maps_url: string; booking_url: string; seo: Seo; updated_at: string;
  services: { id: string; name: string; description: string; category: string; duration_minutes: number; price_min: string | null; price_max: string | null; treatment: string | null }[];
  gallery: { id: string; image?: string; image_url?: string; caption?: string; alt_text?: string }[];
  amenities: { id: string; name: string }[];
  prices: Price[]; dentists: DentistSummary[];
  reviews: { id: string; name: string; rating: number; title: string; body: string; is_verified_visit: boolean; created_at: string; reply: string | null }[];
  faqs: Faq[]; contact_channels: ContactChannel[];
  sources: { type: string; label: string; url: string; licence: string; collected_at: string }[];
  is_claimed: boolean; location: (Named & { kind: string })[];
}

export interface DentistSummary {
  id: string; slug: string; full_name: string; gender: string; specializations: string[];
  experience_years: number | null; consultation_fee: string | null;
  average_rating: string; total_reviews: number; is_available: boolean; is_verified: boolean;
  languages_spoken: string[]; profile_photo_url: string | null;
  clinic_name: string | null; clinic_slug: string | null; clinic_city: string | null;
  qualifications: { degree: string; institution: string; year: number | null }[];
}

export interface DentistDetail extends DentistSummary {
  bio: string; nmcn_number: string; source_url: string; seo?: Seo;
  availabilities: { day_of_week: number; day_name: string; start_time: string; end_time: string; is_available: boolean }[];
}

export interface SearchResponse extends Paginated<ClinicSummary> {
  interpreted: {
    treatment: Named | null; location: Named | null; text: string;
    price_min: number | null; price_max: number | null; sort: string;
    flags: string[]; needs_position: boolean;
  };
}

export interface Post {
  id: string; title: string; slug: string; excerpt: string; featured_image_url: string | null;
  category_name: string | null; category_slug: string | null; author_name: string;
  published_at: string; reading_time_minutes: number; tags: (string | { name: string })[];
}

export interface PostDetail extends Post {
  content: string; references: Reference[]; faqs: Faq[]; medical_review: MedicalReview | null;
  treatment_slug: string | null; treatment_name: string | null; seo: Seo; noindex: boolean; updated_at: string;
}

export interface PostCategory { id: number; name: string; slug: string; description: string; post_count: number }

export interface SiteData {
  config: {
    default_meta_title: string; default_meta_description: string; og_image: string | null;
    contact_email: string; contact_phone: string; contact_address: string;
    facebook_url: string; instagram_url: string;
    ga4_measurement_id: string; gtm_container_id: string; google_site_verification: string;
  };
  banners: { id: number; text: string; link_url: string; link_text: string }[];
  sections: { key: string; heading: string; text: string; is_visible: boolean; order: number }[];
  testimonials: { id: number; name: string; detail: string; quote: string }[];
  faqs: Faq[];
  counts: { clinics: number; verified_clinics: number; cities: number };
}

interface SitemapItem { slug: string; updated_at: string }
export interface SitemapData {
  clinics: SitemapItem[]; locations: SitemapItem[]; treatments: SitemapItem[];
  articles: SitemapItem[]; dentists: SitemapItem[]; pages: SitemapItem[];
  treatment_locations: { treatment: string; location: string }[];
}

export interface CmsPage { title: string; slug: string; content: string; seo: Seo; updated_at: string }

export interface Suggestion { type: 'treatment' | 'location' | 'clinic'; label: string; value: string }
