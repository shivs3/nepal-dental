'use client';

import { motion } from 'framer-motion';
import { Star, Shield, Clock, MapPin } from 'lucide-react';
import SearchBar from './SearchBar';

const STATS = [
  { label: 'Verified Clinics', value: '500+', icon: Shield },
  { label: 'Happy Patients', value: '10,000+', icon: Star },
  { label: 'Cities Covered', value: '50+', icon: MapPin },
  { label: 'Avg. Rating', value: '4.8★', icon: Clock },
];

const FLOATING_CARDS = [
  {
    id: 1,
    title: 'Next Available',
    subtitle: 'Dr. Asha Karki — Today 2:00 PM',
    tag: 'Open Now',
    tagColor: 'bg-emerald-100 text-emerald-700',
    icon: '🦷',
    position: 'top-12 right-4 md:right-8',
  },
  {
    id: 2,
    title: 'AI Verified',
    subtitle: 'Smile Care Dental, Kathmandu',
    tag: '4.9 ★',
    tagColor: 'bg-amber-100 text-amber-700',
    icon: '⭐',
    position: 'bottom-32 right-4 md:right-8',
  },
  {
    id: 3,
    title: 'Emergency',
    subtitle: '3 clinics open near you',
    tag: '24/7',
    tagColor: 'bg-red-100 text-red-700',
    icon: '🚨',
    position: 'bottom-16 left-4 md:left-8',
  },
];

