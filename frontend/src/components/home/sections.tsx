import Link from 'next/link';
import { ArrowRight, CalendarCheck, MessageCircle, Search } from 'lucide-react';
import NearbyClinics from './NearbyClinics';
import BlogCard from '@/components/ui/BlogCard';
import ClinicCard from '@/components/clinic/ClinicCard';
import DentistCard from '@/components/clinic/DentistCard';
import TreatmentCard from '@/components/prices/TreatmentCard';
import SearchBox from '@/components/search/SearchBox';
import Faqs from '@/components/ui/Faqs';
import { day, plural, statsText } from '@/lib/format';
import type { ClinicSummary, DentistSummary, LocationSummary, Post, SiteData, TreatmentSummary } from '@/types/directory';

export interface HomeData {
  site: SiteData; treatments: TreatmentSummary[]; featured: ClinicSummary[]; rated: ClinicSummary[];
  locations: LocationSummary[]; dentists: DentistSummary[]; posts: Post[];
}
type Section = SiteData['sections'][number];

function Block({ title, text, more, children }: { title: string; text?: string; more?: [string, string]; children: React.ReactNode }) {
  return (
    <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div className="max-w-2xl"><h2 className="text-2xl font-bold md:text-3xl">{title}</h2>{text && <p className="mt-2 text-gray-600">{text}</p>}</div>
        {more && <Link href={more[0]} className="text-link inline-flex items-center gap-1 text-sm font-semibold">{more[1]} <ArrowRight className="h-4 w-4" aria-hidden /></Link>}
      </div>
      {children}
    </section>
  );
}
const grid = 'grid gap-5 md:grid-cols-2 lg:grid-cols-3';

const STEPS = [
  { icon: Search, title: 'Find a clinic', text: 'Search by treatment and place. Compare the details and prices each clinic publishes.' },
  { icon: MessageCircle, title: 'Send your request', text: 'Fill in a short form. We prepare the message and you send it by WhatsApp or email, or call.' },
  { icon: CalendarCheck, title: 'Wait for the clinic', text: 'The clinic confirms a time with you. Until then you do not have an appointment.' },
];

