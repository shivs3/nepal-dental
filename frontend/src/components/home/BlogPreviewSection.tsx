'use client';
import Link from 'next/link';
import { motion } from 'framer-motion';
import { ArrowRight, Clock } from 'lucide-react';

const posts = [
  {
    id: 1,
    slug: 'how-much-does-root-canal-cost-nepal',
    category: 'Cost Guide',
    title: 'Root Canal Cost in Nepal 2024: What to Expect',
    excerpt: 'Root canal treatment costs vary widely across Nepal. Here\'s a complete breakdown of prices by city, clinic type, and what\'s included.',
    readTime: '5 min read',
    color: 'bg-primary/10 text-primary',
  },
  {
    id: 2,
    slug: 'braces-vs-aligners-nepal',
    category: 'Treatment Guide',
    title: 'Braces vs Clear Aligners in Nepal: Which Is Right for You?',
    excerpt: 'Comparing traditional metal braces with modern clear aligners — costs, duration, comfort, and where to get them in Nepal.',
    readTime: '7 min read',
    color: 'bg-accent/10 text-accent',
  },
  {
    id: 3,
    slug: 'best-dental-clinics-kathmandu',
    category: 'Clinic Guide',
    title: 'Top 10 Best Dental Clinics in Kathmandu (2024 Review)',
    excerpt: 'We reviewed over 50 dental clinics in Kathmandu based on patient ratings, services, pricing, and hygiene. Here are the best ones.',
    readTime: '9 min read',
    color: 'bg-orange-100 text-orange-600',
  },
];

export default function BlogPreviewSection() {
  return (
    <section className="py-20 px-4 bg-white">
      <div className="max-w-6xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="flex items-end justify-between mb-12"
        >
          <div>
            <span className="inline-block bg-primary/10 text-primary text-sm font-semibold px-4 py-1.5 rounded-full mb-4">
              Dental Knowledge
            </span>
            <h2 className="text-3xl md:text-4xl font-bold text-gray-900">
              Learn About Your Dental Health
            </h2>
          </div>
          <Link
            href="/blog"
            className="hidden md:flex items-center gap-2 text-primary font-semibold hover:underline"
          >
            View all articles <ArrowRight className="w-4 h-4" />
          </Link>
        </motion.div>

        <div className="grid md:grid-cols-3 gap-8">
          {posts.map((post, i) => (
            <motion.article
              key={post.id}
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.1 }}
            >
              <Link href={`/blog/${post.slug}`} className="group block h-full">
                <div className="bg-gradient-to-br from-gray-50 to-gray-100 rounded-2xl h-44 mb-6 flex items-center justify-center group-hover:from-primary/5 group-hover:to-secondary/10 transition-all duration-300">
                  <div className="text-5xl">🦷</div>
                </div>
                <div className={`inline-block text-xs font-semibold px-3 py-1 rounded-full mb-3 ${post.color}`}>
                  {post.category}
                </div>
                <h3 className="font-bold text-gray-900 text-lg leading-snug mb-3 group-hover:text-primary transition-colors">
                  {post.title}
                </h3>
                <p className="text-gray-600 text-sm leading-relaxed mb-4 line-clamp-3">
                  {post.excerpt}
                </p>
                <div className="flex items-center gap-1 text-gray-400 text-xs">
                  <Clock className="w-3.5 h-3.5" />
                  {post.readTime}
                </div>
              </Link>
            </motion.article>
          ))}
        </div>

        <div className="mt-10 text-center md:hidden">
          <Link
            href="/blog"
            className="inline-flex items-center gap-2 text-primary font-semibold border border-primary/30 px-6 py-3 rounded-xl hover:bg-primary/5 transition-colors"
          >
            View all articles <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>
    </section>
  );
}
