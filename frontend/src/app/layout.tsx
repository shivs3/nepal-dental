import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import Navbar from '@/components/layout/Navbar';
import Footer from '@/components/layout/Footer';
import Providers from '@/components/layout/Providers';
import '@/styles/globals.css';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  display: 'swap',
});

export const metadata: Metadata = {
  title: {
    default: 'NepalDental — Find & Book Top Dental Clinics in Nepal',
    template: '%s | NepalDental',
  },
  description:
    "Nepal's #1 AI-powered dental appointment booking platform. Find verified dentists, compare clinics, book online and pay via Khalti or eSewa. Serving Kathmandu, Pokhara, Biratnagar and 50+ cities.",
  keywords: [
    'dental clinic Nepal', 'dentist Kathmandu', 'book dental appointment',
    'teeth cleaning Nepal', 'root canal Nepal', 'dental implants Nepal',
    'orthodontist Nepal', 'emergency dentist Nepal', 'NepalDental',
  ],
  metadataBase: new URL('https://nepaldental.com'),
  openGraph: {
    title: 'NepalDental — Find & Book Top Dental Clinics in Nepal',
    description: 'Book verified dental appointments online. 500+ clinics, 50+ cities, AI dental assistant.',
    url: 'https://nepaldental.com',
    siteName: 'NepalDental',
    locale: 'en_US',
    type: 'website',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'NepalDental — Find & Book Top Dental Clinics in Nepal',
  },
  robots: { index: true, follow: true },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning className={inter.variable}>
      <body className={`${inter.className} bg-background min-h-screen antialiased`}>
        <Providers>
          <Navbar />
          <main className="pt-16">{children}</main>
          <Footer />
        </Providers>
      </body>
    </html>
  );
}
