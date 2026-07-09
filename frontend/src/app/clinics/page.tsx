'use client';
import { Suspense, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'next/navigation';
import { motion } from 'framer-motion';
import { Search, SlidersHorizontal, X, MapPin } from 'lucide-react';
import ClinicCard from '@/components/clinic/ClinicCard';
import { api } from '@/lib/api';
import type { Clinic, PaginatedResponse } from '@/types';

const CITIES = ['Kathmandu', 'Lalitpur', 'Bhaktapur', 'Pokhara', 'Biratnagar', 'Birgunj', 'Butwal', 'Dharan'];
const SPECIALIZATIONS = [
  'General Dentistry', 'Orthodontics', 'Periodontics', 'Endodontics',
  'Oral Surgery', 'Pediatric Dentistry', 'Cosmetic Dentistry', 'Implantology',
];
const SORT_OPTIONS = [
  { label: 'Highest Rated', value: '-average_rating' },
  { label: 'Newest', value: '-created_at' },
  { label: 'Most Reviewed', value: '-total_reviews' },
];

function SkeletonCard() {
  return (
    <div className="bg-white rounded-2xl shadow-card overflow-hidden animate-pulse">
      <div className="h-44 bg-gray-200" />
      <div className="p-5 space-y-3">
        <div className="h-5 bg-gray-200 rounded w-2/3" />
        <div className="h-4 bg-gray-200 rounded w-1/2" />
        <div className="h-4 bg-gray-200 rounded w-3/4" />
        <div className="h-9 bg-gray-200 rounded-lg mt-4" />
      </div>
    </div>
  );
}

function ClinicsContent() {
  const searchParams = useSearchParams();
  const [search, setSearch] = useState(searchParams.get('q') || '');
  const [city, setCity] = useState(searchParams.get('city') || '');
  const [specialization, setSpecialization] = useState('');
  const [minRating, setMinRating] = useState('');
  const [isEmergency, setIsEmergency] = useState(false);
  const [ordering, setOrdering] = useState('-average_rating');
  const [page, setPage] = useState(1);
  const [showFilters, setShowFilters] = useState(false);

  const params = {
    search: search || undefined,
    city: city || undefined,
    specialization: specialization || undefined,
    min_rating: minRating || undefined,
    is_emergency_available: isEmergency || undefined,
    ordering,
    page,
    page_size: 12,
    is_verified: true,
  };

  const { data, isLoading, isError } = useQuery<PaginatedResponse<Clinic>>({
    queryKey: ['clinics', params],
    queryFn: () => api.clinics.list(params).then(r => r.data.data ?? r.data),
    staleTime: 30000,
  });

  const clinics = data?.results ?? [];
  const totalPages = data?.total_pages ?? 1;

  function clearFilters() {
    setSearch(''); setCity(''); setSpecialization('');
    setMinRating(''); setIsEmergency(false);
    setOrdering('-average_rating'); setPage(1);
  }

  return (
    <div className="min-h-screen bg-background pt-8 pb-16">
      <div className="max-w-7xl mx-auto px-4">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Find Dental Clinics</h1>
          <p className="text-gray-600">
            {data?.count ? `${data.count} verified clinics across Nepal` : 'Search from 500+ verified clinics'}
          </p>
        </div>

        {/* Search + Sort Bar */}
        <div className="flex flex-col sm:flex-row gap-3 mb-6">
          <div className="relative flex-1">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              value={search}
              onChange={e => { setSearch(e.target.value); setPage(1); }}
              placeholder="Search clinic name, service, city..."
              className="w-full pl-11 pr-4 py-3 bg-white border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary text-gray-900 placeholder-gray-400"
            />
          </div>
          <button
            onClick={() => setShowFilters(!showFilters)}
            className="flex items-center gap-2 px-5 py-3 bg-white border border-gray-200 rounded-xl text-gray-700 font-medium hover:border-primary hover:text-primary transition-colors"
          >
            <SlidersHorizontal className="w-4 h-4" />
            Filters
          </button>
          <select
            value={ordering}
            onChange={e => setOrdering(e.target.value)}
            className="px-4 py-3 bg-white border border-gray-200 rounded-xl text-gray-700 focus:outline-none focus:ring-2 focus:ring-primary/30"
          >
            {SORT_OPTIONS.map(o => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
        </div>

        {/* Filter Panel */}
        {showFilters && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-white rounded-2xl border border-gray-200 p-6 mb-6 grid sm:grid-cols-2 md:grid-cols-4 gap-4"
          >
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">City</label>
              <select value={city} onChange={e => { setCity(e.target.value); setPage(1); }}
                className="w-full px-3 py-2.5 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/30">
                <option value="">All Cities</option>
                {CITIES.map(c => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">Specialization</label>
              <select value={specialization} onChange={e => { setSpecialization(e.target.value); setPage(1); }}
                className="w-full px-3 py-2.5 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/30">
                <option value="">All Specializations</option>
                {SPECIALIZATIONS.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">Min Rating</label>
              <select value={minRating} onChange={e => { setMinRating(e.target.value); setPage(1); }}
                className="w-full px-3 py-2.5 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/30">
                <option value="">Any Rating</option>
                <option value="4.5">4.5+</option>
                <option value="4.0">4.0+</option>
                <option value="3.5">3.5+</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">Options</label>
              <label className="flex items-center gap-2 cursor-pointer py-2.5">
                <input type="checkbox" checked={isEmergency} onChange={e => { setIsEmergency(e.target.checked); setPage(1); }}
                  className="w-4 h-4 accent-primary rounded" />
                <span className="text-sm text-gray-700">Emergency Available</span>
              </label>
            </div>
            <div className="sm:col-span-2 md:col-span-4 flex justify-end pt-2 border-t border-gray-100">
              <button onClick={clearFilters} className="flex items-center gap-1.5 text-sm text-gray-500 hover:text-primary">
                <X className="w-3.5 h-3.5" /> Clear all filters
              </button>
            </div>
          </motion.div>
        )}

        {/* Results Grid */}
        {isLoading ? (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
            {Array.from({ length: 8 }).map((_, i) => <SkeletonCard key={i} />)}
          </div>
        ) : isError ? (
          <div className="text-center py-20 text-gray-500">
            <p className="text-lg mb-2">Failed to load clinics.</p>
            <p className="text-sm">Please check your connection and try again.</p>
          </div>
        ) : clinics.length === 0 ? (
          <div className="text-center py-20">
            <MapPin className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <p className="text-xl font-semibold text-gray-700 mb-2">No clinics found</p>
            <p className="text-gray-500 mb-6">Try adjusting your filters or search in a different city.</p>
            <button onClick={clearFilters} className="bg-primary text-white px-6 py-2.5 rounded-xl font-medium hover:bg-primary/90">
              Clear Filters
            </button>
          </div>
        ) : (
          <>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
              {clinics.map((clinic, i) => (
                <motion.div
                  key={clinic.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.04 }}
                >
                  <ClinicCard clinic={clinic} />
                </motion.div>
              ))}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex justify-center gap-2 mt-12">
                <button disabled={page === 1} onClick={() => setPage(p => p - 1)}
                  className="px-4 py-2 rounded-lg border border-gray-200 text-gray-600 disabled:opacity-40 hover:border-primary hover:text-primary transition-colors">
                  Previous
                </button>
                {Array.from({ length: Math.min(totalPages, 5) }).map((_, i) => {
                  const p = i + 1;
                  return (
                    <button key={p} onClick={() => setPage(p)}
                      className={`w-10 h-10 rounded-lg text-sm font-medium transition-colors ${page === p ? 'bg-primary text-white' : 'border border-gray-200 text-gray-600 hover:border-primary hover:text-primary'}`}>
                      {p}
                    </button>
                  );
                })}
                <button disabled={page === totalPages} onClick={() => setPage(p => p + 1)}
                  className="px-4 py-2 rounded-lg border border-gray-200 text-gray-600 disabled:opacity-40 hover:border-primary hover:text-primary transition-colors">
                  Next
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

export default function ClinicsPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-background flex items-center justify-center"><div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin" /></div>}>
      <ClinicsContent />
    </Suspense>
  );
}
