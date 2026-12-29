import type { Metadata } from 'next';
import Link from 'next/link';
import BlogCard from '@/components/ui/BlogCard';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import Pagination from '@/components/ui/Pagination';
import { cn } from '@/lib/utils';
import { pageMeta } from '@/lib/seo';
import { getData, getPage, optional, redirectOrNotFound } from '@/lib/server';
import type { Post, PostCategory } from '@/types/directory';

type Props = { searchParams: Promise<{ category?: string; page?: string }> };

async function load(searchParams: Props['searchParams']) {
  const { category = '', page: raw } = await searchParams;
  const page = Math.max(1, Math.floor(Number(raw)) || 1);
  const answer = await optional(getData<PostCategory[]>('/blog/categories/'), null);
  const categories = answer ?? [];
  return { page, category, categories, current: categories.find((item) => item.slug === category) };
}
const link = (category: string, page = 1) => {
  const params = new URLSearchParams({ ...(category && { category }), ...(page > 1 && { page: String(page) }) }).toString();
  return `/blog${params ? `?${params}` : ''}`;
};

export async function generateMetadata({ searchParams }: Props): Promise<Metadata> {
  const { page, category, current } = await load(searchParams);
  return pageMeta({
    title: `${current ? current.name : 'Dental Health Blog'}${page > 1 ? `, page ${page}` : ''}`,
    description: current?.description || 'Plain articles on tooth pain, gum care, children’s teeth, treatments and costs in Nepal, with sources.',
    path: link(category, page), noindex: Boolean(category && !current?.post_count),
  });
}

export default async function BlogPage({ searchParams }: Props) {
  const { page, category, categories, current } = await load(searchParams);
  const posts = await getPage<Post>('/blog/posts/', { category, page, page_size: 12 });
  if (page > 1 && posts.results.length === 0) return redirectOrNotFound('/blog/page');
  return (
    <div className="container-page">
      <Breadcrumbs items={[{ name: 'Dental health blog', href: '/blog' }, ...(current ? [{ name: current.name, href: link(category) }] : [])]} />
      <h1 className="section-heading">{current?.name ?? 'Dental health blog'}</h1>
      <p className="section-subheading">{current?.description || 'General information with its sources. It does not replace seeing a dentist.'}</p>
      <nav aria-label="Topics" className="mb-8 flex flex-wrap gap-2">
        <Link href="/blog" aria-current={category ? undefined : 'page'} className="chip">All</Link>
        {categories.filter((item) => item.post_count > 0).map((item) => (
          <Link key={item.slug} href={link(item.slug)} aria-current={item.slug === category ? 'page' : undefined} className="chip">{item.name}</Link>
        ))}
      </nav>
      {posts.results.length
        ? <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">{posts.results.map((post) => <BlogCard key={post.id} post={post} />)}</div>
        : <p className="card p-6 text-gray-700">There are no articles here yet.</p>}
      <Pagination page={page} pages={posts.total_pages} href={(number) => link(category, number)} />
    </div>
  );
}
