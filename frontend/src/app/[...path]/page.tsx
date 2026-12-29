import type { Metadata } from 'next';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import Markdown from '@/components/ui/Markdown';
import { pageMeta } from '@/lib/seo';
import { getData, getSite, redirectOrNotFound } from '@/lib/server';
import type { CmsPage } from '@/types/directory';

/** Pages written in the admin (About, Contact, Privacy...), then old addresses, then "not found". */
type Props = { params: Promise<{ path: string[] }> };

async function load(path: string[]) {
  const decoded = path.map((part) => { try { return decodeURIComponent(part); } catch { return part; } });
  if (path.length === 1 && /^[\w-]+$/.test(decoded[0])) {
    const page = await getData<CmsPage>(`/directory/pages/${decoded[0]}/`);
    if (page) return page;
  }
  return redirectOrNotFound(`/${decoded.join('/')}`);
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const page = await load((await params).path);
  const words = page.content.replace(/[#*_>[\]]|\(\S+\)/g, '').replace(/\s+/g, ' ').trim();
  return pageMeta({ title: page.title, description: words.slice(0, 155), path: `/${page.slug}`, seo: page.seo });
}

export default async function ContentPage({ params }: Props) {
  const page = await load((await params).path);
  const { config } = page.slug === 'contact' ? await getSite() : { config: null };
  const contact = config && [
    config.contact_email && ['Email', `mailto:${config.contact_email}`, config.contact_email],
    config.contact_phone && ['Phone', `tel:${config.contact_phone}`, config.contact_phone],
    config.contact_address && ['Address', '', config.contact_address],
  ].filter(Boolean) as [string, string, string][];
  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: page.title, href: `/${page.slug}` }]} />
      <div className="mx-auto max-w-3xl">
        <h1 className="mb-6 text-3xl font-bold md:text-4xl">{page.title}</h1>
        {contact && contact.length > 0 && (
          <dl className="card mb-8 space-y-2 p-6">
            {contact.map(([name, href, value]) => <div key={name} className="flex gap-3"><dt className="w-20 text-gray-600">{name}</dt><dd>{href ? <a className="text-link" href={href}>{value}</a> : value}</dd></div>)}
          </dl>
        )}
        <Markdown>{page.content}</Markdown>
      </div>
    </div>
  );
}
