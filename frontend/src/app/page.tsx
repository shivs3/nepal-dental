import { Metadata } from 'next';
import HeroSection from '@/components/home/HeroSection';
import ServicesSection from '@/components/home/ServicesSection';
import FeaturedClinicsSection from '@/components/home/FeaturedClinicsSection';
import AIAssistantCTA from '@/components/home/AIAssistantCTA';
import EmergencySection from '@/components/home/EmergencySection';
import TestimonialsSection from '@/components/home/TestimonialsSection';
import BlogPreviewSection from '@/components/home/BlogPreviewSection';

export const metadata: Metadata = {
  title: 'NepalDental – Find & Book Top Dental Clinics in Nepal',
  description:
    'Discover and book the best dental clinics in Nepal based on location, budget, and specialty. AI-powered dental health assistant. Verified clinics across Kathmandu, Pokhara, Lalitpur & more.',
  keywords: [
    'dental clinic nepal', 'dentist kathmandu', 'book dentist nepal',
    'tooth pain nepal', 'best dentist nepal', 'dental appointment',
  ],
  openGraph: {
    title: 'NepalDental – AI-Powered Dental Booking Platform',
    description: 'Find & book the best dental clinics in Nepal',
    type: 'website',
    locale: 'en_US',
  },
};

export default function HomePage() {
  return (
    <main className="min-h-screen bg-background">
      <HeroSection />
      <ServicesSection />
      <FeaturedClinicsSection />
      <AIAssistantCTA />
      <EmergencySection />
      <TestimonialsSection />
      <BlogPreviewSection />
    </main>
  );
}
