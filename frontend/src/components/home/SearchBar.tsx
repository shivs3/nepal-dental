'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Search, MapPin, Stethoscope, Navigation, Zap, Star, Clock, DollarSign } from 'lucide-react';
import { NEPALI_CITIES, SPECIALIZATIONS, cn } from '@/lib/utils';

interface SearchBarProps {
  variant?: 'hero' | 'compact' | 'full';
  defaultCity?: string;
  defaultSpecialty?: string;
}

const QUICK_FILTERS = [
  { label: 'Emergency', icon: Zap, param: 'emergency=true', color: 'bg-red-50 text-red-600 border-red-200 hover:bg-red-100' },
  { label: 'Open Now', icon: Clock, param: 'open_now=true', color: 'bg-emerald-50 text-emerald-700 border-emerald-200 hover:bg-emerald-100' },
  { label: 'Top Rated', icon: Star, param: 'sort=rating', color: 'bg-amber-50 text-amber-700 border-amber-200 hover:bg-amber-100' },
  { label: 'Cheapest', icon: DollarSign, param: 'sort=price_asc', color: 'bg-blue-50 text-blue-700 border-blue-200 hover:bg-blue-100' },
];

export default function SearchBar({ variant = 'hero', defaultCity = '', defaultSpecialty = '' }: SearchBarProps) {
  const router = useRouter();
  const [city, setCity] = useState(defaultCity);
  const [specialty, setSpecialty] = useState(defaultSpecialty);
  const [isLocating, setIsLocating] = useState(false);

  const handleSearch = (extraParams = '') => {
    const params = new URLSearchParams();
    if (city) params.set('city', city);
    if (specialty) params.set('specialty', specialty);
    if (extraParams) {
      const extra = new URLSearchParams(extraParams);
      extra.forEach((v, k) => params.set(k, v));
    }
    router.push(`/clinics?${params.toString()}`);
  };

  const handleGeoLocation = () => {
    if (!navigator.geolocation) return;
    setIsLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setIsLocating(false);
        const params = new URLSearchParams({
          lat: pos.coords.latitude.toString(),
          lng: pos.coords.longitude.toString(),
          sort: 'distance',
        });
        if (specialty) params.set('specialty', specialty);
        router.push(`/clinics?${params.toString()}`);
      },
      () => {
        setIsLocating(false);
      }
    );
  };

  const isHero = variant === 'hero';

  return (
    <div className={cn('w-full', isHero ? 'max-w-2xl mx-auto lg:mx-0' : 'max-w-full')}>
      {/* Main Search Box */}
      <div className="bg-white rounded-2xl shadow-hover-card border border-primary-100 p-2 flex flex-col sm:flex-row gap-2">
        {/* City Dropdown */}
        <div className="flex items-center gap-2 flex-1 px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 focus-within:border-primary-400 focus-within:ring-2 focus-within:ring-primary-100 transition-all">
          <MapPin className="w-4 h-4 text-primary-500 flex-shrink-0" />
          <select
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="w-full bg-transparent text-sm text-gray-700 focus:outline-none cursor-pointer"
            aria-label="Select city"
          >
            <option value="">All Cities</option>
            {NEPALI_CITIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>

        {/* Divider */}
        <div className="hidden sm:block w-px bg-gray-200 self-stretch my-1" />

        {/* Specialty Dropdown */}
        <div className="flex items-center gap-2 flex-1 px-3 py-2 rounded-xl bg-gray-50 border border-gray-200 focus-within:border-primary-400 focus-within:ring-2 focus-within:ring-primary-100 transition-all">
          <Stethoscope className="w-4 h-4 text-primary-500 flex-shrink-0" />
          <select
            value={specialty}
            onChange={(e) => setSpecialty(e.target.value)}
            className="w-full bg-transparent text-sm text-gray-700 focus:outline-none cursor-pointer"
            aria-label="Select specialty"
          >
            <option value="">All Services</option>
            {SPECIALIZATIONS.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>

        {/* Search Button */}
        <button
          onClick={() => handleSearch()}
          className="flex items-center justify-center gap-2 px-6 py-3 bg-primary-500 hover:bg-primary-600 text-white font-semibold rounded-xl transition-all duration-200 shadow-md hover:shadow-lg hover:-translate-y-0.5 active:translate-y-0 whitespace-nowrap"
        >
          <Search className="w-4 h-4" />
          Find Clinics
        </button>
      </div>

      {/* Secondary Row */}
      <div className="flex items-center gap-3 mt-3 flex-wrap">
        {/* Use My Location */}
        <button
          onClick={handleGeoLocation}
          disabled={isLocating}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-primary-700 bg-primary-50 border border-primary-200 rounded-full hover:bg-primary-100 transition-all duration-200 disabled:opacity-60"
        >
          <Navigation className={cn('w-3 h-3', isLocating && 'animate-spin')} />
          {isLocating ? 'Locating...' : 'Use my location'}
        </button>

        <div className="w-px h-4 bg-gray-200" />

        {/* Quick filter chips */}
        <div className="flex flex-wrap gap-2">
          {QUICK_FILTERS.map(({ label, icon: Icon, param, color }) => (
            <button
              key={label}
              onClick={() => handleSearch(param)}
              className={cn(
                'flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium border rounded-full transition-all duration-200',
                color
              )}
            >
              <Icon className="w-3 h-3" />
              {label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