/** The homepage is a list of these, in the order and with the headings set in the admin. */
export function HomeSection({ section, data }: { section: Section; data: HomeData }) {
  const { heading, text } = section;
  const { site, treatments, featured, rated, locations, dentists, posts } = data;
  switch (section.key) {
    case 'hero':
      return (
        <section className="bg-gradient-hero px-4 pb-14 pt-14 sm:px-6 md:pt-20 lg:px-8">
          <div className="mx-auto max-w-4xl">
            <h1 className="text-4xl font-bold tracking-tight text-gray-900 md:text-5xl">{heading || 'Find a dental clinic in Nepal'}</h1>
            <p className="mt-4 max-w-2xl text-lg text-gray-700">
              {text || 'Compare clinics near you, see the prices they publish, and send an appointment request.'}
            </p>
            <div className="mt-8"><SearchBox /></div>
            {site.counts.clinics > 0 && (
              <p className="mt-5 text-sm text-gray-700">
                {plural(site.counts.clinics, 'clinic')} listed in {plural(site.counts.cities, 'city', 'cities')}
                {site.counts.verified_clinics > 0 && `, ${site.counts.verified_clinics.toLocaleString('en-IN')} verified by us`}
              </p>
            )}
          </div>
        </section>
      );
    case 'treatments': {
      const top = [...treatments].sort((a, b) => b.clinic_count - a.clinic_count).slice(0, 6);
      return top.length ? <Block title={heading || 'Common treatments'} text={text} more={['/treatments', 'All treatments']}><div className={grid}>{top.map((item) => <TreatmentCard key={item.slug} treatment={item} />)}</div></Block> : null;
    }
    case 'nearby':
      return <Block title={heading || 'Clinics near you'} text={text}><NearbyClinics /></Block>;
    case 'featured':
      return (
        <>
          {featured.length > 0 && <Block title={heading || 'Clinics to start with'} text={text || 'Chosen by how complete and recently checked their details are. Clinics cannot pay to appear here.'} more={['/clinics', 'All clinics']}><div className={grid}>{featured.map((item) => <ClinicCard key={item.id} clinic={item} />)}</div></Block>}
          {rated.length > 0 && <Block title="Highest rated by patients" text="Ratings come only from patients who completed a visit booked here." more={['/clinics?sort=rating&min_reviews=1', 'All rated clinics']}><div className={grid}>{rated.map((item) => <ClinicCard key={item.id} clinic={item} />)}</div></Block>}
        </>
      );
    case 'locations': {
      const cities = locations.filter((item) => item.kind === 'city' && item.clinic_count > 0).sort((a, b) => b.clinic_count - a.clinic_count).slice(0, 12);
      return cities.length ? (
        <Block title={heading || 'Clinics by city'} text={text} more={['/dental-clinics', 'All places']}>
          <ul className="grid grid-cols-2 gap-3 md:grid-cols-4">
            {cities.map((item) => (
              <li key={item.slug}><Link href={`/dental-clinics/${item.slug}`} className="card card-hover block p-4"><span className="block font-semibold text-gray-900">{item.name}</span><span className="text-sm text-gray-600">{plural(item.clinic_count, 'clinic')}</span></Link></li>
            ))}
          </ul>
        </Block>
      ) : null;
    }
    case 'costs': {
      const priced = treatments.filter((item) => item.price_stats).sort((a, b) => b.price_stats!.clinics - a.price_stats!.clinics).slice(0, 6);
      return priced.length ? (
        <Block title={heading || 'What clinics charge'} text={text || 'Lowest and highest prices published by clinics. They are not averages.'} more={['/dental-cost-guide', 'Full cost guide']}>
          <dl className="divide-y divide-gray-100 rounded-2xl border border-gray-100 bg-white">
            {priced.map((item) => (
              <div key={item.slug} className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 px-5 py-4">
                <dt><Link className="text-link font-medium" href={`/treatments/${item.slug}`}>{item.name}</Link></dt>
                <dd className="text-right"><span className="font-semibold tabular-nums text-gray-900">{statsText(item.price_stats!)}</span><span className="block text-xs text-gray-600">{plural(item.price_stats!.clinics, 'clinic')}, checked {day(item.price_stats!.last_checked)}</span></dd>
              </div>
            ))}
          </dl>
        </Block>
      ) : null;
    }
    case 'how':
      return (
        <Block title={heading || 'How a request works'} text={text}>
          <ol className="grid gap-5 md:grid-cols-3">
            {STEPS.map(({ icon: Icon, title, text: detail }, index) => (
              <li key={title} className="card p-6"><Icon className="h-7 w-7 text-primary-700" aria-hidden /><h3 className="mt-4 font-semibold">{index + 1}. {title}</h3><p className="mt-1 text-sm text-gray-600">{detail}</p></li>
            ))}
          </ol>
        </Block>
      );
    case 'dentists':
      return dentists.length ? <Block title={heading || 'Dentists'} text={text} more={['/dentists', 'All dentists']}><div className={grid}>{dentists.map((item) => <DentistCard key={item.id} dentist={item} />)}</div></Block> : null;
    case 'articles':
      return posts.length ? <Block title={heading || 'Dental health, explained'} text={text} more={['/blog', 'All articles']}><div className={grid}>{posts.map((post) => <BlogCard key={post.id} post={post} />)}</div></Block> : null;
    case 'testimonials':
      return site.testimonials.length ? (
        <Block title={heading || 'What people say'} text={text}>
          <div className={grid}>{site.testimonials.map((item) => <blockquote key={item.id} className="card p-6 text-gray-700"><p>{item.quote}</p><footer className="mt-4 text-sm font-semibold text-gray-900">{item.name}{item.detail && <span className="block font-normal text-gray-600">{item.detail}</span>}</footer></blockquote>)}</div>
        </Block>
      ) : null;
    case 'clinics_cta':
      return (
        <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
          <div className="flex flex-col items-start justify-between gap-6 rounded-3xl bg-primary-800 p-8 text-white md:flex-row md:items-center md:p-12">
            <div className="max-w-xl"><h2 className="text-2xl font-bold text-white md:text-3xl">{heading || 'Do you run a dental clinic?'}</h2><p className="mt-2 text-primary-50">{text || 'Add your clinic, or claim the page we already have. Listing is free, and we check every change before it is published.'}</p></div>
            <Link href="/for-clinics" className="rounded-xl bg-white px-6 py-3 font-semibold text-primary-800">Add or claim a clinic</Link>
          </div>
        </section>
      );
    case 'faqs':
      return site.faqs.length ? <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6"><Faqs faqs={site.faqs} heading={heading || undefined} /></div> : null;
    case 'banner':
      return heading || text ? <section className="mx-auto max-w-7xl px-4 pt-8 sm:px-6 lg:px-8"><div className="rounded-2xl border border-primary-100 bg-primary-50 p-6">{heading && <h2 className="text-xl font-bold">{heading}</h2>}{text && <p className="mt-1 text-gray-700">{text}</p>}</div></section> : null;
    default:
      return null;
  }
}
