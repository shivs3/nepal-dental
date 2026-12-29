import { create } from 'zustand';
import { persist, createJSONStorage } from 'zustand/middleware';
import { authAPI } from '@/lib/api';
import type { User, AuthTokens } from '@/types';

interface AuthState {
  user: User | null;
  tokens: AuthTokens | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  error: string | null;

  // Actions
  login: (email: string, password: string) => Promise<void>;
  register: (data: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
    phone: string;
    role?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  setUser: (user: User) => void;
  setTokens: (tokens: AuthTokens) => void;
  clearError: () => void;
  fetchProfile: () => Promise<void>;
  updateProfile: (data: Partial<User>) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      tokens: null,
      isLoading: false,
      isAuthenticated: false,
      error: null,

      login: async (email: string, password: string) => {
        set({ isLoading: true, error: null });
        try {
          const response = await authAPI.login({ email, password });
          // Backend returns: { success, data: { access, refresh, user } }
          const payload = response.data?.data ?? response.data;
          const user: User = payload.user;
          const tokens: AuthTokens = { access: payload.access, refresh: payload.refresh };

          if (typeof window !== 'undefined') {
            localStorage.setItem('nepaldental_token', tokens.access);
            localStorage.setItem('nepaldental_refresh', tokens.refresh);
          }

          set({
            user,
            tokens,
            isAuthenticated: true,
            isLoading: false,
            error: null,
          });
        } catch (err: unknown) {
          const message =
            (err as { response?: { data?: { detail?: string; message?: string; non_field_errors?: string[] } } })
              ?.response?.data?.message ||
            (err as { response?: { data?: { detail?: string; non_field_errors?: string[] } } })
              ?.response?.data?.detail ||
            (err as { response?: { data?: { non_field_errors?: string[] } } })
              ?.response?.data?.non_field_errors?.[0] ||
            'Login failed. Please check your credentials.';
          set({ isLoading: false, error: message, isAuthenticated: false });
          throw new Error(message);
        }
      },

      register: async (data) => {
        set({ isLoading: true, error: null });
        try {
          // Backend returns { success, message, data: { id, email, full_name, role, is_verified } }
          // No tokens at registration — user must verify OTP first
          await authAPI.register(data);
          set({ isLoading: false, error: null });
        } catch (err: unknown) {
          const errorData = (err as { response?: { data?: Record<string, unknown> } })
            ?.response?.data;
          const errors = errorData?.errors as Record<string, string[]> | undefined;
          const message = errors
            ? Object.values(errors).flat().join(' ')
            : (errorData?.message as string) || 'Registration failed. Please try again.';
          set({ isLoading: false, error: message });
          throw new Error(message);
        }
      },

      logout: async () => {
        set({ isLoading: true });
        try {
          await authAPI.logout();
        } catch {
          // Silently fail — still clear local state
        } finally {
          if (typeof window !== 'undefined') {
            localStorage.removeItem('nepaldental_token');
            localStorage.removeItem('nepaldental_refresh');
          }
          set({
            user: null,
            tokens: null,
            isAuthenticated: false,
            isLoading: false,
            error: null,
          });
        }
      },

      setUser: (user: User) => {
        set({ user, isAuthenticated: true });
      },

      setTokens: (tokens: AuthTokens) => {
        if (typeof window !== 'undefined') {
          localStorage.setItem('nepaldental_token', tokens.access);
          localStorage.setItem('nepaldental_refresh', tokens.refresh);
        }
        set({ tokens });
      },

      clearError: () => set({ error: null }),

      fetchProfile: async () => {
        const { isAuthenticated } = get();
        if (!isAuthenticated) return;
        set({ isLoading: true });
        try {
          const response = await authAPI.getProfile();
          set({ user: response.data?.data ?? response.data, isLoading: false });
        } catch {
          set({ isLoading: false });
        }
      },

      updateProfile: (data: Partial<User>) => {
        const { user } = get();
        if (user) {
          set({ user: { ...user, ...data } });
        }
      },
    }),
    {
      name: 'nepaldental-auth',
      storage: createJSONStorage(() =>
        typeof window !== 'undefined' ? localStorage : {
          getItem: () => null,
          setItem: () => undefined,
          removeItem: () => undefined,
        }
      ),
      partialize: (state) => ({
        user: state.user,
        tokens: state.tokens,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);
