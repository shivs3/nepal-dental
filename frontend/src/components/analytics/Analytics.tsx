'use client';

import { useEffect, useState } from 'react';
import { usePathname } from 'next/navigation';
import Link from 'next/link';
import Script from 'next/script';
import { CONSENT_KEY } from '@/lib/analytics';

/** Loads Google's tag only after the visitor agrees. Uses Tag Manager if set, otherwise GA4. */
export default function Analytics({ ga4, gtm }: { ga4: string; gtm: string }) {
  const [choice, setChoice] = useState<'loading' | 'ask' | 'yes' | 'no'>('loading');
  const [ready, setReady] = useState(false);
  const pathname = usePathname();
  const safeId = (id: string) => (/^[A-Z0-9-]+$/i.test(id) ? id : '');
  const tag = safeId(gtm) || safeId(ga4);

  useEffect(() => {
    const read = () => {
      const saved = localStorage.getItem(CONSENT_KEY);
      setChoice(saved === 'yes' ? 'yes' : saved === 'no' ? 'no' : 'ask');
    };
    read();
    window.addEventListener('nepaldental-consent', read);
    return () => window.removeEventListener('nepaldental-consent', read);
  }, []);

  useEffect(() => {
    if (!tag || choice !== 'yes') return;
    window.dataLayer = window.dataLayer || [];
    if (!gtm && !window.gtag) {
      // Google's snippet pushes the arguments object itself, not an array.
      window.gtag = function gtag() {
        // eslint-disable-next-line prefer-rest-params
        window.dataLayer!.push(arguments);
      };
      window.gtag('js', new Date());
      window.gtag('config', ga4, { send_page_view: false, allow_google_signals: false });
    }
    setReady(true);
  }, [choice, tag, ga4, gtm]);

  useEffect(() => {
    if (!ready || choice !== 'yes') return;
    // The address goes without its query, which can hold typed searches or a position.
    const page = { page_location: window.location.origin + pathname, page_path: pathname, page_referrer: '' };
    if (window.gtag) {
      window.gtag('set', page);
      window.gtag('event', 'page_view', page);
    } else {
      window.dataLayer?.push({ event: 'page_view_clean', ...page });
    }
  }, [ready, choice, pathname]);

  if (!tag) return null;

  const decide = (value: 'yes' | 'no') => {
    localStorage.setItem(CONSENT_KEY, value);
    setChoice(value);
  };

  return (
    <>
      {ready && choice === 'yes' && (
        <Script
          id="google-tag"
          src={gtm ? `https://www.googletagmanager.com/gtm.js?id=${tag}` : `https://www.googletagmanager.com/gtag/js?id=${tag}`}
          strategy="afterInteractive"
        />
      )}
      {choice === 'ask' && (
        <section aria-label="Visit statistics" className="fixed inset-x-3 bottom-3 z-40 mx-auto max-w-xl rounded-2xl border border-gray-200 bg-white p-4 shadow-soft-lg">
          <p className="text-sm text-gray-700">
            May we count visits with Google Analytics? It helps us see which pages are useful. We never send it your
            name, contact details, messages or location. <Link href="/privacy" className="text-link">Privacy policy</Link>
          </p>
          <div className="mt-3 flex gap-2">
            <button className="btn-secondary !px-4 !py-2 text-sm" onClick={() => decide('yes')}>Allow</button>
            <button className="btn-secondary !px-4 !py-2 text-sm" onClick={() => decide('no')}>No thanks</button>
          </div>
        </section>
      )}
    </>
  );
}
