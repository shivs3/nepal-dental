import type { Metadata } from 'next';
import Link from 'next/link';

export const metadata: Metadata = { title: 'Page not found', robots: { index: false } };

export default function NotFound() {
  return (
    <div className="container-page">
      <div className="mx-auto max-w-xl py-16">
        <h1 className="text-3xl font-bold">We cannot find that page</h1>
        <p className="mt-3 text-gray-700">The address may be wrong, or the clinic or article may have been removed.</p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/clinics" className="btn-primary !px-5 !py-2.5 text-sm">Find a clinic</Link>
          <Link href="/" className="btn-secondary !px-5 !py-2 text-sm">Go to the homepage</Link>
        </div>
      </div>
    </div>
  );
}
