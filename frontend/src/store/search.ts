import { create } from 'zustand';
import type { SearchFilters } from '@/types';

interface SearchState {
  filters: SearchFilters;
  setFilters: (filters: Partial<SearchFilters>) => void;
  resetFilters: () => void;
  setCity: (city: string) => void;
  setSpecialty: (specialty: string) => void;
  setQuery: (query: string) => void;
}

const defaultFilters: SearchFilters = {
  query: '',
  city: '',
  specialty: '',
  sort: 'rating',
};

export const useSearchStore = create<SearchState>((set) => ({
  filters: defaultFilters,

  setFilters: (filters) =>
    set((state) => ({ filters: { ...state.filters, ...filters } })),

  resetFilters: () => set({ filters: defaultFilters }),

  setCity: (city) =>
    set((state) => ({ filters: { ...state.filters, city } })),

  setSpecialty: (specialty) =>
    set((state) => ({ filters: { ...state.filters, specialty } })),

  setQuery: (query) =>
    set((state) => ({ filters: { ...state.filters, query } })),
}));
