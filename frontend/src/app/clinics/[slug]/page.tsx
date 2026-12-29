import type { Metadata } from 'next';
import Image from 'next/image';
import Link from 'next/link';
import { Car, Clock, ExternalLink, Globe, Mail, MapPin, MessageCircle, Navigation, Phone, ShieldCheck, Siren, UserRound } from 'lucide-react';
import TrackView from '@/components/analytics/TrackView';
import ClinicCard, { Rating } from '@/components/clinic/ClinicCard';
import ClinicLogo from '@/components/clinic/ClinicLogo';
import ClinicMap from '@/components/clinic/ClinicMap';
import SaveButton from '@/components/clinic/SaveButton';
import TrackedLink from '@/components/clinic/TrackedLink';
import VerificationBadge from '@/components/clinic/VerificationBadge';
import DentistCard from '@/components/clinic/DentistCard';
import PriceTable, { PriceNote } from '@/components/prices/PriceTable';
import JsonLd from '@/components/seo/JsonLd';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import Faqs from '@/components/ui/Faqs';
import { DAYS, day, hoursText } from '@/lib/format';
import { clinicLd, pageMeta } from '@/lib/seo';
import { getData, optional, redirectOrNotFound, searchClinics } from '@/lib/server';
import type { ClinicDetail } from '@/types/directory';

type Props = { params: Promise<{ slug: string }> };

const load = (slug: string) => getData<ClinicDetail>(`/clinics/${encodeURIComponent(slug)}/`);

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const clinic = await load(slug);
  if (!clinic) return redirectOrNotFound(`/clinics/${slug}`);
  const has = [
    clinic.prices.length > 0 && 'published prices', Object.keys(clinic.opening_hours).length > 0 && 'opening hours',
    clinic.services.length > 0 && 'treatments', clinic.phone && 'phone number',
  ].filter(Boolean);
  return pageMeta({
    title: clinic.name.toLowerCase().includes(clinic.city.toLowerCase()) || !clinic.city ? clinic.name : `${clinic.name}, ${clinic.city}`,
    description: `${clinic.name} is a dental clinic in ${clinic.area ? `${clinic.area}, ` : ''}${clinic.city || 'Nepal'}. ${has.length ? `See its ${has.join(', ')} and` : 'See its location and'} send an appointment request.`,
    path: `/clinics/${clinic.slug}`, seo: clinic.seo, image: clinic.cover_image_url,
  });
}

