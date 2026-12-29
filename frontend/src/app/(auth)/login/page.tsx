'use client';

import { Suspense, useState } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { Loader2 } from 'lucide-react';
import AuthCard from '@/components/forms/AuthCard';
import Field, { FormError } from '@/components/forms/Field';
import { useAuthStore } from '@/store/auth';

/** Only addresses on this site are followed after signing in. */
function safeNext(value: string | null) {
  if (!value) return null;
  try {
    const url = new URL(value, window.location.origin);
    return url.origin === window.location.origin ? url.pathname + url.search : null;
  } catch { return null; }
}

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const login = useAuthStore((state) => state.login);
  const [problem, setProblem] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true); setProblem('');
    try {
      await login(String(form.get('email')).trim(), String(form.get('password')));
      const owner = useAuthStore.getState().user?.role === 'clinic_owner';
      router.push(safeNext(params.get('next')) ?? (owner ? '/dashboard/clinic' : '/dashboard/patient'));
    } catch (error) {
      setProblem((error as Error).message);
      setBusy(false);
    }
  };

  return (
    <AuthCard title="Sign in" text={params.get('verified') ? 'Your email is confirmed. You can sign in now.' : undefined}>
      <form onSubmit={submit} className="space-y-5">
        <Field label="Email" name="email" type="email" required autoComplete="email" defaultValue={params.get('email') ?? ''} />
        <Field label="Password" name="password" type="password" required autoComplete="current-password" />
        <FormError>{problem}</FormError>
        <button className="btn-primary w-full" disabled={busy}>{busy && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />} Sign in</button>
      </form>
      <div className="mt-6 flex flex-wrap justify-between gap-3 text-sm">
        <Link className="text-link" href="/forgot-password">Forgot your password?</Link>
        <Link className="text-link" href="/register">Create an account</Link>
      </div>
    </AuthCard>
  );
}

export default function LoginPage() {
  return <Suspense fallback={null}><LoginForm /></Suspense>;
}
