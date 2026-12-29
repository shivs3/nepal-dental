'use client';

import { useEffect } from 'react';

export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  useEffect(() => { console.error(error); }, [error]);
  return (
    <div className="container-page">
      <div className="mx-auto max-w-xl py-16">
        <h1 className="text-3xl font-bold">This page did not load</h1>
        <p className="mt-3 text-gray-700">The problem is on our side. Try again in a moment. In an emergency, call 102 for an ambulance.</p>
        <button type="button" onClick={reset} className="btn-primary mt-6 !px-5 !py-2.5 text-sm">Try again</button>
      </div>
    </div>
  );
}
