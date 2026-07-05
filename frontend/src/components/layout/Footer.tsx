import Link from 'next/link';
import { Stethoscope, Phone, Mail, MapPin, Facebook, Instagram, Twitter, Youtube } from 'lucide-react';

const QUICK_LINKS = [
  { href: '/', label: 'Home' },
  { href: '/clinics', label: 'Find Clinics' },
  { href: '/dentists', label: 'Find Dentists' },
  { href: '/ai-assistant', label: 'AI Assistant' },
  { href: '/emergency', label: 'Emergency' },
  { href: '/blog', label: 'Blog' },
];

const SERVICES = [
  { href: '/clinics?service=cleaning', label: 'Teeth Cleaning' },
  { href: '/clinics?service=filling', label: 'Tooth Filling' },
  { href: '/clinics?service=root-canal', label: 'Root Canal' },
  { href: '/clinics?service=braces', label: 'Braces & Aligners' },
  { href: '/clinics?service=whitening', label: 'Teeth Whitening' },
  { href: '/clinics?service=implants', label: 'Dental Implants' },
  { href: '/clinics?service=kids', label: 'Kids Dentistry' },
];

const CITIES = [
  { href: '/clinics?city=Kathmandu', label: 'Kathmandu' },
  { href: '/clinics?city=Pokhara', label: 'Pokhara' },
  { href: '/clinics?city=Lalitpur', label: 'Lalitpur (Patan)' },
  { href: '/clinics?city=Bhaktapur', label: 'Bhaktapur' },
  { href: '/clinics?city=Biratnagar', label: 'Biratnagar' },
  { href: '/clinics?city=Birgunj', label: 'Birgunj' },
  { href: '/clinics?city=Dharan', label: 'Dharan' },
  { href: '/clinics?city=Bharatpur', label: 'Bharatpur' },
];

const SOCIAL_LINKS = [
  { href: 'https://facebook.com/nepaldental', Icon: Facebook, label: 'Facebook' },
  { href: 'https://instagram.com/nepaldental', Icon: Instagram, label: 'Instagram' },
  { href: 'https://twitter.com/nepaldental', Icon: Twitter, label: 'Twitter' },
  { href: 'https://youtube.com/@nepaldental', Icon: Youtube, label: 'YouTube' },
];

