import type { Metadata } from 'next';
import Image from 'next/image';
import Link from 'next/link';
import JsonLd from '@/components/seo/JsonLd';
import BlogCard from '@/components/ui/BlogCard';
import Breadcrumbs from '@/components/ui/Breadcrumbs';
import Faqs from '@/components/ui/Faqs';
import Markdown, { headings } from '@/components/ui/Markdown';
import Sources, { EducationNote, ReviewStatus } from '@/components/ui/Sources';
import { articleLd, pageMeta } from '@/lib/seo';
import { getData, getPage, optional, redirectOrNotFound } from '@/lib/server';
import type { Post, PostDetail } from '@/types/directory';

type Props = { params: Promise<{ slug: string }> };
const load = (slug: string) => getData<PostDetail>(`/blog/posts/${encodeURIComponent(slug)}/`);

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const post = await load(slug);
  if (!post) return redirectOrNotFound(`/blog/${slug}`);
  return pageMeta({
    title: post.title, description: post.excerpt, path: `/blog/${post.slug}`,
    seo: post.seo, noindex: post.noindex, type: 'article', image: post.featured_image_url,
  });
}

export default async function ArticlePage({ params }: Props) {
  const { slug } = await params;
  const post = await load(slug);
  if (!post) return redirectOrNotFound(`/blog/${slug}`);
  const more = post.category_slug
    ? await optional(getPage<Post>('/blog/posts/', { category: post.category_slug, page_size: 4 }), null) : null;
  const related = (more?.results ?? []).filter((item) => item.slug !== post.slug).slice(0, 3);
  const contents = headings(post.content);
  return (
    <div className="container-page">
      <JsonLd data={articleLd(post)} />
      <Breadcrumbs items={[
        { name: 'Dental health blog', href: '/blog' },
        ...(post.category_name ? [{ name: post.category_name, href: `/blog?category=${post.category_slug}` }] : []),
        { name: post.title, href: `/blog/${post.slug}` },
      ]} />
      <article className="mx-auto max-w-3xl space-y-8">
        <header>
          <h1 className="text-3xl font-bold leading-tight md:text-4xl">{post.title}</h1>
          <p className="mt-4 text-lg text-gray-700">{post.excerpt}</p>
          <p className="mt-4 text-sm text-gray-600">{post.author_name && `By ${post.author_name} · `}{post.reading_time_minutes} min read</p>
          <ReviewStatus review={post.medical_review} updated={post.updated_at} />
        </header>
        {post.featured_image_url && <Image src={post.featured_image_url} alt="" width={960} height={540} priority className="aspect-video w-full rounded-2xl object-cover" />}
        {contents.length > 2 && (
          <nav aria-label="On this page" className="rounded-2xl border border-gray-100 bg-white p-5">
            <h2 className="text-base font-semibold">On this page</h2>
            <ul className="mt-2 space-y-1 text-sm">{contents.map((item) => <li key={item.id}><a className="text-link" href={`#${item.id}`}>{item.text}</a></li>)}</ul>
          </nav>
        )}
        <Markdown>{post.content}</Markdown>
        <EducationNote />
        {post.treatment_slug && (
          <div className="flex flex-wrap gap-3">
            <Link className="btn-primary !px-5 !py-2.5 text-sm" href={`/clinics?treatment=${post.treatment_slug}`}>Find clinics for {post.treatment_name?.toLowerCase()}</Link>
            <Link className="btn-secondary !px-5 !py-2 text-sm" href={`/treatments/${post.treatment_slug}`}>About {post.treatment_name?.toLowerCase()}</Link>
          </div>
        )}
        <Faqs faqs={post.faqs} />
        <Sources references={post.references} />
      </article>
      {related.length > 0 && <section className="mt-14"><h2 className="section-heading">More on this topic</h2><div className="grid gap-5 md:grid-cols-3">{related.map((item) => <BlogCard key={item.id} post={item} />)}</div></section>}
    </div>
  );
}
