import Link from 'next/link';
import { Stethoscope } from 'lucide-react';
import type { SiteData } from '@/types/directory';
import AnalyticsChoice from '@/components/analytics/AnalyticsChoice';

const COLUMNS = [
  {
    title: 'Find care',
    links: [
      ['/clinics', 'Find clinics'], ['/dentists', 'Find dentists'], ['/dental-clinics', 'Clinics by place'],
      ['/request-appointment', 'Request an appointment'], ['/emergency', 'Dental emergency'],
    ],
  },
  {
    title: 'Learn',
    links: [
      ['/treatments', 'Dental treatments'], ['/dental-cost-guide', 'Dental cost guide'],
      ['/blog', 'Dental health blog'], ['/ai-assistant', 'AI assistant'],
    ],
  },
  {
    title: 'Popular places',
    links: [
      ['/dental-clinics/kathmandu', 'Kathmandu'], ['/dental-clinics/lalitpur', 'Lalitpur'],
      ['/dental-clinics/bhaktapur', 'Bhaktapur'], ['/dental-clinics/pokhara', 'Pokhara'],
      ['/dental-clinics/bharatpur', 'Bharatpur'],
    ],
  },
  {
    title: 'NepalDental',
    links: [
      ['/about', 'About us'], ['/contact', 'Contact'], ['/for-clinics', 'For clinics'],
      ['/privacy', 'Privacy policy'], ['/terms', 'Terms of use'], ['/disclaimer', 'Medical disclaimer'],
    ],
  },
];

export default function Footer({ config }: { config: SiteData['config'] }) {
  const social = [['Facebook', config.facebook_url], ['Instagram', config.instagram_url]].filter(([, url]) => url);
  return (
    <footer className="mt-16 bg-[#0B3B2E] text-emerald-50">
      <div className="container-page py-12">
        <div className="grid gap-10 lg:grid-cols-[1.4fr_3fr]">
          <div>
            <Link href="/" className="flex items-center gap-2 text-xl font-bold text-white">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-600"><Stethoscope className="h-4 w-4" /></span>
              NepalDental
            </Link>
            <p className="mt-4 max-w-xs text-sm text-emerald-100/80">
              Dental clinics across Nepal, with the prices they publish and plain guides to treatment.
            </p>
            <address className="mt-4 space-y-1 text-sm not-italic text-emerald-100/80">
              {config.contact_address && <p>{config.contact_address}</p>}
              {config.contact_email && <p><a className="underline" href={`mailto:${config.contact_email}`}>{config.contact_email}</a></p>}
              {config.contact_phone && <p><a className="underline" href={`tel:${config.contact_phone}`}>{config.contact_phone}</a></p>}
            </address>
            {social.length > 0 && (
              <p className="mt-4 flex gap-4 text-sm">
                {social.map(([name, url]) => <a key={name} href={url} rel="noopener" target="_blank" className="underline">{name}</a>)}
              </p>
            )}
          </div>
          <nav aria-label="Footer" className="grid grid-cols-2 gap-8 sm:grid-cols-4">
            {COLUMNS.map((column) => (
              <div key={column.title}>
                <p className="text-sm font-semibold text-white">{column.title}</p>
                <ul className="mt-3 space-y-2 text-sm text-emerald-100/80">
                  {column.links.map(([href, label]) => <li key={href}><Link href={href} className="hover:text-white hover:underline">{label}</Link></li>)}
                </ul>
              </div>
            ))}
          </nav>
        </div>
        <div className="mt-10 border-t border-white/10 pt-6 text-xs text-emerald-100/70">
          <p>
            Information here is for general education and does not replace advice from a dentist.
            A request sent through this site is not a confirmed appointment until the clinic confirms it.
          </p>
          <p className="mt-2">
            Some clinic locations come from <a className="underline" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a> and the <a className="underline" href="https://overturemaps.org" target="_blank" rel="noopener">Overture Maps Foundation</a>.
          </p>
          <p className="mt-4 flex flex-wrap gap-x-6 gap-y-2">
            <span>© {new Date().getFullYear()} NepalDental</span>
            <AnalyticsChoice enabled={Boolean(config.ga4_measurement_id || config.gtm_container_id)} />
          </p>
        </div>
      </div>
    </footer>
  );
}
