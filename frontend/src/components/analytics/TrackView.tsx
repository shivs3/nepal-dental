'use client';

import { useEffect } from 'react';
import { track } from '@/lib/analytics';

type Args = Parameters<typeof track>;

/** Records one event when a page is opened. */
export default function TrackView({ event, details }: { event: Args[0]; details?: Args[1] }) {
  const key = JSON.stringify(details ?? {});
  useEffect(() => {
    // Waits for the tag to be set up on a first visit to this page.
    const timer = setTimeout(() => track(event, JSON.parse(key)), 500);
    return () => clearTimeout(timer);
  }, [event, key]);
  return null;
}
