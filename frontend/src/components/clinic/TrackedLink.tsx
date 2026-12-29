'use client';

import type { AnchorHTMLAttributes } from 'react';
import { track, type TrackEvent } from '@/lib/analytics';

/** An ordinary link that also counts the click, if the visitor allows that. */
export default function TrackedLink({ event, clinic, ...props }: AnchorHTMLAttributes<HTMLAnchorElement> & { event: TrackEvent; clinic: string }) {
  const external = props.href?.startsWith('http');
  return (
    <a
      {...props}
      {...(external && { target: '_blank', rel: 'noopener noreferrer' })}
      onClick={() => track(event, { clinic })}
    />
  );
}
