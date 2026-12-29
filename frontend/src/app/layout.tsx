import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import Navbar from '@/components/layout/Navbar';
import Footer from '@/components/layout/Footer';
import Providers from '@/components/layout/Providers';
import Banners from '@/components/layout/Banners';
import Analytics from '@/components/analytics/Analytics';
import JsonLd from '@/components/seo/JsonLd';
import { SITE_NAME, SITE_URL } from '@/lib/config';
import { organizationLd } from '@/lib/seo';
import { getSite } from '@/lib/server';
import '@/styles/globals.css';

const inter = Inter({ subsets: ['latin'], variable: '--font-inter', display: 'swap' });

export async function generateMetadata(): Promise<Metadata> {
  const { config } = await getSite();
  return {
    metadataBase: new URL(SITE_URL),
    icons: { icon: '/icon.svg' },
    title: {
      default: config.default_meta_title || 'Dental Clinics in Nepal: Compare and Request an Appointment',
      template: `%s | ${SITE_NAME}`,
    },
    description: config.default_meta_description
      || 'Find dental clinics across Nepal, compare the prices they publish, read plain treatment guides and send an appointment request.',
    openGraph: {
      siteName: SITE_NAME, locale: 'en_US', type: 'website',
      images: config.og_image ? [config.og_image] : undefined,
    },
    verification: config.google_site_verification ? { google: config.google_site_verification } : undefined,
  };
}

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const { config, banners } = await getSite();
  return (
    <html lang="en" suppressHydrationWarning className={inter.variable}>
      <body className={`${inter.className} bg-background min-h-screen antialiased`}>
        <JsonLd data={organizationLd(config)} />
        <Providers>
          <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-20 focus:z-50 focus:rounded-lg focus:bg-white focus:px-4 focus:py-2">Skip to content</a>
          <Navbar />
          <main id="main" className="pt-16">
            <Banners banners={banners} />
            {children}
          </main>
          <Footer config={config} />
          <Analytics ga4={config.ga4_measurement_id} gtm={config.gtm_container_id} />
        </Providers>
      </body>
    </html>
  );
}
