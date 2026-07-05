'use client';
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import Link from 'next/link';
import { Search, Clock, ChevronRight } from 'lucide-react';
import { api } from '@/lib/api';

const CATEGORIES = ['All', 'Cost Guide', 'Treatment Guide', 'Clinic Guide', 'Oral Health', 'Prevention'];

const STATIC_POSTS = [
  { slug: 'root-canal-cost-nepal', category: 'Cost Guide', title: 'Root Canal Cost in Nepal 2024', excerpt: 'Complete price breakdown across cities.', readTime: '5 min', color: 'bg-primary/10 text-primary' },
  { slug: 'best-dental-clinics-kathmandu', category: 'Clinic Guide', title: 'Top 10 Dental Clinics in Kathmandu', excerpt: 'Reviewed 50+ clinics — here are the best.', readTime: '9 min', color: 'bg-accent/10 text-accent' },
  { slug: 'braces-cost-nepal', category: 'Cost Guide', title: 'Braces Cost in Nepal: Complete Guide', excerpt: 'Metal, ceramic, and clear aligners — all prices.', readTime: '6 min', color: 'bg-orange-100 text-orange-600' },
  { slug: 'tooth-extraction-aftercare', category: 'Treatment Guide', title: 'Tooth Extraction: What to Expect', excerpt: 'Before, during, and after your extraction.', readTime: '4 min', color: 'bg-purple-100 text-purple-600' },
  { slug: 'dental-implants-nepal', category: 'Treatment Guide', title: 'Dental Implants in Nepal: 2024 Guide', excerpt: 'Costs, clinics, and what to expect.', readTime: '8 min', color: 'bg-primary/10 text-primary' },
  { slug: 'oral-hygiene-tips', category: 'Prevention', title: '10 Oral Hygiene Tips From Nepal\'s Dentists', excerpt: 'Simple daily habits that prevent 80% of dental issues.', readTime: '3 min', color: 'bg-green-100 text-green-600' },
];

export default function BlogPage() {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');

  const { data: apiPosts } = useQuery({
    queryKey: ['blog-posts', search, category],
    queryFn: () => api.blog.list({ category: category !== 'All' ? category : undefined }).then(r => r.data.data?.results ?? []),
    staleTime: 60000,
  });

  const posts: typeof STATIC_POSTS = (apiPosts as typeof STATIC_POSTS | undefined)?.length ? (apiPosts as typeof STATIC_POSTS) : STATIC_POSTS;
  const filtered = posts.filter((p: (typeof STATIC_POSTS)[number]) => {
    const matchCat = category === 'All' || p.category === category;
    const matchSearch = !search || p.title.toLowerCase().includes(search.toLowerCase());
    return matchCat && matchSearch;
  });

  return (
    <div className="min-h-screen bg-background pt-10 pb-20">
      <div className="max-w-5xl mx-auto px-4">
        {/* Header */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="text-center mb-12">
          <span className="inline-block bg-primary/10 text-primary text-sm font-semibold px-4 py-1.5 rounded-full mb-4">
            Dental Knowledge Hub
          </span>
          <h1 className="text-4xl font-bold text-gray-900 mb-4">Learn About Your Dental Health</h1>
          <p className="text-gray-600 text-lg max-w-2xl mx-auto">
            Expert guides on dental treatments, costs in Nepal, clinic reviews, and oral health tips.
          </p>
        </motion.div>

        {/* Search + Filter */}
        <div className="mb-8 space-y-4">
          <div className="relative">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Search dental articles..."
              className="w-full pl-11 pr-4 py-3.5 bg-white border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary"
            />
          </div>
          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map(cat => (
              <button
                key={cat}
                onClick={() => setCategory(cat)}
                className={`px-4 py-2 rounded-full text-sm font-medium transition-colors ${
                  category === cat
                    ? 'bg-primary text-white shadow-md shadow-primary/20'
                    : 'bg-white text-gray-600 border border-gray-200 hover:border-primary hover:text-primary'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        {/* SEO Landing Pages */}
        <div className="mb-8 bg-white rounded-2xl border border-gray-100 shadow-card p-5">
          <p className="text-sm font-semibold text-gray-700 mb-3">Popular Treatment Guides:</p>
          <div className="flex flex-wrap gap-2">
            {[
              { href: '/best-dental-clinic-kathmandu', label: 'Best Dental Clinic Kathmandu' },
              { href: '/cheap-root-canal-nepal', label: 'Cheap Root Canal Nepal' },
              { href: '/braces-cost-nepal', label: 'Braces Cost Nepal' },
              { href: '/emergency-dentist-lalitpur', label: 'Emergency Dentist Lalitpur' },
            ].map(l => (
              <Link key={l.href} href={l.href}
                className="flex items-center gap-1 text-sm text-primary hover:underline bg-primary/5 px-3 py-1.5 rounded-full">
                {l.label} <ChevronRight className="w-3 h-3" />
              </Link>
            ))}
          </div>
        </div>

        {/* Articles Grid */}
        {filtered.length === 0 ? (
          <div className="text-center py-20 text-gray-500">
            <p>No articles found for "{search}".</p>
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
            {filtered.map((post: (typeof STATIC_POSTS)[number], i: number) => (
              <motion.article
                key={post.slug}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.06 }}
              >
                <Link href={`/blog/${post.slug}`} className="group block h-full">
                  <div className="bg-gradient-to-br from-gray-50 to-gray-100 rounded-2xl h-44 mb-5 flex items-center justify-center group-hover:from-primary/5 group-hover:to-secondary/10 transition-all duration-300 overflow-hidden">
                    {(post as any).featured_image ? (
                      <img src={(post as any).featured_image} alt={post.title} className="w-full h-full object-cover" />
                    ) : (
                      <div className="text-5xl">🦷</div>
                    )}
                  </div>
                  <span className={`inline-block text-xs font-semibold px-3 py-1 rounded-full mb-3 ${(post as any).color ?? 'bg-gray-100 text-gray-600'}`}>
                    {post.category}
                  </span>
                  <h2 className="font-bold text-gray-900 text-lg leading-snug mb-2 group-hover:text-primary transition-colors">
                    {post.title}
                  </h2>
                  <p className="text-gray-600 text-sm leading-relaxed mb-4 line-clamp-2">{post.excerpt}</p>
                  <div className="flex items-center gap-1.5 text-gray-400 text-xs">
                    <Clock className="w-3.5 h-3.5" />
                    {post.readTime || (post as any).reading_time_minutes + ' min'}
                  </div>
                </Link>
              </motion.article>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