export default async function ClinicPage({ params }: Props) {
  const { slug } = await params;
  const clinic = await load(slug);
  if (!clinic) return redirectOrNotFound(`/clinics/${slug}`);

  const place = clinic.location.at(-1);
  const located = clinic.latitude !== null && clinic.longitude !== null;
  const nearby = await optional(
    searchClinics(located
      ? { lat: Number(clinic.latitude), lng: Number(clinic.longitude), radius_km: 15, sort: 'nearest', page_size: 4 }
      : { location: place?.slug, page_size: 4 }, 600), null);
  const similar = (nearby?.results ?? []).filter((item) => item.slug !== clinic.slug).slice(0, 3);

  const address = [...new Set([clinic.address, clinic.area, clinic.ward && `Ward ${clinic.ward}`, clinic.city, clinic.postal_code].filter(Boolean))].join(', ');
  const directions = clinic.google_maps_url || (located
    ? `https://www.google.com/maps/dir/?api=1&destination=${clinic.latitude},${clinic.longitude}`
    : clinic.address ? `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(`${clinic.name}, ${address}, Nepal`)}` : '');
  const whatsapp = clinic.whatsapp ? `https://wa.me/${clinic.whatsapp.replace(/\D/g, '')}` : '';
  const hasHours = Object.keys(clinic.opening_hours).length > 0;
  const request = `/request-appointment?clinic=${clinic.slug}`;
  const facilities = [
    ...clinic.amenities.map((item) => ({ text: item.name, icon: ShieldCheck })),
    clinic.parking_available && { text: 'Parking', icon: Car },
    clinic.accepts_insurance && { text: 'Accepts insurance', icon: ShieldCheck },
    clinic.is_emergency_available && { text: 'Emergency care', icon: Siren },
  ].filter(Boolean) as { text: string; icon: typeof Car }[];
  const social = [['Facebook', clinic.facebook_url], ['Instagram', clinic.instagram_url]].filter(([, url]) => url);

  return (
    <div className="container-page">
      <JsonLd data={clinicLd(clinic)} />
      <TrackView event="clinic_profile_view" details={{ clinic: clinic.slug }} />
      <Breadcrumbs items={[
        { name: 'Find clinics', href: '/clinics' },
        ...clinic.location.filter((item) => item.kind === 'city' || item.kind === 'area').map((item) => ({ name: item.name, href: `/dental-clinics/${item.slug}` })),
        { name: clinic.name, href: `/clinics/${clinic.slug}` },
      ]} />

      <header className="card overflow-hidden">
        {clinic.cover_image_url && (
          <div className="relative h-48 md:h-72">
            <Image src={clinic.cover_image_url} alt={`${clinic.name}`} fill priority sizes="(max-width: 1280px) 100vw, 1216px" className="object-cover" />
          </div>
        )}
        <div className="p-6 md:p-8">
          <div className="flex flex-col gap-5 sm:flex-row">
            <ClinicLogo name={clinic.name} url={clinic.logo_url} className="h-20 w-20 text-2xl" />
            <div className="min-w-0 flex-1">
              <h1 className="text-2xl font-bold md:text-3xl">{clinic.name}</h1>
              {clinic.name_ne && <p lang="ne" className="mt-1 text-gray-600">{clinic.name_ne}</p>}
              <div className="mt-3 flex flex-wrap items-center gap-3 text-sm">
                <VerificationBadge status={clinic.verification_status} date={clinic.last_verified_at} />
                <Rating value={clinic.average_rating} count={clinic.total_reviews} />
                {clinic.is_open_now !== null && <span className="font-medium text-gray-700">{clinic.is_open_now ? 'Open now' : 'Closed now'}</span>}
              </div>
              {address && <p className="mt-3 flex gap-2 text-gray-700"><MapPin className="mt-1 h-4 w-4 flex-none text-primary-700" aria-hidden />{address}</p>}
            </div>
          </div>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href={request} className="btn-primary !px-5 !py-2.5 text-sm">Request appointment</Link>
            {whatsapp && <TrackedLink event="whatsapp_click" clinic={clinic.slug} href={whatsapp} className="btn-secondary !px-4 !py-2 text-sm"><MessageCircle className="h-4 w-4" /> WhatsApp</TrackedLink>}
            {clinic.phone && <TrackedLink event="phone_click" clinic={clinic.slug} href={`tel:${clinic.phone}`} className="btn-secondary !px-4 !py-2 text-sm"><Phone className="h-4 w-4" /> Call</TrackedLink>}
            {directions && <TrackedLink event="directions_click" clinic={clinic.slug} href={directions} className="btn-secondary !px-4 !py-2 text-sm"><Navigation className="h-4 w-4" /> Directions</TrackedLink>}
            {clinic.website && <TrackedLink event="website_click" clinic={clinic.slug} href={clinic.website} className="btn-secondary !px-4 !py-2 text-sm"><Globe className="h-4 w-4" /> Website</TrackedLink>}
            <SaveButton id={clinic.id} name={clinic.name} withText />
          </div>
          {clinic.verification_status !== 'verified' && (
            <p className="mt-5 text-sm text-gray-600">
              We collected these details from public sources and have not yet confirmed them with the clinic. Call before you travel.
            </p>
          )}
        </div>
      </header>

      <div className="mt-8 grid gap-8 lg:grid-cols-[1fr_22rem]">
        <div className="min-w-0 space-y-10">
          {clinic.description && (
            <section><h2 className="section-heading">About the clinic</h2><p className="whitespace-pre-line text-gray-700">{clinic.description}</p></section>
          )}

          <section>
            <h2 className="section-heading">Treatments</h2>
            {clinic.services.length > 0 ? (
              <ul className="flex flex-wrap gap-2">
                {clinic.services.map((service) => (
                  <li key={service.id}>{service.treatment
                    ? <Link href={`/treatments/${service.treatment}`} className="chip">{service.name}</Link>
                    : <span className="chip">{service.name}</span>}</li>
                ))}
              </ul>
            ) : <p className="text-gray-600">We do not have a confirmed list of treatments for this clinic. Ask the clinic about the treatment you need.</p>}
          </section>

          <section>
            <h2 className="section-heading">Prices</h2>
            {clinic.prices.length > 0
              ? <><PriceTable prices={clinic.prices} show="treatment" /><PriceNote /></>
              : <p className="text-gray-600">Contact clinic for pricing. The <Link href="/dental-cost-guide" className="text-link">cost guide</Link> shows what other clinics publish.</p>}
          </section>

          {clinic.dentists.length > 0 && (
            <section><h2 className="section-heading">Dentists</h2><div className="grid gap-4 sm:grid-cols-2">{clinic.dentists.map((dentist) => <DentistCard key={dentist.id} dentist={dentist} />)}</div></section>
          )}

          {facilities.length > 0 && (
            <section>
              <h2 className="section-heading">Facilities</h2>
              <ul className="grid gap-3 sm:grid-cols-2">
                {facilities.map(({ text, icon: Icon }) => <li key={text} className="flex items-center gap-2 text-gray-700"><Icon className="h-4 w-4 text-primary-700" aria-hidden />{text}</li>)}
              </ul>
            </section>
          )}

          {clinic.gallery.length > 0 && (
            <section>
              <h2 className="section-heading">Photos</h2>
              <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
                {clinic.gallery.map((photo) => photo.image_url && (
                  <figure key={photo.id}>
                    <Image src={photo.image_url} alt={photo.caption || `Photo of ${clinic.name}`} width={400} height={300} className="aspect-[4/3] w-full rounded-xl object-cover" />
                    {photo.caption && <figcaption className="mt-1 text-xs text-gray-600">{photo.caption}</figcaption>}
                  </figure>
                ))}
              </div>
            </section>
          )}

          <section>
            <h2 className="section-heading">Patient reviews</h2>
            {clinic.reviews.length === 0 ? (
              <p className="text-gray-600">No reviews yet. Reviews here come only from patients whose visit was booked and completed through NepalDental.</p>
            ) : (
              <ul className="space-y-4">
                {clinic.reviews.map((review) => (
                  <li key={review.id} className="card p-5">
                    <p className="flex flex-wrap items-center gap-x-3 text-sm text-gray-600">
                      <strong className="text-gray-800">{review.name}</strong> {review.rating} out of 5 · {day(review.created_at)}
                      {review.is_verified_visit && <span className="badge-primary">Visit confirmed</span>}
                    </p>
                    {review.title && <h3 className="mt-2 font-semibold">{review.title}</h3>}
                    <p className="mt-1 text-gray-700">{review.body}</p>
                    {review.reply && <p className="mt-3 rounded-xl bg-gray-50 p-3 text-sm text-gray-700"><strong>The clinic replied:</strong> {typeof review.reply === 'string' ? review.reply : (review.reply as { body: string }).body}</p>}
                  </li>
                ))}
              </ul>
            )}
          </section>

          <Faqs faqs={clinic.faqs} heading={`Questions about ${clinic.name}`} />
        </div>

        <aside className="space-y-6">
          <section className="card p-5" aria-labelledby="hours">
            <h2 id="hours" className="flex items-center gap-2 text-lg font-semibold"><Clock className="h-5 w-5 text-primary-700" aria-hidden /> Opening hours</h2>
            {hasHours ? (
              <table className="mt-3 w-full text-sm">
                <tbody>{DAYS.map(({ key, name }) => (
                  <tr key={key}><th scope="row" className="py-1 text-left font-normal text-gray-600">{name}</th><td className="py-1 text-right text-gray-800">{hoursText(clinic.opening_hours[key])}</td></tr>
                ))}</tbody>
              </table>
            ) : <p className="mt-2 text-sm text-gray-600">We do not know this clinic’s hours. Call to check before you visit.</p>}
          </section>

          <section className="card p-5" aria-labelledby="contact">
            <h2 id="contact" className="text-lg font-semibold">Contact</h2>
            <ul className="mt-3 space-y-2 text-sm text-gray-700">
              {[clinic.phone, clinic.phone_alt].filter(Boolean).map((phone) => (
                <li key={phone} className="flex items-center gap-2"><Phone className="h-4 w-4 text-primary-700" aria-hidden /><TrackedLink event="phone_click" clinic={clinic.slug} href={`tel:${phone}`} className="hover:underline">{phone}</TrackedLink></li>
              ))}
              {clinic.email && <li className="flex items-center gap-2"><Mail className="h-4 w-4 text-primary-700" aria-hidden /><TrackedLink event="email_click" clinic={clinic.slug} href={`mailto:${clinic.email}`} className="break-all hover:underline">{clinic.email}</TrackedLink></li>}
              {social.map(([name, url]) => <li key={name} className="flex items-center gap-2"><ExternalLink className="h-4 w-4 text-primary-700" aria-hidden /><a href={url} target="_blank" rel="noopener noreferrer" className="hover:underline">{name}</a></li>)}
              {!clinic.phone && !clinic.email && !clinic.website && social.length === 0 && <li className="text-gray-600">We have no contact details for this clinic yet.</li>}
            </ul>
          </section>

          <section className="card p-5" aria-labelledby="where">
            <h2 id="where" className="text-lg font-semibold">Location</h2>
            {located
              ? <div className="mt-3 h-64"><ClinicMap pins={[{ slug: clinic.slug, name: clinic.name, latitude: Number(clinic.latitude), longitude: Number(clinic.longitude), detail: address }]} /></div>
              : <p className="mt-2 text-sm text-gray-600">We do not have an exact map position for this clinic.</p>}
          </section>

          <section className="card p-5 text-sm" aria-labelledby="sources">
            <h2 id="sources" className="text-lg font-semibold">Where this comes from</h2>
            <ul className="mt-3 space-y-1.5 text-gray-700">
              {clinic.sources.map((source, index) => (
                <li key={index}>
                  {source.url ? <a href={source.url} target="_blank" rel="noopener noreferrer nofollow" className="text-link">{source.label}</a> : source.label}
                  {source.collected_at && `, collected ${day(source.collected_at)}`}
                </li>
              ))}
              {clinic.registration_number && <li>Registration number given: {clinic.registration_number}</li>}
              {clinic.established_year && <li>Established {clinic.established_year}</li>}
            </ul>
            <p className="mt-4 flex items-start gap-2 text-gray-600">
              <UserRound className="mt-0.5 h-4 w-4 flex-none" aria-hidden />
              <span>
                {!clinic.is_claimed && <><Link href={`/for-clinics/register?kind=claim&clinic=${clinic.slug}`} className="text-link">Is this your clinic?</Link> · </>}
                <Link href={`/for-clinics/register?kind=update&clinic=${clinic.slug}`} className="text-link">Suggest a correction</Link>
              </span>
            </p>
          </section>
        </aside>
      </div>

      {similar.length > 0 && (
        <section className="mt-14">
          <h2 className="section-heading">{located ? 'Other clinics nearby' : `Other clinics in ${place?.name ?? 'Nepal'}`}</h2>
          <div className="grid gap-5 md:grid-cols-3">{similar.map((item) => <ClinicCard key={item.id} clinic={item} />)}</div>
        </section>
      )}
    </div>
  );
}
