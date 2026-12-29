import type { NextConfig } from 'next';

const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const api = new URL(apiUrl);

const nextConfig: NextConfig = {
  output: 'standalone',
  poweredByHeader: false,
  images: {
    remotePatterns: [
      { protocol: 'http', hostname: 'localhost' },
      { protocol: 'https', hostname: 'api.nepaldental.com' },
      { protocol: 'https', hostname: 'res.cloudinary.com' },
      { protocol: api.protocol === 'https:' ? 'https' : 'http', hostname: api.hostname },
    ],
  },
  env: { NEXT_PUBLIC_API_URL: apiUrl },
  experimental: {
    optimizePackageImports: ['lucide-react'],
  },
  // Other old addresses are kept in the admin (Redirects); this one must carry its query along.
  async redirects() {
    return [{ source: '/search', destination: '/clinics', permanent: true }];
  },
};

export default nextConfig;
