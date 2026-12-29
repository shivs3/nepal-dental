import Image from 'next/image';
import Link from 'next/link';
import type { Post } from '@/types/directory';
import { day } from '@/lib/format';

export default function BlogCard({ post }: { post: Post }) {
  return (
    <article className="card card-hover relative flex h-full flex-col overflow-hidden">
      {post.featured_image_url && <Image src={post.featured_image_url} alt="" width={480} height={270} className="aspect-video w-full object-cover" />}
      <div className="flex flex-1 flex-col p-5">
        {post.category_name && <p className="text-sm font-medium text-primary-700">{post.category_name}</p>}
        <h3 className="mt-1 text-lg font-semibold leading-snug"><Link href={`/blog/${post.slug}`} className="after:absolute after:inset-0">{post.title}</Link></h3>
        <p className="mt-2 line-clamp-3 text-sm text-gray-600">{post.excerpt}</p>
        <p className="mt-auto pt-4 text-xs text-gray-600">{day(post.published_at)} · {post.reading_time_minutes} min read</p>
      </div>
    </article>
  );
}
