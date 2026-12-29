import axios, { AxiosInstance, AxiosError, InternalAxiosRequestConfig, AxiosResponse } from 'axios';
import { API_URL } from './config';
import type { ClinicSummary, Paginated, Suggestion } from '@/types/directory';

const api: AxiosInstance = axios.create({
  baseURL: API_URL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
});

const TOKEN = 'nepaldental_token';
const REFRESH = 'nepaldental_refresh';

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem(TOKEN);
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshing: Promise<string | null> | null = null;

function refreshToken(): Promise<string | null> {
  const refresh = localStorage.getItem(REFRESH);
  if (!refresh) return Promise.resolve(null);
  refreshing ??= axios
    .post(`${API_URL}/auth/token/refresh/`, { refresh })
    .then(({ data }) => {
      const tokens = data.data ?? data;
      localStorage.setItem(TOKEN, tokens.access);
      if (tokens.refresh) localStorage.setItem(REFRESH, tokens.refresh);
      return tokens.access as string;
    })
    .catch(() => null)
    .finally(() => { refreshing = null; });
  return refreshing;
}

// An expired session is renewed once. If that fails the visitor is signed out, and only
// pages that need an account send them to the sign-in page.
api.interceptors.response.use(
  (response: AxiosResponse) => response,
  async (error: AxiosError) => {
    const config = error.config as (InternalAxiosRequestConfig & { retried?: boolean }) | undefined;
    const signingIn = config?.url?.startsWith('/auth/') && !config.url.startsWith('/auth/me');
    if (typeof window === 'undefined' || error.response?.status !== 401 || !config || config.retried || signingIn) {
      return Promise.reject(error);
    }
    config.retried = true;
    if (await refreshToken()) return api(config);
    if (localStorage.getItem(TOKEN)) {
      ['nepaldental_token', 'nepaldental_refresh', 'nepaldental-auth'].forEach((key) => localStorage.removeItem(key));
      delete config.headers.Authorization;
      if (/^\/(dashboard|book)/.test(window.location.pathname)) {
        window.location.href = `/login?next=${encodeURIComponent(window.location.pathname + window.location.search)}`;
      } else {
        return api(config);
      }
    }
    return Promise.reject(error);
  },
);

/** The first readable message in an API error. */
export function errorMessage(error: unknown, fallback = 'Something went wrong. Please try again.'): string {
  const response = (error as AxiosError<Record<string, unknown>>)?.response;
  if (!response) return 'We could not reach the server. Check your connection and try again.';
  if (response.status === 429) return 'Too many attempts. Please wait a while and try again.';
  const first = (value: unknown): string | null => {
    if (typeof value === 'string') return value;
    if (Array.isArray(value)) return value.map(first).find(Boolean) ?? null;
    if (value && typeof value === 'object') return Object.values(value).map(first).find(Boolean) ?? null;
    return null;
  };
  const body = response.data;
  if (response.status >= 500 || !body || typeof body !== 'object') return fallback;
  return first(body.errors) ?? first(body.message) ?? first(body.detail)
    ?? first(Object.fromEntries(Object.entries(body).filter(([key]) => key !== 'success'))) ?? fallback;
}

/** Messages by field name, for showing beside the inputs. */
export function fieldErrors(error: unknown): Record<string, string> {
  const body = (error as AxiosError<Record<string, unknown>>)?.response?.data;
  const source = (body?.errors ?? body) as Record<string, unknown> | undefined;
  if (!source || typeof source !== 'object') return {};
  return Object.fromEntries(
    Object.entries(source)
      .filter(([, value]) => Array.isArray(value) && typeof value[0] === 'string')
      .map(([key, value]) => [key, (value as string[])[0]]),
  );
}

// ─── Types ─────────────────────────────────────────────────────────────────

export interface LoginPayload { email: string; password: string; }
export interface RegisterPayload {
  email: string; password: string; confirm_password?: string;
  first_name: string; last_name: string; phone: string; role?: string;
}
export interface BookingPayload {
  clinic: string; dentist: string; service?: string | null;
  appointment_date: string; appointment_time: string; notes?: string;
}

