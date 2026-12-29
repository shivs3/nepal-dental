'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { motion, AnimatePresence } from 'framer-motion';
import { useTheme } from 'next-themes';
import {
  Search, Menu, X, Sun, Moon, AlertCircle, ChevronDown,
  User, Calendar, LogOut, Settings, Bell, Stethoscope, Heart, Building2,
} from 'lucide-react';
import { useAuthStore } from '@/store/auth';
import { cn, getInitials } from '@/lib/utils';

const NAV_LINKS = [
  { href: '/', label: 'Home' },
  { href: '/clinics', label: 'Find Clinics' },
  { href: '/treatments', label: 'Treatments' },
  { href: '/dentists', label: 'Find Dentists' },
  { href: '/dental-cost-guide', label: 'Cost Guide' },
  { href: '/blog', label: 'Dental Health Blog' },
  { href: '/for-clinics', label: 'For Clinics' },
];

// Shown in the mobile menu; the footer carries them on wide screens.
const MORE_LINKS = [
  { href: '/ai-assistant', label: 'AI Assistant' },
  { href: '/about', label: 'About Us' },
  { href: '/contact', label: 'Contact' },
];

const ACCOUNT_LINKS = {
  patient: [
    { href: '/dashboard/patient', label: 'My account', icon: User },
    { href: '/dashboard/patient/appointments', label: 'Appointments', icon: Calendar },
    { href: '/dashboard/patient/saved', label: 'Saved clinics', icon: Heart },
    { href: '/dashboard/patient/notifications', label: 'Notifications', icon: Bell },
    { href: '/dashboard/patient/settings', label: 'Settings', icon: Settings },
  ],
  clinic: [
    { href: '/dashboard/clinic', label: 'Clinic dashboard', icon: Building2 },
    { href: '/dashboard/clinic/requests', label: 'Appointment requests', icon: Calendar },
    { href: '/dashboard/patient/notifications', label: 'Notifications', icon: Bell },
    { href: '/dashboard/patient/settings', label: 'Settings', icon: Settings },
  ],
};

