'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import AuthCard from '@/components/forms/AuthCard';
import Field, { FormError } from '@/components/forms/Field';
import { authAPI, errorMessage, fieldErrors } from '@/lib/api';

export default function ForgotPasswordPage() {
  const router = useRouter();
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [problem, setProblem] = useState('');
  const [busy, setBusy] = useState(false);

  const run = async (work: () => Promise<unknown>, after: () => void) => {
    setBusy(true); setProblem(''); setErrors({});
    try { await work(); after(); } catch (error) { setErrors(fieldErrors(error)); setProblem(errorMessage(error)); }
    setBusy(false);
  };
  const reset = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>;
    if (form.new_password !== form.confirm_password) { setErrors({ confirm_password: 'The two passwords are different.' }); return; }
    run(() => authAPI.resetPassword({ email, otp_code: form.otp_code.trim(), new_password: form.new_password, confirm_password: form.confirm_password }),
      () => router.push(`/login?email=${encodeURIComponent(email)}`));
  };

  return sent ? (
    <AuthCard title="Choose a new password" text={`If ${email} has an account, we have sent it a six-digit code.`}>
      <form key="reset" onSubmit={reset} className="space-y-5">
        <Field label="Code from the email" name="otp_code" required inputMode="numeric" autoComplete="one-time-code" maxLength={6} error={errors.otp_code} />
        <Field label="New password" name="new_password" type="password" required minLength={8} autoComplete="new-password" error={errors.new_password} />
        <Field label="New password again" name="confirm_password" type="password" required autoComplete="new-password" error={errors.confirm_password} />
        <FormError>{problem}</FormError>
        <button className="btn-primary w-full" disabled={busy}>Save new password</button>
        <button type="button" className="text-link text-sm" onClick={() => setSent(false)}>Use another email</button>
      </form>
    </AuthCard>
  ) : (
    <AuthCard title="Forgot your password?" text="Enter your email and we will send you a code.">
      <form key="ask" onSubmit={(event) => { event.preventDefault(); run(() => authAPI.forgotPassword(email.trim()), () => setSent(true)); }} className="space-y-5">
        <Field label="Email" name="email" type="email" required autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} error={errors.email} />
        <FormError>{problem}</FormError>
        <button className="btn-primary w-full" disabled={busy}>Send the code</button>
      </form>
    </AuthCard>
  );
}
