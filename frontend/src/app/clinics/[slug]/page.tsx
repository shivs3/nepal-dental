'use client';
import { useParams, useRouter } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import Link from 'next/link';
import {
  Star, MapPin, Phone, Globe, Clock, CheckCircle2, Shield,
  Zap, ArrowLeft, ChevronRight, Calendar, Heart,
} from 'lucide-react';
import { api } from '@/lib/api';
import { formatCurrency } from '@/lib/utils';
import type { Clinic } from '@/types';

const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const DAY_KEYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];

function StarRow({ rating }: { rating: number }) {
  return (
    <div className="flex items-center gap-0.5">
      {[1, 2, 3, 4, 5].map(n => (
        <Star key={n} className={`w-4 h-4 ${n <= Math.round(rating) ? 'fill-yellow-400 text-yellow-400' : 'text-gray-200'}`} />
      ))}
    </div>
  );
}

function SkeletonDetail() {
  return (
    <div className="animate-pulse">
      <div className="h-64 bg-gray-200 rounded-2xl mb-8" />
      <div className="h-8 bg-gray-200 rounded w-1/2 mb-4" />
      <div className="h-4 bg-gray-200 rounded w-1/3 mb-8" />
      <div className="grid md:grid-cols-3 gap-4">
        {[1,2,3,4,5,6].map(i => <div key={i} className="h-24 bg-gray-200 rounded-xl" />)}
      </div>
    </div>
  );
}

