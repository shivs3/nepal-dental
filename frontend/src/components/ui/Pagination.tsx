import Link from 'next/link';

/** Page links that search engines can follow. `href` builds the address of a page number. */
export default function Pagination({ page, pages, href }: { page: number; pages: number; href: (page: number) => string }) {
  if (pages <= 1) return null;
  const shown = [...new Set([1, page - 1, page, page + 1, pages])].filter((n) => n >= 1 && n <= pages).sort((a, b) => a - b);
  return (
    <nav aria-label="Pages" className="mt-8 flex flex-wrap items-center justify-center gap-2">
      {page > 1 && <Link rel="prev" className="chip" href={href(page - 1)}>Previous</Link>}
      {shown.map((n, index) => (
        <span key={n} className="flex items-center gap-2">
          {index > 0 && n - shown[index - 1] > 1 && <span className="text-gray-500">…</span>}
          {n === page
            ? <span aria-current="page" className="rounded-full bg-primary-700 px-4 py-2 text-sm font-semibold text-white">{n}</span>
            : <Link className="chip" href={href(n)} aria-label={`Page ${n}`}>{n}</Link>}
        </span>
      ))}
      {page < pages && <Link rel="next" className="chip" href={href(page + 1)}>Next</Link>}
    </nav>
  );
}
