// ─── Enums ────────────────────────────────────────────────────────────────────

export type UserRole = 'patient' | 'dentist' | 'clinic_owner' | 'admin';

export type AppointmentStatus =
  | 'pending'
  | 'confirmed'
  | 'in_progress'
  | 'completed'
  | 'cancelled'
  | 'no_show';

export type PaymentStatus = 'pending' | 'paid' | 'failed' | 'refunded';

export type PaymentMethod = 'khalti' | 'esewa' | 'stripe' | 'cash';

export type NotificationType =
  | 'appointment_confirmed'
  | 'appointment_reminder'
  | 'appointment_cancelled'
  | 'payment_success'
  | 'review_received'
  | 'general';

// ─── User ─────────────────────────────────────────────────────────────────────

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone: string;
  role: UserRole;
  avatar?: string;
  is_verified: boolean;
  is_active: boolean;
  date_joined: string;
  last_login?: string;
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface AuthResponse {
  user: User;
  tokens: AuthTokens;
}

// ─── Clinic ───────────────────────────────────────────────────────────────────

export interface ClinicService {
  id: number;
  name: string;
  category: string;
  description: string;
  duration_minutes: number;
  price_min: number;
  price_max: number;
  is_available: boolean;
}

export interface OpeningHours {
  day: string;
  day_display: string;
  open_time: string;
  close_time: string;
  is_closed: boolean;
}

export interface ClinicGalleryImage {
  id: number;
  image: string;
  caption?: string;
  is_cover: boolean;
}

export interface ClinicAmenity {
  id: number;
  name: string;
  icon?: string;
}

export interface Clinic {
  id: string;
  slug: string;
  name: string;
  description: string;
  tagline?: string;
  logo?: string;
  cover_image?: string;
  gallery?: ClinicGalleryImage[];
  address: string;
  city: string;
  district?: string;
  province?: string;
  google_maps_url?: string;
  latitude?: number;
  longitude?: number;
  phone?: string;
  whatsapp?: string;
  email?: string;
  website?: string;
  registration_number?: string;
  is_verified: boolean;
  // backend field names (canonical)
  is_emergency_available?: boolean;
  is_emergency?: boolean;
  is_active: boolean;
  accepts_insurance?: boolean;
  parking_available?: boolean;
  // rating fields — backend may return either name
  average_rating?: number;
  rating?: number;
  total_reviews?: number;
  review_count?: number;
  services?: ClinicService[];
  opening_hours?: Record<string, { open: string; close: string; is_closed?: boolean }> | OpeningHours[];
  amenities?: ClinicAmenity[];
  dentists?: any[];
  price_range_min?: number;
  price_range_max?: number;
  distance?: number;
  is_open_now?: boolean;
  dentists_count?: number;
  created_at?: string;
}

// ─── Dentist ──────────────────────────────────────────────────────────────────

export interface Dentist {
  id: number;
  slug: string;
  user: User;
  clinic: Pick<Clinic, 'id' | 'name' | 'slug' | 'city'>;
  specialization: string;
  qualifications: string[];
  bio: string;
  avatar?: string;
  experience_years: number;
  rating: number;
  review_count: number;
  consultation_fee: number;
  is_available: boolean;
  languages: string[];
  nmc_number: string;
  created_at: string;
}

// ─── Appointment ──────────────────────────────────────────────────────────────

export interface TimeSlot {
  time: string;
  is_available: boolean;
  dentist_id?: number;
}

export interface Appointment {
  id: number;
  patient: User;
  clinic: Pick<Clinic, 'id' | 'name' | 'slug' | 'city' | 'phone' | 'address'>;
  dentist: Pick<Dentist, 'id' | 'user' | 'specialization'>;
  service: ClinicService;
  appointment_date: string;
  appointment_time: string;
  status: AppointmentStatus;
  notes?: string;
  cancellation_reason?: string;
  payment?: Payment;
  created_at: string;
  updated_at: string;
}

// ─── Payment ──────────────────────────────────────────────────────────────────

export interface Payment {
  id: number;
  appointment: number;
  patient: number;
  amount: number;
  payment_method: PaymentMethod;
  status: PaymentStatus;
  transaction_id?: string;
  payment_url?: string;
  paid_at?: string;
  created_at: string;
}

// ─── Review ───────────────────────────────────────────────────────────────────

export interface Review {
  id: number;
  patient: Pick<User, 'id' | 'full_name' | 'avatar'>;
  clinic: number;
  dentist?: number;
  appointment?: number;
  rating: number;
  comment: string;
  helpful_count: number;
  is_verified: boolean;
  created_at: string;
}

// ─── AI ───────────────────────────────────────────────────────────────────────

export interface AIMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  clinic_recommendations?: Pick<Clinic, 'id' | 'name' | 'slug' | 'city' | 'rating'>[];
}

export interface AIConversation {
  id: string;
  title?: string;
  messages: AIMessage[];
  created_at: string;
  updated_at: string;
}

// ─── Notification ────────────────────────────────────────────────────────────

export interface Notification {
  id: number;
  user: number;
  type: NotificationType;
  title: string;
  message: string;
  is_read: boolean;
  data?: Record<string, unknown>;
  created_at: string;
}

// ─── Blog ────────────────────────────────────────────────────────────────────

export interface BlogCategory {
  id: number;
  name: string;
  slug: string;
}

export interface BlogPost {
  id: number;
  slug: string;
  title: string;
  excerpt: string;
  content: string;
  cover_image?: string;
  category: BlogCategory;
  author: Pick<User, 'id' | 'full_name' | 'avatar'>;
  tags: string[];
  read_time_minutes: number;
  view_count: number;
  is_featured: boolean;
  published_at: string;
  created_at: string;
}

// ─── Search ──────────────────────────────────────────────────────────────────

export interface SearchFilters {
  query?: string;
  city?: string;
  district?: string;
  specialty?: string;
  service?: string;
  min_price?: number;
  max_price?: number;
  min_rating?: number;
  emergency?: boolean;
  open_now?: boolean;
  lat?: number;
  lng?: number;
  radius?: number;
  sort?: 'rating' | 'distance' | 'price_asc' | 'price_desc' | 'reviews';
  amenities?: string[];
}

// ─── Pagination ──────────────────────────────────────────────────────────────

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  total_pages: number;
  current_page: number;
  results: T[];
}

// ─── Dashboard ───────────────────────────────────────────────────────────────

export interface PatientDashboardStats {
  total_appointments: number;
  upcoming_appointments: number;
  completed_appointments: number;
  total_spent: number;
}

export interface ClinicDashboardStats {
  total_appointments: number;
  today_appointments: number;
  monthly_revenue: number;
  total_patients: number;
  average_rating: number;
  pending_reviews: number;
}

export interface AdminDashboardStats {
  total_clinics: number;
  total_patients: number;
  total_dentists: number;
  total_appointments: number;
  monthly_revenue: number;
  pending_verifications: number;
}

// ─── Form types ──────────────────────────────────────────────────────────────

export interface BookingFormData {
  clinic_id: number;
  dentist_id: number;
  service_id: number;
  appointment_date: string;
  appointment_time: string;
  notes?: string;
  payment_method: PaymentMethod;
}

export interface LoginFormData {
  email: string;
  password: string;
  remember_me?: boolean;
}

export interface RegisterFormData {
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  password: string;
  confirm_password: string;
  role?: UserRole;
  agree_terms: boolean;
}

export interface ReviewFormData {
  rating: number;
  comment: string;
}