// ─── Auth API ───────────────────────────────────────────────────────────────

export const authAPI = {
  login: (data: LoginPayload) =>
    api.post('/auth/login/', data),

  register: (data: RegisterPayload) =>
    api.post('/auth/register/', data),

  logout: () =>
    api.post('/auth/logout/', { refresh_token: localStorage.getItem(REFRESH) }),

  getProfile: () =>
    api.get('/auth/me/'),

  updateProfile: (data: Partial<RegisterPayload>) =>
    api.patch('/auth/me/', data),

  changePassword: (data: { old_password: string; new_password: string; confirm_password: string }) =>
    api.post('/auth/change-password/', data),

  verifyOTP: (data: { email: string; otp_code: string; otp_type: 'email' | 'phone' | 'password_reset' | 'login' }) =>
    api.post('/auth/verify-otp/', data),

  resendOTP: (data: { email: string; otp_type: 'email' | 'phone' | 'password_reset' | 'login' }) =>
    api.post('/auth/resend-otp/', data),

  forgotPassword: (email: string) =>
    api.post('/auth/password-reset/', { email }),

  resetPassword: (data: { email: string; otp_code: string; new_password: string; confirm_password: string }) =>
    api.post('/auth/password-reset/confirm/', data),
};

// ─── Directory ──────────────────────────────────────────────────────────────

export const directoryAPI = {
  autocomplete: (q: string, signal?: AbortSignal) =>
    api.get<{ data: Suggestion[] }>('/directory/autocomplete/', { params: { q }, signal }),
  requestAppointment: (data: Record<string, unknown>) => api.post('/directory/appointment-requests/', data),
  submit: (data: Record<string, unknown>) => api.post('/directory/submissions/', data),
  ownerRequests: (params?: Record<string, unknown>) => api.get('/directory/owner/requests/', { params }),
  updateOwnerRequest: (id: string, data: { status: string }) => api.patch(`/directory/owner/requests/${id}/`, data),
};

export const clinicsAPI = {
  list: (params: Record<string, unknown>) => api.get<Paginated<ClinicSummary>>('/clinics/', { params }),
  get: (slug: string) => api.get(`/clinics/${slug}/`),
  saved: () => api.get('/users/saved-clinics/'),
  save: (id: string) => api.post('/users/saved-clinics/', { clinic_id: id }),
  unsave: (id: string) => api.delete('/users/saved-clinics/', { data: { clinic_id: id } }),
};

// ─── Appointments with clinics that take bookings here ──────────────────────

export const appointmentsAPI = {
  create: (data: BookingPayload) => api.post('/appointments/appointments/', data),
  mine: (page = 1) => api.get<Paginated<Record<string, string>>>('/appointments/appointments/my-appointments/', { params: { page } }),
  slots: (dentistId: string, date: string) =>
    api.get('/appointments/appointments/available-slots/', { params: { dentist_id: dentistId, date } }),
  cancel: (id: string, reason?: string) => api.post(`/appointments/appointments/${id}/cancel/`, { reason }),
};

export const notificationsAPI = {
  list: (page = 1) => api.get('/notifications/', { params: { page } }),
  markRead: (id: string) => api.post(`/notifications/${id}/mark-read/`),
  markAllRead: () => api.post('/notifications/mark-all-read/'),
};

export const aiAPI = {
  chat: (data: { message: string; session_id?: string }) => api.post('/ai/chat/', data, { timeout: 60000 }),
  symptomCheck: (data: { symptoms: string[]; severity?: string }) =>
    api.post('/ai/symptom-check/', data, { timeout: 60000 }),
};

export const dashboardAPI = {
  patient: () => api.get('/dashboard/patient/'),
  clinic: (clinic?: string) => api.get('/dashboard/clinic/', { params: { clinic } }),
};

export const emergencyAPI = {
  create: (data: Record<string, unknown>) => api.post('/emergency/request/', data),
  clinics: (params?: Record<string, unknown>) => api.get('/emergency/clinics/', { params }),
};

export default api;
