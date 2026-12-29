import type { Metadata } from 'next';
import { HomeSection, type HomeData } from '@/components/home/sections';
import JsonLd from '@/components/seo/JsonLd';
import { pageMeta, websiteLd } from '@/lib/seo';
import { getData, getPage, getSite, optional, searchClinics } from '@/lib/server';
import type { DentistSummary, LocationSummary, Post, TreatmentSummary } from '@/types/directory';

export async function generateMetadata(): Promise<Metadata> {
  const { config } = await getSite();
  const title = config.default_meta_title || 'Dental Clinics in Nepal: Compare and Request an Appointment';
  return {
    ...pageMeta({
      title, path: '/', image: config.og_image,
      description: config.default_meta_description
        || 'Find dental clinics across Nepal, compare the prices they publish, read plain treatment guides and send an appointment request.',
    }),
    title: { absolute: title },
  };
}

const DEFAULT_ORDER = ['hero', 'treatments', 'nearby', 'featured', 'locations', 'costs', 'how', 'dentists', 'articles', 'testimonials', 'clinics_cta', 'faqs'];

export default async function HomePage() {
  const site = await getSite();
  const [treatments, featured, rated, locations, dentists, posts] = await Promise.all([
    optional(getData<TreatmentSummary[]>('/directory/treatments/'), null),
    optional(searchClinics({ page_size: 6 }, 300), null),
    optional(searchClinics({ sort: 'rating', min_reviews: 1, page_size: 3 }, 300), null),
    optional(getData<LocationSummary[]>('/directory/locations/'), null),
    optional(getPage<DentistSummary>('/dentists/', { page_size: 3 }), null),
    optional(getPage<Post>('/blog/posts/', { page_size: 3 }), null),
  ]);
  const data: HomeData = {
    site, treatments: treatments ?? [], featured: featured?.results ?? [], rated: rated?.results ?? [],
    locations: locations ?? [], dentists: dentists?.results ?? [], posts: posts?.results ?? [],
  };
  const sections = site.sections.length
    ? site.sections.filter((section) => section.is_visible).sort((a, b) => a.order - b.order)
    : DEFAULT_ORDER.map((key, order) => ({ key, heading: '', text: '', is_visible: true, order }));
  return (
    <>
      <JsonLd data={websiteLd()} />
      {sections.map((section) => <HomeSection key={section.key} section={section} data={data} />)}
    </>
  );
}
