'use client';

import { useEffect, useState } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import { useAuthStore } from '@/store/auth';

/** Sends visitors without an account to the sign-in page. The API checks access again. */
export default function SignedIn({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const signedIn = useAuthStore((state) => state.isAuthenticated);
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  useEffect(() => {
    if (mounted && !signedIn) router.replace(`/login?next=${encodeURIComponent(path + window.location.search)}`);
  }, [mounted, signedIn, router, path]);
  return mounted && signedIn ? <>{children}</> : <p className="container-page py-20 text-gray-600">Loading</p>;
}