export default function Navbar() {
  const router = useRouter();
  const pathname = usePathname();
  const { theme, setTheme } = useTheme();
  const { user, isAuthenticated, logout } = useAuthStore();
  const [isMobileOpen, setIsMobileOpen] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);
  const [isUserDropOpen, setIsUserDropOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    const onScroll = () => setIsScrolled(window.scrollY > 10);
    window.addEventListener('scroll', onScroll);
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  // The saved sign-in is only known in the browser, so the first paint shows none.
  const [ready, setReady] = useState(false);
  useEffect(() => setReady(true), []);
  const signedIn = ready && isAuthenticated && user;
  const accountLinks = user?.role === 'clinic_owner' ? ACCOUNT_LINKS.clinic : ACCOUNT_LINKS.patient;
  const isDark = ready && theme === 'dark';
  const isCurrent = (href: string) => (href === '/' ? pathname === '/' : pathname.startsWith(href));

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      router.push(`/clinics?q=${encodeURIComponent(searchQuery.trim())}`);
      setSearchQuery('');
      setIsMobileOpen(false);
    }
  };

  const handleLogout = async () => {
    setIsUserDropOpen(false);
    await logout();
    router.push('/');
  };

  return (
    <header
      className={cn(
        'fixed top-0 left-0 right-0 z-50 transition-all duration-300',
        isScrolled
          ? 'bg-white/95 backdrop-blur-md shadow-soft border-b border-primary-50'
          : 'bg-white/80 backdrop-blur-sm'
      )}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link href="/" className="flex items-center gap-2 flex-shrink-0">
            <div className="w-8 h-8 bg-gradient-to-br from-primary-500 to-primary-600 rounded-lg flex items-center justify-center shadow-sm">
              <Stethoscope className="w-4 h-4 text-white" strokeWidth={2.5} />
            </div>
            <span className="text-xl font-bold text-gray-900">
              Nepal<span className="text-primary-500">Dental</span>
            </span>
          </Link>

          {/* Desktop Nav */}
          <nav aria-label="Main" className="hidden xl:flex items-center">
            {NAV_LINKS.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                aria-current={isCurrent(link.href) ? 'page' : undefined}
                className={cn(
                  'px-2 2xl:px-2.5 py-2 text-sm font-medium rounded-lg whitespace-nowrap hover:bg-primary-50 hover:text-primary-700',
                  isCurrent(link.href) ? 'text-primary-700' : 'text-gray-700',
                )}
              >
                {link.label}
              </Link>
            ))}
          </nav>

          {/* Desktop Right */}
          <div className="hidden xl:flex items-center gap-2">
            <Link href="/clinics" className="p-2 rounded-xl text-gray-600 hover:text-primary-700 hover:bg-primary-50" aria-label="Search clinics">
              <Search className="w-4 h-4" />
            </Link>

            {/* Emergency */}
            <Link
              href="/emergency"
              className="flex items-center gap-1.5 px-3 py-2 text-sm font-semibold text-white bg-red-600 hover:bg-red-700 rounded-xl transition-all duration-200 shadow-sm hover:shadow-md"
            >
              <AlertCircle className="w-3.5 h-3.5" />
              Emergency
            </Link>

            {/* Theme Toggle */}
            <button
              onClick={() => setTheme(isDark ? 'light' : 'dark')}
              className="p-2 rounded-xl text-gray-500 hover:text-primary-600 hover:bg-primary-50 transition-all duration-200"
              aria-label={isDark ? 'Use light colours' : 'Use dark colours'}
            >
              {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>

            {/* Auth */}
            {signedIn ? (
              <div className="relative">
                <button
                  onClick={() => setIsUserDropOpen(!isUserDropOpen)}
                  aria-expanded={isUserDropOpen}
                  aria-label="Your account"
                  className="flex items-center gap-2 px-3 py-1.5 rounded-xl border border-primary-100 hover:border-primary-300 hover:bg-primary-50 transition-all duration-200"
                >
                  <div className="w-7 h-7 rounded-full bg-primary-500 flex items-center justify-center text-white text-xs font-bold">
                    {user.avatar ? (
                      <img src={user.avatar} alt={user.full_name} className="w-7 h-7 rounded-full object-cover" />
                    ) : (
                      getInitials(user.full_name)
                    )}
                  </div>
                  <span className="text-sm font-medium text-gray-700 max-w-[80px] truncate">
                    {user.first_name}
                  </span>
                  <ChevronDown className={cn('w-3.5 h-3.5 text-gray-400 transition-transform', isUserDropOpen && 'rotate-180')} />
                </button>

                <AnimatePresence>
                  {isUserDropOpen && (
                    <motion.div
                      initial={{ opacity: 0, scale: 0.95, y: -8 }}
                      animate={{ opacity: 1, scale: 1, y: 0 }}
                      exit={{ opacity: 0, scale: 0.95, y: -8 }}
                      transition={{ duration: 0.15 }}
                      className="absolute right-0 mt-2 w-56 bg-white rounded-2xl shadow-soft-lg border border-gray-100 py-2 z-50"
                    >
                      <div className="px-4 py-2 border-b border-gray-50 mb-1">
                        <p className="text-sm font-semibold text-gray-800 truncate">{user.full_name}</p>
                        <p className="text-xs text-gray-400 truncate">{user.email}</p>
                      </div>
                      {accountLinks.map(({ href, label, icon: Icon }) => (
                        <Link
                          key={href}
                          href={href}
                          onClick={() => setIsUserDropOpen(false)}
                          className="flex items-center gap-3 px-4 py-2 text-sm text-gray-600 hover:bg-primary-50 hover:text-primary-700"
                        >
                          <Icon className="w-4 h-4" /> {label}
                        </Link>
                      ))}
                      <div className="border-t border-gray-50 mt-1 pt-1">
                        <button
                          onClick={handleLogout}
                          className="flex items-center gap-3 w-full px-4 py-2 text-sm text-red-600 hover:bg-red-50 transition-colors"
                        >
                          <LogOut className="w-4 h-4" /> Logout
                        </button>
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Link
                  href="/login"
                  className="px-4 py-2 text-sm font-medium text-gray-700 hover:text-primary-600 rounded-xl hover:bg-primary-50 transition-all duration-200"
                >
                  Login
                </Link>
                <Link
                  href="/register"
                  className="px-4 py-2 text-sm font-semibold text-white bg-primary-700 hover:bg-primary-800 rounded-xl shadow-sm hover:shadow-md transition-all duration-200 hover:-translate-y-0.5"
                >
                  Register
                </Link>
              </div>
            )}
          </div>

          {/* Mobile Right */}
          <div className="flex xl:hidden items-center gap-2">
            <Link
              href="/emergency"
              className="flex items-center gap-1 px-2.5 py-1.5 text-xs font-semibold text-white bg-red-600 hover:bg-red-700 rounded-lg transition-colors"
            >
              <AlertCircle className="w-3.5 h-3.5" /> Emergency
            </Link>
            <button
              onClick={() => setIsMobileOpen(!isMobileOpen)}
              className="p-2 rounded-xl text-gray-600 hover:bg-primary-50 transition-colors"
              aria-label={isMobileOpen ? 'Close menu' : 'Open menu'}
              aria-expanded={isMobileOpen}
            >
              {isMobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile Menu */}
      <AnimatePresence>
        {isMobileOpen && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.25, ease: 'easeInOut' }}
            className="xl:hidden overflow-y-auto max-h-[calc(100vh-4rem)] bg-white border-t border-primary-50 shadow-soft-lg"
          >
            <div className="px-4 py-4 space-y-1">
              {/* Mobile Search */}
              <form onSubmit={handleSearch} className="relative mb-4">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Clinic, treatment or place"
                  aria-label="Search clinics"
                  className="w-full pl-9 pr-4 py-2.5 text-sm rounded-xl border border-gray-200 focus:outline-none focus:ring-2 focus:ring-primary-300 bg-gray-50"
                />
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
              </form>

              {[...NAV_LINKS, ...MORE_LINKS].map((link) => (
                <Link
                  key={link.href}
                  href={link.href}
                  onClick={() => setIsMobileOpen(false)}
                  aria-current={isCurrent(link.href) ? 'page' : undefined}
                  className="block px-4 py-2.5 text-sm font-medium text-gray-700 hover:text-primary-700 hover:bg-primary-50 rounded-xl"
                >
                  {link.label}
                </Link>
              ))}

              <div className="pt-3 border-t border-gray-100 mt-3 space-y-2">
                {signedIn ? (
                  <>
                    <div className="flex items-center gap-3 px-4 py-3 bg-primary-50 rounded-xl">
                      <div className="w-9 h-9 rounded-full bg-primary-500 flex items-center justify-center text-white text-sm font-bold">
                        {getInitials(user.full_name)}
                      </div>
                      <div>
                        <p className="text-sm font-semibold text-gray-800">{user.full_name}</p>
                        <p className="text-xs text-gray-400">{user.email}</p>
                      </div>
                    </div>
                    {accountLinks.map(({ href, label }) => (
                      <Link key={href} href={href} onClick={() => setIsMobileOpen(false)} className="block px-4 py-2.5 text-sm text-gray-600 hover:bg-primary-50 rounded-xl">{label}</Link>
                    ))}
                    <button onClick={handleLogout} className="w-full text-left px-4 py-3 text-sm text-red-600 hover:bg-red-50 rounded-xl">Logout</button>
                  </>
                ) : (
                  <div className="flex gap-2">
                    <Link
                      href="/login"
                      onClick={() => setIsMobileOpen(false)}
                      className="flex-1 text-center px-4 py-2.5 text-sm font-medium border border-primary-200 text-primary-600 rounded-xl hover:bg-primary-50 transition-colors"
                    >
                      Login
                    </Link>
                    <Link
                      href="/register"
                      onClick={() => setIsMobileOpen(false)}
                      className="flex-1 text-center px-4 py-2.5 text-sm font-semibold bg-primary-700 text-white rounded-xl hover:bg-primary-800 transition-colors"
                    >
                      Register
                    </Link>
                  </div>
                )}
                <button
                  onClick={() => setTheme(isDark ? 'light' : 'dark')}
                  className="flex items-center gap-3 w-full px-4 py-3 text-sm text-gray-600 hover:bg-primary-50 rounded-xl transition-colors"
                >
                  {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
                  {isDark ? 'Light Mode' : 'Dark Mode'}
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
}
