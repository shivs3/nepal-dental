'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import Link from 'next/link';
import { ArrowRight, Loader2 } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { clinicsAPI } from '@/lib/api';
import ClinicCard from '@/components/clinic/ClinicCard';
import { cn } from '@/lib/utils';
import type { Clinic, PaginatedResponse } from '@/types';

const TABS = [
  { id: 'top-rated', label: 'Top Rated', sort: 'rating' },
  { id: 'nearest', label: 'Nearest', sort: 'distance' },
  { id: 'cheapest', label: 'Cheapest', sort: 'price_asc' },
  { id: 'emergency', label: 'Emergency', sort: 'rating', emergency: true },
];

// Skeleton card for loading state
function ClinicCardSkeleton() {
  return (
    <div className="bg-white rounded-2xl border border-gray-100 overflow-hidden animate-shimmer">
      <div className="h-44 bg-gray-100" />
      <div className="p-4 space-y-3">
        <div className="h-4 bg-gray-100 rounded-full w-3/4" />
        <div className="h-3 bg-gray-100 rounded-full w-1/2" />
        <div className="h-3 bg-gray-100 rounded-full w-full" />
        <div className="flex gap-2">
          <div className="h-6 w-16 bg-gray-100 rounded-full" />
          <div className="h-6 w-20 bg-gray-100 rounded-full" />
        </div>
        <div className="flex justify-between items-center pt-2 border-t border-gray-50">
          <div className="h-5 w-24 bg-gray-100 rounded" />
          <div className="h-9 w-24 bg-gray-100 rounded-xl" />
        </div>
      </div>
    </div>
  );
}

export default function FeaturedClinicsSection() {
  const [activeTab, setActiveTab] = useState(TABS[0]);

  const { data, isLoading, isError } = useQuery<PaginatedResponse<Clinic>>({
    queryKey: ['featured-clinics', activeTab.id],
    queryFn: async () => {
      const params: Record<string, string | boolean | number> = {
        sort: activeTab.sort,
        page_size: 6,
      };
      if ('emergency' in activeTab && activeTab.emergency) {
        params.emergency = true;
      }
      const res = await clinicsAPI.list(params as Parameters<typeof clinicsAPI.list>[0]);
      return res.data;
    },
    staleTime: 5 * 60 * 1000,
  });

  const clinics = data?.results ?? [];

  return (
    <section className="py-16 lg:py-24 bg-background">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5 }}
          className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-8"
        >
          <div>
            <span className="inline-flex items-center px-4 py-1.5 bg-primary-100 text-primary-700 rounded-full text-sm font-semibold mb-3">
              🏆 Featured Clinics
            </span>
            <h2 className="text-3xl md:text-4xl font-extrabold text-gray-900">
              Top Rated Clinics <span className="gradient-text">Near You</span>
            </h2>
          </div>
          <Link
            href="/clinics"
            className="flex items-center gap-2 text-primary-600 font-semibold hover:text-primary-700 transition-colors whitespace-nowrap"
          >
            View All <ArrowRight className="w-4 h-4" />
          </Link>
        </motion.div>

        {/* Filter Tabs */}
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.4, delay: 0.1 }}
          className="flex gap-2 mb-8 overflow-x-auto scrollbar-hide pb-1"
        >
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab)}
              className={cn(
                'px-5 py-2.5 rounded-xl text-sm font-semibold whitespace-nowrap transition-all duration-200 border',
                activeTab.id === tab.id
                  ? 'bg-primary-500 text-white border-primary-500 shadow-md'
                  : 'bg-white text-gray-600 border-gray-200 hover:border-primary-300 hover:text-primary-600'
              )}
            >
              {tab.label}
            </button>
          ))}
        </motion.div>

        {/* Clinic Grid */}
        {isLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {Array.from({ length: 6 }).map((_, i) => (
              <ClinicCardSkeleton key={i} />
            ))}
          </div>
        ) : isError ? (
          <div className="text-center py-16 text-gray-400">
            <div className="text-5xl mb-4">😕</div>
            <p className="text-lg font-medium text-gray-500">Failed to load clinics</p>
            <p className="text-sm mt-2">Please check your connection and try again.</p>
          </div>
        ) : clinics.length === 0 ? (
          <div className="text-center py-16">
            <div className="text-5xl mb-4">🔍</div>
            <p className="text-lg font-medium text-gray-500">No clinics found</p>
          </div>
        ) : (
          <motion.div
            key={activeTab.id}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.3 }}
            className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6"
          >
            {clinics.map((clinic, i) => (
              <motion.div
                key={clinic.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: i * 0.07 }}
              >
                <ClinicCard
                  clinic={clinic}
                  showDistance={activeTab.id === 'nearest'}
                />
              </motion.div>
            ))}
          </motion.div>
        )}

        {/* Bottom CTA */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5 }}
          className="text-center mt-12"
        >
          <Link
            href="/clinics"
            className="inline-flex items-center gap-2 px-8 py-4 bg-white border-2 border-primary-200 text-primary-700 font-semibold rounded-xl hover:bg-primary-50 hover:border-primary-400 transition-all duration-200 shadow-card hover:shadow-hover-card"
          >
            Browse All 500+ Clinics <ArrowRight className="w-4 h-4" />
          </Link>
        </motion.div>
      </div>
    </section>
  );
}