export default function Footer() {
  return (
    <footer className="bg-gray-900 text-gray-300">
      {/* Main Footer */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12 lg:py-16">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8 lg:gap-12">
          {/* Brand Column */}
          <div className="lg:col-span-1">
            <Link href="/" className="flex items-center gap-2 mb-4">
              <div className="w-8 h-8 bg-gradient-to-br from-primary-400 to-primary-500 rounded-lg flex items-center justify-center">
                <Stethoscope className="w-4 h-4 text-white" strokeWidth={2.5} />
              </div>
              <span className="text-xl font-bold text-white">
                Nepal<span className="text-primary-400">Dental</span>
              </span>
            </Link>

            <p className="text-sm text-gray-400 leading-relaxed mb-6">
              Nepal&apos;s first AI-powered dental appointment platform. Find, compare, and book top dental clinics across Nepal with ease.
            </p>

            {/* Contact Info */}
            <div className="space-y-3">
              <div className="flex items-start gap-3 text-sm">
                <MapPin className="w-4 h-4 text-primary-400 flex-shrink-0 mt-0.5" />
                <span className="text-gray-400">
                  Baneshwor, Kathmandu 44600,<br />Bagmati Province, Nepal
                </span>
              </div>
              <div className="flex items-center gap-3 text-sm">
                <Phone className="w-4 h-4 text-primary-400 flex-shrink-0" />
                <a href="tel:+977-1-5000000" className="text-gray-400 hover:text-primary-400 transition-colors">
                  +977-1-5000000
                </a>
              </div>
              <div className="flex items-center gap-3 text-sm">
                <Phone className="w-4 h-4 text-primary-400 flex-shrink-0" />
                <a href="tel:+977-9800000000" className="text-gray-400 hover:text-primary-400 transition-colors">
                  +977-9800-000000 (WhatsApp)
                </a>
              </div>
              <div className="flex items-center gap-3 text-sm">
                <Mail className="w-4 h-4 text-primary-400 flex-shrink-0" />
                <a href="mailto:info@nepaldental.com" className="text-gray-400 hover:text-primary-400 transition-colors">
                  info@nepaldental.com
                </a>
              </div>
            </div>

            {/* Social Links */}
            <div className="flex items-center gap-3 mt-6">
              {SOCIAL_LINKS.map(({ href, Icon, label }) => (
                <a
                  key={label}
                  href={href}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={label}
                  className="w-9 h-9 rounded-xl bg-gray-800 flex items-center justify-center text-gray-400 hover:bg-primary-500 hover:text-white transition-all duration-200"
                >
                  <Icon className="w-4 h-4" />
                </a>
              ))}
            </div>
          </div>

          {/* Quick Links */}
          <div>
            <h3 className="text-sm font-semibold text-white uppercase tracking-wider mb-5">
              Quick Links
            </h3>
            <ul className="space-y-3">
              {QUICK_LINKS.map(({ href, label }) => (
                <li key={href}>
                  <Link
                    href={href}
                    className="text-sm text-gray-400 hover:text-primary-400 transition-colors duration-200 flex items-center gap-2 group"
                  >
                    <span className="w-1 h-1 rounded-full bg-primary-500 opacity-0 group-hover:opacity-100 transition-opacity" />
                    {label}
                  </Link>
                </li>
              ))}
              <li>
                <Link href="/about" className="text-sm text-gray-400 hover:text-primary-400 transition-colors flex items-center gap-2 group">
                  <span className="w-1 h-1 rounded-full bg-primary-500 opacity-0 group-hover:opacity-100 transition-opacity" />
                  About Us
                </Link>
              </li>
              <li>
                <Link href="/contact" className="text-sm text-gray-400 hover:text-primary-400 transition-colors flex items-center gap-2 group">
                  <span className="w-1 h-1 rounded-full bg-primary-500 opacity-0 group-hover:opacity-100 transition-opacity" />
                  Contact Us
                </Link>
              </li>
            </ul>
          </div>

          {/* Services */}
          <div>
            <h3 className="text-sm font-semibold text-white uppercase tracking-wider mb-5">
              Dental Services
            </h3>
            <ul className="space-y-3">
              {SERVICES.map(({ href, label }) => (
                <li key={href}>
                  <Link
                    href={href}
                    className="text-sm text-gray-400 hover:text-primary-400 transition-colors duration-200 flex items-center gap-2 group"
                  >
                    <span className="w-1 h-1 rounded-full bg-primary-500 opacity-0 group-hover:opacity-100 transition-opacity" />
                    {label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Cities */}
          <div>
            <h3 className="text-sm font-semibold text-white uppercase tracking-wider mb-5">
              Top Cities
            </h3>
            <ul className="space-y-3">
              {CITIES.map(({ href, label }) => (
                <li key={href}>
                  <Link
                    href={href}
                    className="text-sm text-gray-400 hover:text-primary-400 transition-colors duration-200 flex items-center gap-2 group"
                  >
                    <span className="w-1 h-1 rounded-full bg-primary-500 opacity-0 group-hover:opacity-100 transition-opacity" />
                    {label}
                  </Link>
                </li>
              ))}
            </ul>

            {/* Emergency Box */}
            <div className="mt-6 p-4 bg-red-900/30 border border-red-700/40 rounded-xl">
              <p className="text-xs font-semibold text-red-400 uppercase tracking-wider mb-1">
                Dental Emergency?
              </p>
              <p className="text-sm text-gray-300 mb-2">Available 24/7</p>
              <a
                href="tel:+977-9800000000"
                className="inline-flex items-center gap-1.5 text-sm font-semibold text-red-400 hover:text-red-300 transition-colors"
              >
                <Phone className="w-3.5 h-3.5" />
                +977-9800-000000
              </a>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Bar */}
      <div className="border-t border-gray-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex flex-col md:flex-row items-center justify-between gap-4">
            {/* Copyright */}
            <p className="text-xs text-gray-500 text-center md:text-left">
              © {new Date().getFullYear()} NepalDental Pvt. Ltd. All rights reserved.
              Registered in Nepal (Reg. No. 12345/2024).
            </p>

            {/* Payment Methods */}
            <div className="flex items-center gap-2">
              <span className="text-xs text-gray-500 mr-1">Pay via:</span>
              <div className="flex items-center gap-2">
                {/* Khalti */}
                <div className="px-2.5 py-1 bg-purple-900/50 border border-purple-700/40 rounded-md text-xs font-bold text-purple-300">
                  Khalti
                </div>
                {/* eSewa */}
                <div className="px-2.5 py-1 bg-green-900/50 border border-green-700/40 rounded-md text-xs font-bold text-green-300">
                  eSewa
                </div>
                {/* Stripe */}
                <div className="px-2.5 py-1 bg-blue-900/50 border border-blue-700/40 rounded-md text-xs font-bold text-blue-300">
                  Stripe
                </div>
                {/* Cash */}
                <div className="px-2.5 py-1 bg-gray-800 border border-gray-600 rounded-md text-xs font-bold text-gray-300">
                  Cash
                </div>
              </div>
            </div>

            {/* Legal Links */}
            <div className="flex items-center gap-4 text-xs text-gray-500">
              <Link href="/privacy" className="hover:text-primary-400 transition-colors">Privacy Policy</Link>
              <Link href="/terms" className="hover:text-primary-400 transition-colors">Terms of Service</Link>
              <Link href="/disclaimer" className="hover:text-primary-400 transition-colors">Disclaimer</Link>
            </div>
          </div>
        </div>
      </div>
    </footer>
  );
}
