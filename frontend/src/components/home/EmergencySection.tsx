'use client';
import Link from 'next/link';
import { motion } from 'framer-motion';
import { Phone, Clock, Shield, Zap, MapPin } from 'lucide-react';

const features = [
  { icon: Clock, text: '24/7 Emergency Clinics Available' },
  { icon: Zap, text: 'Instant Booking — No Wait' },
  { icon: Shield, text: 'All Clinics Verified & Trusted' },
  { icon: MapPin, text: 'Nearest Clinic Found in Seconds' },
];

export default function EmergencySection() {
  return (
    <section className="py-20 px-4">
      <div className="max-w-6xl mx-auto">
        <motion.div
          initial={{ opacity: 0, scale: 0.97 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5 }}
          className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-red-500 via-red-600 to-orange-500 p-10 md:p-16 text-white shadow-2xl"
        >
          {/* Background blobs */}
          <div className="absolute top-0 right-0 w-72 h-72 bg-white/10 rounded-full -translate-y-1/2 translate-x-1/4 blur-3xl pointer-events-none" />
          <div className="absolute bottom-0 left-0 w-56 h-56 bg-white/10 rounded-full translate-y-1/2 -translate-x-1/4 blur-3xl pointer-events-none" />

          <div className="relative z-10 grid md:grid-cols-2 gap-10 items-center">
            <div>
              <div className="inline-flex items-center gap-2 bg-white/20 backdrop-blur-sm text-white text-sm font-semibold px-4 py-1.5 rounded-full mb-6">
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-white opacity-75" />
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-white" />
                </span>
                Emergency Dental Care
              </div>
              <h2 className="text-4xl md:text-5xl font-bold leading-tight mb-4">
                Dental Emergency?<br />We're Here 24/7
              </h2>
              <p className="text-white/90 text-lg mb-8 leading-relaxed">
                Severe toothache, broken tooth, knocked-out tooth? Find the nearest
                emergency dental clinic in Nepal and book instantly — any time of day.
              </p>

              <div className="flex flex-col sm:flex-row gap-4">
                <Link
                  href="/emergency"
                  className="inline-flex items-center justify-center gap-2 bg-white text-red-600 font-bold px-8 py-4 rounded-xl hover:bg-red-50 transition-colors text-lg shadow-lg"
                >
                  <Zap className="w-5 h-5" />
                  Find Emergency Clinic
                </Link>
                <a
                  href="tel:102"
                  className="inline-flex items-center justify-center gap-2 bg-white/20 backdrop-blur-sm text-white font-semibold px-8 py-4 rounded-xl hover:bg-white/30 transition-colors text-lg border border-white/30"
                >
                  <Phone className="w-5 h-5" />
                  Call 102
                </a>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4">
              {features.map(({ icon: Icon, text }) => (
                <div
                  key={text}
                  className="flex items-center gap-4 bg-white/15 backdrop-blur-sm rounded-2xl p-4 border border-white/20"
                >
                  <div className="flex-shrink-0 w-11 h-11 bg-white/20 rounded-xl flex items-center justify-center">
                    <Icon className="w-5 h-5 text-white" />
                  </div>
                  <span className="text-white font-medium">{text}</span>
                </div>
              ))}
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
