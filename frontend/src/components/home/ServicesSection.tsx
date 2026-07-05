'use client';

import { motion } from 'framer-motion';
import Link from 'next/link';
import { ArrowRight } from 'lucide-react';
import { SERVICE_CATEGORIES, formatCurrency } from '@/lib/utils';

const containerVariants = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.08 } },
};

const cardVariants = {
  hidden: { opacity: 0, y: 24 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.5 } },
};

const SERVICE_ICONS: Record<string, string> = {
  cleaning: '🦷',
  filling: '🔩',
  'root-canal': '⚕️',
  braces: '😁',
  whitening: '✨',
  implants: '🦿',
  emergency: '🚨',
  kids: '👶',
};

const SERVICE_COLORS: Record<string, { bg: string; border: string; icon: string }> = {
  cleaning: { bg: 'bg-emerald-50', border: 'border-emerald-100', icon: 'bg-emerald-100' },
  filling: { bg: 'bg-blue-50', border: 'border-blue-100', icon: 'bg-blue-100' },
  'root-canal': { bg: 'bg-purple-50', border: 'border-purple-100', icon: 'bg-purple-100' },
  braces: { bg: 'bg-pink-50', border: 'border-pink-100', icon: 'bg-pink-100' },
  whitening: { bg: 'bg-amber-50', border: 'border-amber-100', icon: 'bg-amber-100' },
  implants: { bg: 'bg-cyan-50', border: 'border-cyan-100', icon: 'bg-cyan-100' },
  emergency: { bg: 'bg-red-50', border: 'border-red-100', icon: 'bg-red-100' },
  kids: { bg: 'bg-orange-50', border: 'border-orange-100', icon: 'bg-orange-100' },
};

export default function ServicesSection() {
  return (
    <section className="py-16 lg:py-24 bg-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5 }}
          className="text-center mb-12"
        >
          <span className="inline-flex items-center px-4 py-1.5 bg-primary-100 text-primary-700 rounded-full text-sm font-semibold mb-4">
            🦷 Our Services
          </span>
          <h2 className="text-3xl md:text-4xl font-extrabold text-gray-900 mb-4">
            All Dental Services, <span className="gradient-text">One Platform</span>
          </h2>
          <p className="text-lg text-gray-500 max-w-2xl mx-auto">
            From routine cleaning to complex implants — find the right specialist for every dental need across Nepal.
          </p>
        </motion.div>

        {/* Grid */}
        <motion.div
          variants={containerVariants}
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, amount: 0.1 }}
          className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-4 lg:gap-6"
        >
          {SERVICE_CATEGORIES.map((service) => {
            const colors = SERVICE_COLORS[service.id] ?? SERVICE_COLORS.cleaning;
            return (
              <motion.div key={service.id} variants={cardVariants}>
                <Link
                  href={`/clinics?service=${service.id}`}
                  className={`group flex flex-col items-center text-center p-5 lg:p-6 rounded-2xl border ${colors.bg} ${colors.border} hover:shadow-hover-card hover:-translate-y-1.5 transition-all duration-300 h-full`}
                >
                  {/* Icon */}
                  <div className={`w-14 h-14 ${colors.icon} rounded-2xl flex items-center justify-center text-3xl mb-4 group-hover:scale-110 transition-transform duration-300`}>
                    {SERVICE_ICONS[service.id] ?? '🦷'}
                  </div>

                  {/* Name */}
                  <h3 className="text-sm font-bold text-gray-800 mb-1 group-hover:text-primary-600 transition-colors">
                    {service.name}
                  </h3>

                  {/* Description */}
                  <p className="text-xs text-gray-500 mb-3 leading-relaxed hidden sm:block">
                    {service.description}
                  </p>

                  {/* Price */}
                  <div className="mt-auto">
                    <span className="text-xs font-semibold text-primary-600 bg-primary-50 px-2.5 py-1 rounded-full border border-primary-100">
                      From {formatCurrency(service.priceFrom)}
                    </span>
                  </div>
                </Link>
              </motion.div>
            );
          })}
        </motion.div>

        {/* CTA */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5, delay: 0.3 }}
          className="text-center mt-10"
        >
          <Link
            href="/clinics"
            className="inline-flex items-center gap-2 px-6 py-3 bg-primary-500 hover:bg-primary-600 text-white font-semibold rounded-xl shadow-md hover:shadow-lg transition-all duration-200 hover:-translate-y-0.5"
          >
            Browse All Clinics <ArrowRight className="w-4 h-4" />
          </Link>
        </motion.div>
      </div>
    </section>
  );
}
