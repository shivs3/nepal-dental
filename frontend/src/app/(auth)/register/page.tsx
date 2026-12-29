'use client';

import { Suspense, useState } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { Loader2 } from 'lucide-react';
import AuthCard from '@/components/forms/AuthCard';
import Field, { FormError } from '@/components/forms/Field';
import { authAPI, errorMessage, fieldErrors } from '@/lib/api';

const ROLES = [['patient', 'I am looking for a dentist'], ['clinic_owner', 'I manage a clinic'], ['dentist', 'I am a dentist']];

function RegisterForm() {
  const router = useRouter();
  const wanted = useSearchParams().get('role');
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [problem, setProblem] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
    setErrors({}); setProblem('');
    if (form.password !== form.confirm_password) { setErrors({ confirm_password: 'The two passwords are different.' }); return; }
    setBusy(true);
    try {
      await authAPI.register({
        email: form.email.trim(), password: form.password, confirm_password: form.confirm_password, role: form.role,
        first_name: form.first_name.trim(), last_name: form.last_name.trim(), phone: form.phone.trim(),
      });
      router.push(`/verify-otp?email=${encodeURIComponent(form.email.trim())}`);
    } catch (error) {
      setErrors(fieldErrors(error)); setProblem(errorMessage(error)); setBusy(false);
    }
  };

  return (
    <AuthCard title="Create an account" text="You do not need one to search or to request an appointment. An account lets you save clinics, and lets clinics see their requests.">
      <form onSubmit={submit} className="space-y-5">
        <fieldset className="space-y-2">
          <legend className="field-label">Which describes you?</legend>
          {ROLES.map(([value, text]) => (
            <label key={value} className="flex items-center gap-3 text-gray-800">
              <input type="radio" name="role" value={value} defaultChecked={value === (ROLES.some(([role]) => role === wanted) ? wanted : 'patient')} className="h-4 w-4 accent-primary-700" /> {text}
            </label>
          ))}
        </fieldset>
        <div className="grid gap-5 sm:grid-cols-2">
          <Field label="First name" name="first_name" required autoComplete="given-name" error={errors.first_name} />
          <Field label="Last name" name="last_name" required autoComplete="family-name" error={errors.last_name} />
        </div>
        <Field label="Email" name="email" type="email" required autoComplete="email" error={errors.email} hint="We send a code here to confirm it" />
        <Field label="Phone" name="phone" type="tel" required autoComplete="tel" error={errors.phone} />
        <Field label="Password" name="password" type="password" required minLength={8} autoComplete="new-password" error={errors.password} hint="At least 8 characters" />
        <Field label="Password again" name="confirm_password" type="password" required autoComplete="new-password" error={errors.confirm_password} />
        <FormError>{problem}</FormError>
        <button className="btn-primary w-full" disabled={busy}>{busy && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />} Create account</button>
        <p className="text-sm text-gray-600">By creating an account you accept the <Link className="text-link" href="/terms">terms</Link> and <Link className="text-link" href="/privacy">privacy policy</Link>.</p>
      </form>
      <p className="mt-6 text-sm">Already have one? <Link className="text-link" href="/login">Sign in</Link></p>
    </AuthCard>
  );
}

export default function RegisterPage() {
  return <Suspense fallback={null}><RegisterForm /></Suspense>;
}
