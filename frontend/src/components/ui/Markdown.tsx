import Link from 'next/link';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

export const headingId = (text: string) =>
  text.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-+|-+$/g, '');

export const headings = (content: string) =>
  [...content.matchAll(/^## +(.+)$/gm)].map((match) => ({ text: match[1].trim(), id: headingId(match[1]) }));

/** Text written in the admin. Raw HTML in it is shown as text, never run. */
export default function Markdown({ children }: { children: string }) {
  return (
    <div className="prose max-w-none prose-headings:scroll-mt-24 prose-a:text-primary-700 dark:prose-invert dark:prose-a:text-primary-300">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children: text }) => <h2>{text}</h2>,
          h2: ({ children: text }) => <h2 id={headingId(String(text))}>{text}</h2>,
          table: ({ children: rows }) => <div className="overflow-x-auto"><table>{rows}</table></div>,
          a: ({ href = '', children: text }) =>
            href.startsWith('/') || href.startsWith('#')
              ? <Link href={href}>{text}</Link>
              : <a href={href} target="_blank" rel="noopener noreferrer">{text}</a>,
          // eslint-disable-next-line @next/next/no-img-element
          img: ({ src, alt }) => <img src={typeof src === 'string' ? src : undefined} alt={alt ?? ''} loading="lazy" />,
        }}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}
