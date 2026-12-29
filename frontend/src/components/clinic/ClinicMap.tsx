'use client';

import dynamic from 'next/dynamic';

/** The map library needs a browser, and loads only on pages that show a map. */
const ClinicMap = dynamic(() => import('./LeafletMap'), {
  ssr: false,
  loading: () => <div className="h-full w-full animate-pulse rounded-2xl bg-gray-100" />,
});

export default ClinicMap;