export default function ClinicDetailPage() {
  const { slug } = useParams<{ slug: string }>();
  const router = useRouter();

  const { data, isLoading, isError } = useQuery<Clinic>({
    queryKey: ['clinic', slug],
    queryFn: () => api.clinics.getBySlug(slug).then(r => r.data.data ?? r.data),
    enabled: !!slug,
  });

  if (isLoading) return (
    <div className="max-w-6xl mx-auto px-4 pt-10 pb-20"><SkeletonDetail /></div>
  );

  if (isError || !data) return (
    <div className="text-center py-32">
      <p className="text-xl text-gray-700 mb-4">Clinic not found</p>
      <Link href="/clinics" className="text-primary font-medium hover:underline">← Back to clinics</Link>
    </div>
  );

  const clinic = data;

  return (
    <div className="min-h-screen bg-background pb-20">
      {/* Cover */}
      <div className="h-64 md:h-80 bg-gradient-to-br from-primary/20 via-secondary/10 to-accent/10 relative overflow-hidden">
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="text-8xl opacity-20">🏥</div>
        </div>
        {clinic.cover_image && (
          <img src={clinic.cover_image} alt={clinic.name} className="w-full h-full object-cover" />
        )}
        <div className="absolute inset-0 bg-gradient-to-t from-black/50 to-transparent" />
        <button onClick={() => router.back()} className="absolute top-4 left-4 bg-white/90 backdrop-blur-sm p-2.5 rounded-xl hover:bg-white transition-colors">
          <ArrowLeft className="w-5 h-5 text-gray-700" />
        </button>
      </div>

      <div className="max-w-6xl mx-auto px-4">
        <div className="grid lg:grid-cols-3 gap-8 -mt-8 relative z-10">
          {/* Main Content */}
          <div className="lg:col-span-2">
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
              className="bg-white rounded-2xl shadow-card p-6 mb-6">
              <div className="flex items-start justify-between flex-wrap gap-4">
                <div className="flex items-start gap-4">
                  {clinic.logo ? (
                    <img src={clinic.logo} alt="logo" className="w-16 h-16 rounded-xl object-cover border border-gray-100" />
                  ) : (
                    <div className="w-16 h-16 bg-primary/10 rounded-xl flex items-center justify-center text-2xl">🦷</div>
                  )}
                  <div>
                    <h1 className="text-2xl font-bold text-gray-900 mb-1">{clinic.name}</h1>
                    <div className="flex items-center gap-2 flex-wrap">
                      {clinic.is_verified && (
                        <span className="flex items-center gap-1 text-xs bg-primary/10 text-primary font-medium px-2.5 py-1 rounded-full">
                          <CheckCircle2 className="w-3 h-3" /> Verified
                        </span>
                      )}
                      {clinic.is_emergency_available && (
                        <span className="flex items-center gap-1 text-xs bg-red-100 text-red-600 font-medium px-2.5 py-1 rounded-full">
                          <Zap className="w-3 h-3" /> Emergency
                        </span>
                      )}
                    </div>
                  </div>
                </div>
                <div className="text-right">
                  <div className="flex items-center justify-end gap-1 mb-1">
                    <StarRow rating={clinic.average_rating ?? 0} />
                    <span className="font-bold text-gray-900">{(clinic.average_rating ?? 0).toFixed(1)}</span>
                  </div>
                  <p className="text-sm text-gray-500">{clinic.total_reviews} reviews</p>
                </div>
              </div>

              <div className="mt-5 pt-5 border-t border-gray-100 space-y-2 text-sm text-gray-600">
                <div className="flex items-center gap-2"><MapPin className="w-4 h-4 text-primary flex-shrink-0" />{clinic.address}, {clinic.city}</div>
                {clinic.phone && <div className="flex items-center gap-2"><Phone className="w-4 h-4 text-primary flex-shrink-0" />{clinic.phone}</div>}
                {clinic.website && <div className="flex items-center gap-2"><Globe className="w-4 h-4 text-primary flex-shrink-0" /><a href={clinic.website} target="_blank" rel="noreferrer" className="text-primary hover:underline">{clinic.website}</a></div>}
              </div>
            </motion.div>

            {/* About */}
            {clinic.description && (
              <div className="bg-white rounded-2xl shadow-card p-6 mb-6">
                <h2 className="text-lg font-bold text-gray-900 mb-3">About</h2>
                <p className="text-gray-600 leading-relaxed">{clinic.description}</p>
              </div>
            )}

            {/* Services */}
            {clinic.services && clinic.services.length > 0 && (
              <div className="bg-white rounded-2xl shadow-card p-6 mb-6">
                <h2 className="text-lg font-bold text-gray-900 mb-4">Services & Pricing</h2>
                <div className="divide-y divide-gray-100">
                  {clinic.services.map((service: any) => (
                    <div key={service.id} className="flex items-center justify-between py-3">
                      <div>
                        <p className="font-medium text-gray-900">{service.name}</p>
                        {service.description && <p className="text-sm text-gray-500 mt-0.5">{service.description}</p>}
                      </div>
                      <div className="text-right flex-shrink-0 ml-4">
                        <p className="font-semibold text-primary">
                          {service.price_min && service.price_max
                            ? `${formatCurrency(service.price_min)} – ${formatCurrency(service.price_max)}`
                            : service.price_min
                            ? `From ${formatCurrency(service.price_min)}`
                            : 'Call for price'}
                        </p>
                        {service.duration_minutes && (
                          <p className="text-xs text-gray-400">{service.duration_minutes} min</p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Opening Hours */}
            {clinic.opening_hours && (
              <div className="bg-white rounded-2xl shadow-card p-6">
                <h2 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
                  <Clock className="w-5 h-5 text-primary" /> Opening Hours
                </h2>
                <div className="space-y-2">
                  {DAY_KEYS.map((key, idx) => {
                    const oh = clinic.opening_hours as Record<string, { open: string; close: string; is_closed?: boolean }> | undefined;
                    const hours = oh?.[key];
                    const today = new Date().getDay();
                    const isToday = today === (idx + 1) % 7;
                    return (
                      <div key={key} className={`flex justify-between text-sm py-1.5 px-3 rounded-lg ${isToday ? 'bg-primary/5 font-medium' : ''}`}>
                        <span className={isToday ? 'text-primary' : 'text-gray-600'}>{DAYS[idx]}</span>
                        <span className={hours?.is_closed ? 'text-red-500' : isToday ? 'text-primary' : 'text-gray-800'}>
                          {hours?.is_closed ? 'Closed' : hours ? `${hours.open} – ${hours.close}` : '–'}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          {/* Sidebar — Booking CTA */}
          <div className="lg:col-span-1">
            <div className="sticky top-24 space-y-4">
              <div className="bg-white rounded-2xl shadow-card p-6">
                <h3 className="text-lg font-bold text-gray-900 mb-1">Book an Appointment</h3>
                <p className="text-sm text-gray-500 mb-5">Quick, easy, confirmed instantly.</p>
                <Link
                  href={`/book?clinic=${clinic.id}`}
                  className="w-full flex items-center justify-center gap-2 bg-primary text-white font-semibold py-3.5 rounded-xl hover:bg-primary/90 transition-colors shadow-md shadow-primary/20 mb-3"
                >
                  <Calendar className="w-4 h-4" /> Book Now
                </Link>
                {clinic.is_emergency_available && (
                  <Link
                    href={`/emergency?clinic=${clinic.id}`}
                    className="w-full flex items-center justify-center gap-2 bg-red-50 text-red-600 font-semibold py-3.5 rounded-xl hover:bg-red-100 transition-colors border border-red-100"
                  >
                    <Zap className="w-4 h-4" /> Emergency Booking
                  </Link>
                )}
              </div>

              <div className="bg-white rounded-2xl shadow-card p-5">
                <div className="space-y-3 text-sm">
                  {clinic.accepts_insurance && (
                    <div className="flex items-center gap-2 text-gray-600">
                      <Shield className="w-4 h-4 text-primary" /> Insurance Accepted
                    </div>
                  )}
                  {clinic.parking_available && (
                    <div className="flex items-center gap-2 text-gray-600">
                      <CheckCircle2 className="w-4 h-4 text-primary" /> Parking Available
                    </div>
                  )}
                  {clinic.is_emergency_available && (
                    <div className="flex items-center gap-2 text-gray-600">
                      <Zap className="w-4 h-4 text-red-500" /> 24/7 Emergency
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
