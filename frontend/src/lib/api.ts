import axios, { AxiosInstance, AxiosError, InternalAxiosRequestConfig, AxiosResponse } from 'axios';

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

const api: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
    Accept: 'application/json',
  },
});

// Request interceptor — attach Bearer token
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    if (typeof window !== 'undefined') {
      const token = localStorage.getItem('nepaldental_token');
      if (token && config.headers) {
        config.headers.Authorization = `Bearer ${token}`;
      }
    }
    return config;
  },
  (error: AxiosError) => Promise.reject(error)
);

// Response interceptor — handle 401
api.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      if (typeof window !== 'undefined') {
        localStorage.removeItem('nepaldental_token');
        localStorage.removeItem('nepaldental_user');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

// ─── Types ─────────────────────────────────────────────────────────────────

export interface LoginPayload { email: string; password: string; }
export interface RegisterPayload {
  email: string; password: string; confirm_password?: string;
  first_name: string; last_name: string; phone: string; role?: string;
}
export interface SearchParams {
  city?: string; district?: string; specialty?: string;
  service?: string; lat?: number; lng?: number;
  min_price?: number; max_price?: number; rating?: number;
  emergency?: boolean; open_now?: boolean; sort?: string;
  page?: number; page_size?: number;
}
export interface BookingPayload {
  clinic: number; dentist: number; service: number;
  appointment_date: string; appointment_time: string;
  notes?: string;
}
export interface PaymentPayload {
  appointment: number; payment_method: string; amount: number;
}
export interface ReviewPayload {
  clinic: number; dentist?: number; appointment?: number;
  rating: number; comment: string;
}
export interface AIMessagePayload {
  message: string; conversation_id?: string;
}

// ─── Auth API ───────────────────────────────────────────────────────────────

export const authAPI = {
  login: (data: LoginPayload) =>
    api.post('/auth/login/', data),

  register: (data: RegisterPayload) =>
    api.post('/auth/register/', data),

  logout: () =>
    api.post('/auth/logout/'),

  refreshToken: (refresh: string) =>
    api.post('/auth/token/refresh/', { refresh }),

  getProfile: () =>
    api.get('/auth/me/'),

  updateProfile: (data: Partial<RegisterPayload>) =>
    api.patch('/auth/me/', data),

  changePassword: (data: { old_password: string; new_password: string }) =>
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

// ─── Clinics API ────────────────────────────────────────────────────────────

export const clinicsAPI = {
  list: (params?: SearchParams) =>
    api.get('/clinics/', { params }),

  getBySlug: (slug: string) =>
    api.get(`/clinics/${slug}/`),

  getById: (id: number) =>
    api.get(`/clinics/${id}/`),

  getFeatured: () =>
    api.get('/clinics/featured/'),

  getTopRated: (limit = 6) =>
    api.get('/clinics/top-rated/', { params: { limit } }),

  getNearby: (lat: number, lng: number, radius = 10) =>
    api.get('/clinics/nearby/', { params: { lat, lng, radius } }),

  getEmergency: (lat?: number, lng?: number) =>
    api.get('/clinics/emergency/', { params: { lat, lng } }),

  getAvailability: (clinicId: number, date: string) =>
    api.get(`/clinics/${clinicId}/availability/`, { params: { date } }),

  getServices: (clinicId: number) =>
    api.get(`/clinics/${clinicId}/services/`),

  getGallery: (clinicId: number) =>
    api.get(`/clinics/${clinicId}/gallery/`),

  create: (data: FormData) =>
    api.post('/clinics/', data, { headers: { 'Content-Type': 'multipart/form-data' } }),

  update: (id: number, data: FormData) =>
    api.patch(`/clinics/${id}/`, data, { headers: { 'Content-Type': 'multipart/form-data' } }),
};

// ─── Dentists API ───────────────────────────────────────────────────────────

export const dentistsAPI = {
  list: (params?: { clinic?: number; specialty?: string; page?: number }) =>
    api.get('/dentists/', { params }),

  getById: (id: number) =>
    api.get(`/dentists/${id}/`),

  getBySlug: (slug: string) =>
    api.get(`/dentists/${slug}/`),

  getAvailability: (dentistId: number, date: string) =>
    api.get(`/dentists/${dentistId}/availability/`, { params: { date } }),

  getByClinic: (clinicId: number) =>
    api.get(`/dentists/`, { params: { clinic: clinicId } }),
};

// ─── Appointments API ───────────────────────────────────────────────────────

export const appointmentsAPI = {
  create: (data: BookingPayload) =>
    api.post('/appointments/', data),

  list: (params?: { status?: string; page?: number }) =>
    api.get('/appointments/', { params }),

  getById: (id: number) =>
    api.get(`/appointments/${id}/`),

  cancel: (id: number, reason?: string) =>
    api.post(`/appointments/${id}/cancel/`, { reason }),

  reschedule: (id: number, data: { appointment_date: string; appointment_time: string }) =>
    api.patch(`/appointments/${id}/reschedule/`, data),

  confirm: (id: number) =>
    api.post(`/appointments/${id}/confirm/`),

  getUpcoming: () =>
    api.get('/appointments/upcoming/'),

  getPast: (page = 1) =>
    api.get('/appointments/past/', { params: { page } }),
};

// ─── Search API ─────────────────────────────────────────────────────────────

export const searchAPI = {
  search: (params: SearchParams) =>
    api.get('/search/', { params }),

  autocomplete: (query: string) =>
    api.get('/search/autocomplete/', { params: { q: query } }),

  suggestions: (lat?: number, lng?: number) =>
    api.get('/search/suggestions/', { params: { lat, lng } }),
};

// ─── AI API ─────────────────────────────────────────────────────────────────

export const aiAPI = {
  sendMessage: (data: AIMessagePayload) =>
    api.post('/ai/chat/', data),

  getConversation: (conversationId: string) =>
    api.get(`/ai/conversations/${conversationId}/`),

  listConversations: () =>
    api.get('/ai/conversations/'),

  deleteConversation: (conversationId: string) =>
    api.delete(`/ai/conversations/${conversationId}/`),

  getSymptomAnalysis: (symptoms: string[]) =>
    api.post('/ai/symptom-analysis/', { symptoms }),

  getClinicRecommendations: (params: { symptoms?: string[]; location?: string; budget?: number }) =>
    api.post('/ai/recommendations/', params),
};

// ─── Payments API ───────────────────────────────────────────────────────────

export const paymentsAPI = {
  initiate: (data: PaymentPayload) =>
    api.post('/payments/initiate/', data),

  verify: (data: { payment_id: string; token?: string; pidx?: string }) =>
    api.post('/payments/verify/', data),

  getHistory: (page = 1) =>
    api.get('/payments/history/', { params: { page } }),

  getById: (id: number) =>
    api.get(`/payments/${id}/`),

  initiateKhalti: (data: { amount: number; appointment: number }) =>
    api.post('/payments/khalti/initiate/', data),

  verifyKhalti: (pidx: string) =>
    api.post('/payments/khalti/verify/', { pidx }),

  initiateEsewa: (data: { amount: number; appointment: number }) =>
    api.post('/payments/esewa/initiate/', data),

  verifyEsewa: (data: { oid: string; amt: string; refId: string }) =>
    api.post('/payments/esewa/verify/', data),
};

// ─── Reviews API ────────────────────────────────────────────────────────────

export const reviewsAPI = {
  create: (data: ReviewPayload) =>
    api.post('/reviews/', data),

  getByClinic: (clinicId: number, page = 1) =>
    api.get(`/reviews/`, { params: { clinic: clinicId, page } }),

  getByDentist: (dentistId: number, page = 1) =>
    api.get(`/reviews/`, { params: { dentist: dentistId, page } }),

  update: (id: number, data: Partial<ReviewPayload>) =>
    api.patch(`/reviews/${id}/`, data),

  delete: (id: number) =>
    api.delete(`/reviews/${id}/`),

  markHelpful: (id: number) =>
    api.post(`/reviews/${id}/helpful/`),
};

// ─── Blog API ───────────────────────────────────────────────────────────────

export const blogAPI = {
  list: (params?: { category?: string; page?: number }) =>
    api.get('/blog/posts/', { params }),

  getBySlug: (slug: string) =>
    api.get(`/blog/posts/${slug}/`),

  getFeatured: () =>
    api.get('/blog/posts/featured/'),

  getCategories: () =>
    api.get('/blog/categories/'),
};

// ─── Notifications API ──────────────────────────────────────────────────────

export const notificationsAPI = {
  list: (page = 1) =>
    api.get('/notifications/', { params: { page } }),

  markRead: (id: number) =>
    api.patch(`/notifications/${id}/`, { is_read: true }),

  markAllRead: () =>
    api.post('/notifications/mark-all-read/'),

  getUnreadCount: () =>
    api.get('/notifications/unread-count/'),
};

// ─── Dashboard API ──────────────────────────────────────────────────────────

export const dashboardAPI = {
  patient: () => api.get('/dashboard/patient/'),
  clinic: () => api.get('/dashboard/clinic/'),
  admin: () => api.get('/dashboard/admin/'),
};

// ─── Emergency API ───────────────────────────────────────────────────────────

export const emergencyAPI = {
  create: (data: any) => api.post('/emergency/', data),
  clinics: (params?: any) => api.get('/emergency/clinics/', { params }),
  getStatus: (id: string) => api.get(`/emergency/${id}/`),
};

// ─── Unified api object (used in components as api.clinics, api.ai, etc.) ───

export const apiClient = {
  auth: authAPI,
  clinics: {
    ...clinicsAPI,
    list: (params?: any) => api.get('/clinics/', { params }),
    get: (id: string) => api.get(`/clinics/${id}/`),
    getBySlug: (slug: string) => api.get(`/clinics/${slug}/`),
  },
  dentists: dentistsAPI,
  appointments: {
    ...appointmentsAPI,
    create: (data: any) => api.post('/appointments/', data),
    getSlots: (dentistId: string, date: string) =>
      api.get('/appointments/available-slots/', { params: { dentist_id: dentistId, date } }),
  },
  payments: paymentsAPI,
  reviews: reviewsAPI,
  ai: {
    chat: (data: { message: string; session_id?: string }) =>
      api.post('/ai/chat/', data),
    symptomCheck: (data: { symptoms: string[]; severity?: string }) =>
      api.post('/ai/symptom-check/', data),
    conversations: () => api.get('/ai/conversations/'),
  },
  search: searchAPI,
  blog: blogAPI,
  notifications: notificationsAPI,
  dashboard: dashboardAPI,
  emergency: emergencyAPI,
};

export { apiClient as api };

export default api;
