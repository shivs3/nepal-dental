'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Heart, MapPin, Clock, Shield, Zap, Star } from 'lucide-react';
import { cn, formatCurrency, formatDistance } from '@/lib/utils';
import type { Clinic } from '@/types';

interface ClinicCardProps {
  clinic: Clinic;
  showDistance?: boolean;
  className?: string;
}

function StarRating({ rating }: { rating: number }) {
  return (
    <div className="flex items-center gap-0.5">
      {[1, 2, 3, 4, 5].map((star) => (
        <svg
          key={star}
          className={cn(
            'w-3.5 h-3.5',
            star <= Math.round(rating) ? 'text-amber-400 fill-amber-400' : 'text-gray-200 fill-gray-200'
          )}
          viewBox="0 0 20 20"
          xmlns="http://www.w3.org/2000/svg"
        >
          <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
        </svg>
      ))}
    </div>
  );
}

export default function ClinicCard({ clinic, showDistance = false, className }: ClinicCardProps) {
  const [isFavorited, setIsFavorited] = useState(false);

  const topServices = clinic.services?.slice(0, 3) ?? [];

  return (
    <div
      className={cn(
        'group relative bg-white rounded-2xl border border-primary-50 shadow-card hover:shadow-hover-card hover:-translate-y-1 transition-all duration-300 overflow-hidden flex flex-col',
        className
      )}
    >
      {/* Cover Image */}
      <div className="relative h-44 bg-gradient-to-br from-primary-100 to-cyan-100 overflow-hidden flex-shrink-0">
        {clinic.cover_image ? (
          <img
            src={clinic.cover_image}
            alt={clinic.name}
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center">
            <div className="text-center">
              <div className="text-5xl mb-1">🦷</div>
              <div className="text-xs text-primary-600 font-medium">{clinic.city}</div>
            </div>
          </div>
        )}

        {/* Overlay Badges */}
        <div className="absolute top-3 left-3 flex gap-2">
          {clinic.is_verified && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-primary-500 text-white text-xs font-semibold rounded-full shadow-sm">
              <Shield className="w-3 h-3" /> Verified
            </span>
          )}
          {clinic.is_emergency && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-red-500 text-white text-xs font-semibold rounded-full shadow-sm">
              <Zap className="w-3 h-3" /> 24/7
            </span>
          )}
        </div>

        {/* Open/Closed Badge */}
        <div className="absolute top-3 right-12">
          <span
            className={cn(
              'inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold',
              clinic.is_open_now
                ? 'bg-emerald-100 text-emerald-700'
                : 'bg-gray-100 text-gray-600'
            )}
          >
            <span className={cn('w-1.5 h-1.5 rounded-full mr-1', clinic.is_open_now ? 'bg-emerald-500' : 'bg-gray-400')} />
            {clinic.is_open_now ? 'Open' : 'Closed'}
          </span>
        </div>

        {/* Favorite Button */}
        <button
          onClick={(e) => {
            e.preventDefault();
            setIsFavorited(!isFavorited);
          }}
          className="absolute top-2.5 right-2.5 w-8 h-8 rounded-full bg-white/90 backdrop-blur-sm flex items-center justify-center shadow-sm hover:scale-110 transition-transform"
          aria-label={isFavorited ? 'Remove from favorites' : 'Add to favorites'}
        >
          <Heart
            className={cn(
              'w-4 h-4 transition-colors',
              isFavorited ? 'text-red-500 fill-red-500' : 'text-gray-400'
            )}
          />
        </button>

        {/* Logo */}
        {clinic.logo && (
          <div className="absolute bottom-3 right-3 w-10 h-10 rounded-xl bg-white shadow-sm border border-white overflow-hidden">
            <img src={clinic.logo} alt={`${clinic.name} logo`} className="w-full h-full object-contain p-1" />
          </div>
        )}
      </div>

      {/* Content */}
      <div className="flex flex-col flex-1 p-4">
        {/* Name & Rating */}
        <div className="flex items-start justify-between gap-2 mb-2">
          <h3 className="font-bold text-gray-900 text-base leading-tight group-hover:text-primary-600 transition-colors line-clamp-2">
            {clinic.name}
          </h3>
          <div className="flex-shrink-0 flex flex-col items-end">
            <div className="flex items-center gap-1">
              <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400" />
              <span className="text-sm font-bold text-gray-800">{(clinic.rating ?? 0).toFixed(1)}</span>
            </div>
            <span className="text-xs text-gray-400">({clinic.review_count})</span>
          </div>
        </div>

        {/* Stars */}
        <StarRating rating={clinic.rating ?? 0} />

        {/* Location */}
        <div className="flex items-center gap-1.5 mt-2.5 mb-3">
          <MapPin className="w-3.5 h-3.5 text-primary-500 flex-shrink-0" />
          <span className="text-sm text-gray-500 truncate">
            {clinic.address ? `${clinic.address.split(',')[0]}, ` : ''}{clinic.city}
          </span>
          {showDistance && clinic.distance != null && (
            <span className="ml-auto text-xs font-medium text-primary-600 bg-primary-50 px-2 py-0.5 rounded-full flex-shrink-0">
              {formatDistance(clinic.distance)}
            </span>
          )}
        </div>

        {/* Opening Hours indicator */}
        <div className="flex items-center gap-1.5 mb-3">
          <Clock className="w-3.5 h-3.5 text-gray-400 flex-shrink-0" />
          <span className="text-xs text-gray-400">
            {clinic.is_open_now ? 'Open now' : 'Currently closed'}
          </span>
        </div>

        {/* Services chips */}
        {topServices.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mb-3">
            {topServices.map((service) => (
              <span
                key={service.id}
                className="px-2 py-0.5 text-xs font-medium bg-gray-100 text-gray-600 rounded-full truncate max-w-[100px]"
              >
                {service.name}
              </span>
            ))}
            {(clinic.services?.length ?? 0) > 3 && (
              <span className="px-2 py-0.5 text-xs font-medium bg-primary-50 text-primary-600 rounded-full">
                +{(clinic.services?.length ?? 0) - 3} more
              </span>
            )}
          </div>
        )}

        {/* Price Range & CTA */}
        <div className="mt-auto flex items-center justify-between pt-3 border-t border-gray-50">
          <div>
            <div className="text-xs text-gray-400">Starting from</div>
            <div className="text-sm font-bold text-gray-800">
              {formatCurrency(clinic.price_range_min ?? 0)}
            </div>
          </div>
          <Link
            href={`/clinics/${clinic.slug}`}
            className="px-4 py-2 bg-primary-500 hover:bg-primary-600 text-white text-sm font-semibold rounded-xl shadow-sm hover:shadow-md transition-all duration-200 hover:-translate-y-0.5"
          >
            Book Now
          </Link>
        </div>
      </div>
    </div>
  );
}
