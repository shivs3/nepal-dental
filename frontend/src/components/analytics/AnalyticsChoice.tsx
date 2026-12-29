'use client';

import { CONSENT_KEY } from '@/lib/analytics';

/** Lets a visitor change their mind about visit statistics. */
export default function AnalyticsChoice({ enabled }: { enabled: boolean }) {
  if (!enabled) return null;
  return (
    <button
      className="underline"
      onClick={() => {
        const had = localStorage.getItem(CONSENT_KEY) === 'yes';
        localStorage.removeItem(CONSENT_KEY);
        if (had) window.location.reload();
        else window.dispatchEvent(new Event('nepaldental-consent'));
      }}
    >
      Visit statistics choice
    </button>
  );
}