export default function HeroSection() {
  return (
    <section className="relative min-h-[90vh] flex items-center overflow-hidden bg-gradient-hero pt-16">
      {/* Background decoration */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-24 -right-24 w-96 h-96 bg-primary-100/60 rounded-full blur-3xl" />
        <div className="absolute top-1/2 -left-24 w-72 h-72 bg-cyan-100/40 rounded-full blur-3xl" />
        <div className="absolute bottom-0 right-1/3 w-64 h-64 bg-primary-50/80 rounded-full blur-2xl" />
        {/* Grid pattern */}
        <svg
          className="absolute inset-0 w-full h-full opacity-[0.03]"
          xmlns="http://www.w3.org/2000/svg"
        >
          <defs>
            <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#10B981" strokeWidth="1" />
            </pattern>
          </defs>
          <rect width="100%" height="100%" fill="url(#grid)" />
        </svg>
      </div>

      <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full py-12 lg:py-20">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 lg:gap-16 items-center">
          {/* Left Content */}
          <div className="text-center lg:text-left">
            {/* Badge */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
              className="inline-flex items-center gap-2 px-4 py-2 bg-primary-100 text-primary-700 rounded-full text-sm font-semibold mb-6"
            >
              <span className="w-2 h-2 rounded-full bg-primary-500 animate-pulse" />
              Nepal&apos;s #1 Dental Booking Platform
            </motion.div>

            {/* Headline */}
            <motion.h1
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.1 }}
              className="text-4xl sm:text-5xl lg:text-6xl font-extrabold text-gray-900 leading-tight mb-6"
            >
              Find & Book The{' '}
              <span className="relative inline-block">
                <span className="gradient-text">Best Dental</span>
                <svg
                  className="absolute -bottom-2 left-0 w-full"
                  viewBox="0 0 300 12"
                  fill="none"
                  xmlns="http://www.w3.org/2000/svg"
                >
                  <path
                    d="M2 8C50 3 100 3 150 6C200 9 250 4 298 2"
                    stroke="#10B981"
                    strokeWidth="3"
                    strokeLinecap="round"
                    opacity="0.5"
                  />
                </svg>
              </span>{' '}
              <br />
              Clinic in Nepal
            </motion.h1>

            {/* Subheadline */}
            <motion.p
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.2 }}
              className="text-lg text-gray-500 mb-8 max-w-xl mx-auto lg:mx-0 leading-relaxed"
            >
              Compare 500+ verified dental clinics across Nepal. Book online in seconds,
              pay via Khalti or eSewa, and let our AI assistant guide you to the perfect dentist.
            </motion.p>

            {/* Search Bar */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.3 }}
            >
              <SearchBar variant="hero" />
            </motion.div>

            {/* Quick tags */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.6, delay: 0.4 }}
              className="mt-4 flex flex-wrap gap-2 justify-center lg:justify-start"
            >
              <span className="text-sm text-gray-400 self-center mr-1">Popular:</span>
              {['Teeth Cleaning', 'Root Canal', 'Braces', 'Whitening', 'Implants'].map((tag) => (
                <a
                  key={tag}
                  href={`/clinics?service=${tag.toLowerCase().replace(' ', '-')}`}
                  className="px-3 py-1 text-xs font-medium bg-white border border-gray-200 text-gray-600 rounded-full hover:border-primary-300 hover:text-primary-600 hover:bg-primary-50 transition-all duration-200"
                >
                  {tag}
                </a>
              ))}
            </motion.div>
          </div>

          {/* Right: Illustration + Floating Cards */}
          <div className="relative hidden lg:flex items-center justify-center">
            {/* Main illustration */}
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.7, delay: 0.2 }}
              className="relative w-80 h-80 xl:w-96 xl:h-96"
            >
              {/* Gradient circle background */}
              <div className="absolute inset-0 rounded-full bg-gradient-to-br from-primary-100 to-cyan-100 shadow-[0_0_80px_rgba(16,185,129,0.2)]" />

              {/* Center dental illustration (CSS-only) */}
              <div className="absolute inset-8 rounded-full bg-white shadow-inner flex items-center justify-center">
                <div className="text-center">
                  <div className="text-8xl mb-2 animate-bounce-gentle">🦷</div>
                  <div className="text-primary-600 font-bold text-sm">Healthy Smile</div>
                  <div className="text-gray-400 text-xs">Verified Professionals</div>
                </div>
              </div>

              {/* Orbiting elements */}
              <motion.div
                className="absolute -top-2 left-1/2 -translate-x-1/2 w-12 h-12 rounded-full bg-primary-500 text-white flex items-center justify-center text-xl shadow-lg"
                animate={{ rotate: 360 }}
                transition={{ duration: 20, repeat: Infinity, ease: 'linear' }}
                style={{ transformOrigin: '50% 200px' }}
              >
                <span>😁</span>
              </motion.div>
            </motion.div>

            {/* Floating Cards */}
            {FLOATING_CARDS.map((card, i) => (
              <motion.div
                key={card.id}
                initial={{ opacity: 0, x: 20, y: 20 }}
                animate={{ opacity: 1, x: 0, y: 0 }}
                transition={{ duration: 0.5, delay: 0.5 + i * 0.15 }}
                className={`absolute ${card.position} glass-card p-3 min-w-[180px] shadow-card`}
              >
                <div className="flex items-center gap-2.5">
                  <div className="text-xl">{card.icon}</div>
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-gray-700 truncate">{card.title}</div>
                    <div className="text-xs text-gray-400 truncate">{card.subtitle}</div>
                  </div>
                  <span className={`ml-auto px-2 py-0.5 rounded-full text-xs font-semibold ${card.tagColor} flex-shrink-0`}>
                    {card.tag}
                  </span>
                </div>
              </motion.div>
            ))}
          </div>
        </div>

        {/* Stats Strip */}
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.5 }}
          className="mt-16 grid grid-cols-2 md:grid-cols-4 gap-4"
        >
          {STATS.map(({ label, value, icon: Icon }) => (
            <div
              key={label}
              className="flex flex-col sm:flex-row items-center sm:items-start gap-3 bg-white/70 backdrop-blur-sm rounded-2xl px-4 py-4 border border-primary-100 shadow-card"
            >
              <div className="w-10 h-10 rounded-xl bg-primary-100 flex items-center justify-center flex-shrink-0">
                <Icon className="w-5 h-5 text-primary-600" />
              </div>
              <div className="text-center sm:text-left">
                <div className="text-2xl font-extrabold text-gray-900">{value}</div>
                <div className="text-xs text-gray-500 font-medium">{label}</div>
              </div>
            </div>
          ))}
        </motion.div>
      </div>
    </section>
  );
}
