import Link from 'next/link';
import { ChevronRight } from 'lucide-react';
import JsonLd from '@/components/seo/JsonLd';
import { breadcrumbLd } from '@/lib/seo';

export type Crumb = { name: string; href: string };

export default function Breadcrumbs({ items }: { items: Crumb[] }) {
  const all = [{ name: 'Home', href: '/' }, ...items];
  return (
    <nav aria-label="Breadcrumb" className="py-4 text-sm text-gray-600">
      <JsonLd data={breadcrumbLd(all)} />
      <ol className="flex flex-wrap items-center gap-1">
        {all.map((item, index) => (
          <li key={item.href} className="flex items-center gap-1">
            {index > 0 && <ChevronRight className="h-3.5 w-3.5 text-gray-400" aria-hidden />}
            {index === all.length - 1
              ? <span aria-current="page" className="text-gray-800">{item.name}</span>
              : <Link href={item.href} className="hover:text-primary-700 hover:underline">{item.name}</Link>}
          </li>
        ))}
      </ol>
    </nav>
  );
}
