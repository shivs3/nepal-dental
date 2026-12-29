import type { Metadata } from 'next';
import type { ClinicDetail, DentistDetail, Faq, PostDetail, Seo } from '@/types/directory';
import { SITE_NAME, SITE_URL } from './config';
import { DAYS } from './format';

export const absolute = (path: string) => (path.startsWith('http') ? path : `${SITE_URL}${path}`);

/** Page metadata. Whatever an editor typed in the admin wins over the built-in wording. */
export function pageMeta(input: {
  title: string; description: string; path: string;
  seo?: Seo | null; noindex?: boolean; type?: 'website' | 'article'; image?: string | null;
}): Metadata {
  const { seo } = input;
  const title = seo?.title || input.title;
  const description = (seo?.description || input.description).slice(0, 300);
  const canonical = seo?.canonical || input.path;
  const image = seo?.image || input.image;
  return {
    title: seo?.title ? { absolute: seo.title } : title,
    description,
    alternates: { canonical },
    robots: seo?.noindex || input.noindex ? { index: false, follow: true } : { index: true, follow: true },
    openGraph: {
      title: seo?.og_title || title,
      description: seo?.og_description || description,
      url: canonical, siteName: SITE_NAME, locale: 'en_US', type: input.type ?? 'website',
      images: image ? [image] : undefined,
    },
    twitter: { card: image ? 'summary_large_image' : 'summary' },
  };
}

export const organizationLd = (config: { contact_email: string; facebook_url: string; instagram_url: string }) => ({
  '@context': 'https://schema.org',
  '@type': 'Organization',
  '@id': `${SITE_URL}/#organization`,
  name: SITE_NAME,
  url: SITE_URL,
  logo: `${SITE_URL}/icon.svg`,
  ...(config.contact_email && { email: config.contact_email }),
  ...((config.facebook_url || config.instagram_url) && {
    sameAs: [config.facebook_url, config.instagram_url].filter(Boolean),
  }),
});

export const websiteLd = () => ({
  '@context': 'https://schema.org',
  '@type': 'WebSite',
  name: SITE_NAME,
  url: SITE_URL,
  publisher: { '@id': `${SITE_URL}/#organization` },
  potentialAction: {
    '@type': 'SearchAction',
    target: { '@type': 'EntryPoint', urlTemplate: `${SITE_URL}/clinics?q={search_term_string}` },
    'query-input': 'required name=search_term_string',
  },
});

export const breadcrumbLd = (items: { name: string; href: string }[]) => ({
  '@context': 'https://schema.org',
  '@type': 'BreadcrumbList',
  itemListElement: items.map((item, index) => ({
    '@type': 'ListItem', position: index + 1, name: item.name, item: absolute(item.href),
  })),
});

export const faqLd = (faqs: Faq[]) => ({
  '@context': 'https://schema.org',
  '@type': 'FAQPage',
  mainEntity: faqs.map((faq) => ({
    '@type': 'Question', name: faq.question, acceptedAnswer: { '@type': 'Answer', text: faq.answer },
  })),
});

export const clinicListLd = (name: string, clinics: { name: string; slug: string }[]) => ({
  '@context': 'https://schema.org',
  '@type': 'ItemList',
  name,
  itemListElement: clinics.map((clinic, index) => ({
    '@type': 'ListItem', position: index + 1, name: clinic.name, url: absolute(`/clinics/${clinic.slug}`),
  })),
});

/** Only facts held about the clinic. A rating appears only when real reviews stand behind it. */
export function clinicLd(clinic: ClinicDetail) {
  const hours = DAYS.flatMap(({ key, name }) => {
    const day = clinic.opening_hours?.[key];
    if (!day || day.is_closed || !day.open || !day.close) return [];
    return [{ '@type': 'OpeningHoursSpecification', dayOfWeek: name, opens: day.open, closes: day.close }];
  });
  const sameAs = [clinic.website, clinic.facebook_url, clinic.instagram_url].filter(Boolean);
  return {
    '@context': 'https://schema.org',
    '@type': 'Dentist',
    name: clinic.name,
    url: absolute(`/clinics/${clinic.slug}`),
    ...(clinic.logo_url && { logo: clinic.logo_url }),
    ...(clinic.cover_image_url && { image: clinic.cover_image_url }),
    ...(clinic.phone && { telephone: clinic.phone }),
    ...(clinic.email && { email: clinic.email }),
    address: {
      '@type': 'PostalAddress',
      ...(clinic.address && { streetAddress: clinic.address }),
      ...(clinic.city && { addressLocality: clinic.city }),
      ...(clinic.postal_code && { postalCode: clinic.postal_code }),
      addressCountry: 'NP',
    },
    ...(clinic.latitude && clinic.longitude && {
      geo: { '@type': 'GeoCoordinates', latitude: Number(clinic.latitude), longitude: Number(clinic.longitude) },
    }),
    ...(hours.length > 0 && { openingHoursSpecification: hours }),
    ...(sameAs.length > 0 && { sameAs }),
    ...(clinic.total_reviews > 0 && {
      aggregateRating: {
        '@type': 'AggregateRating', ratingValue: Number(clinic.average_rating),
        reviewCount: clinic.total_reviews, bestRating: 5, worstRating: 1,
      },
    }),
  };
}

export const dentistLd = (dentist: DentistDetail) => ({
  '@context': 'https://schema.org',
  '@type': 'Person',
  name: dentist.full_name,
  jobTitle: 'Dentist',
  url: absolute(`/dentists/${dentist.slug}`),
  ...(dentist.profile_photo_url && { image: dentist.profile_photo_url }),
  ...(dentist.clinic_name && dentist.clinic_slug && {
    worksFor: { '@type': 'Dentist', name: dentist.clinic_name, url: absolute(`/clinics/${dentist.clinic_slug}`) },
  }),
});

export const articleLd = (post: PostDetail) => ({
  '@context': 'https://schema.org',
  '@type': 'Article',
  headline: post.title,
  description: post.excerpt,
  datePublished: post.published_at,
  dateModified: post.updated_at,
  mainEntityOfPage: absolute(`/blog/${post.slug}`),
  author: { '@type': 'Organization', name: post.author_name || SITE_NAME },
  publisher: { '@id': `${SITE_URL}/#organization` },
  ...(post.featured_image_url && { image: post.featured_image_url }),
  ...(post.references.length > 0 && { citation: post.references.map((reference) => reference.url) }),
});
