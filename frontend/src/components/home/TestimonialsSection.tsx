'use client';
import { motion } from 'framer-motion';
import { Star, Quote } from 'lucide-react';

const testimonials = [
  {
    id: 1,
    name: 'Priya Shrestha',
    location: 'Kathmandu',
    rating: 5,
    text: 'I had a terrible toothache at midnight and NepalDental helped me find an emergency clinic within minutes. The AI assistant even told me what to expect before I arrived. Absolutely lifesaving service!',
    clinic: 'Smile Care Dental, Thamel',
    initials: 'PS',
    color: 'bg-primary',
  },
  {
    id: 2,
    name: 'Rajesh Thapa',
    location: 'Lalitpur',
    rating: 5,
    text: 'Comparing prices across clinics saved me NPR 8,000 on my braces treatment. I found an equally qualified orthodontist in Patan at half the price of the Kathmandu clinic I was initially considering.',
    clinic: 'Perfect Smile Orthodontics, Patan',
    initials: 'RT',
    color: 'bg-accent',
  },
  {
    id: 3,
    name: 'Sita Maharjan',
    location: 'Bhaktapur',
    rating: 5,
    text: 'The booking process is so smooth. I selected my dentist, chose a time slot, and got a confirmation SMS instantly. No more long waits or phone calls. The dental AI assistant is also surprisingly helpful!',
    clinic: 'Bhaktapur Dental Center',
    initials: 'SM',
    color: 'bg-secondary',
  },
];

export default function TestimonialsSection() {
  return (
    <section className="py-20 px-4 bg-gradient-to-b from-background to-white">
      <div className="max-w-6xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-14"
        >
          <span className="inline-block bg-primary/10 text-primary text-sm font-semibold px-4 py-1.5 rounded-full mb-4">
            Patient Stories
          </span>
          <h2 className="text-3xl md:text-4xl font-bold text-gray-900 mb-4">
            Trusted by Thousands Across Nepal
          </h2>
          <p className="text-gray-600 text-lg max-w-2xl mx-auto">
            Real patients, real experiences. See why Nepal's dental patients choose NepalDental.
          </p>
        </motion.div>

        <div className="grid md:grid-cols-3 gap-8">
          {testimonials.map((t, i) => (
            <motion.div
              key={t.id}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.1 }}
              className="bg-white rounded-3xl p-8 shadow-card hover:shadow-hover-card transition-all duration-300 border border-gray-100 relative"
            >
              <Quote className="absolute top-6 right-6 w-8 h-8 text-primary/10" />

              <div className="flex items-center gap-1 mb-4">
                {Array.from({ length: t.rating }).map((_, j) => (
                  <Star key={j} className="w-4 h-4 fill-yellow-400 text-yellow-400" />
                ))}
              </div>

              <p className="text-gray-700 leading-relaxed mb-6 text-sm">"{t.text}"</p>

              <div className="flex items-center gap-3 pt-4 border-t border-gray-100">
                <div className={`w-10 h-10 ${t.color} rounded-full flex items-center justify-center text-white font-bold text-sm flex-shrink-0`}>
                  {t.initials}
                </div>
                <div>
                  <p className="font-semibold text-gray-900 text-sm">{t.name}</p>
                  <p className="text-xs text-gray-500">{t.location} · {t.clinic}</p>
                </div>
              </div>
            </motion.div>
          ))}
        </div>

        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          className="mt-14 grid grid-cols-2 md:grid-cols-4 gap-6 text-center"
        >
          {[
            { value: '500+', label: 'Verified Clinics' },
            { value: '15,000+', label: 'Patients Served' },
            { value: '4.8★', label: 'Average Rating' },
            { value: '77', label: 'Districts Covered' },
          ].map((stat) => (
            <div key={stat.label} className="bg-white rounded-2xl p-6 shadow-card border border-gray-100">
              <div className="text-3xl font-bold text-primary mb-1">{stat.value}</div>
              <div className="text-gray-600 text-sm">{stat.label}</div>
            </div>
          ))}
        </motion.div>
      </div>
    </section>
  );
}
