import Link from 'next/link';
import type { SiteData } from '@/types/directory';

/** Site-wide notices written in the admin. */
export default function Banners({ banners }: { banners: SiteData['banners'] }) {
  return banners.map((banner) => (
    <p key={banner.id} className="bg-primary-800 px-4 py-2 text-center text-sm text-white">
      {banner.text}{' '}
      {banner.link_url && <Link href={banner.link_url} className="font-semibold underline">{banner.link_text || 'Read more'}</Link>}
    </p>
  ));
}
