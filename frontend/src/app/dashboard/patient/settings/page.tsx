'use client';

import { useEffect, useState } from 'react';
import toast from 'react-hot-toast';
import Field, { FormError } from '@/components/forms/Field';
import { authAPI, errorMessage, fieldErrors } from '@/lib/api';
import { useAuthStore } from '@/store/auth';

function useForm(send: (form: Record<string, string>) => Promise<unknown>, done: string) {
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [problem, setProblem] = useState('');
  const [busy, setBusy] = useState(false);
  const onSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const element = event.currentTarget;
    setBusy(true); setErrors({}); setProblem('');
    try {
      await send(Object.fromEntries(new FormData(element)) as Record<string, string>);
      toast.success(done);
      element.querySelectorAll<HTMLInputElement>('input[type=password]').forEach((input) => { input.value = ''; });
    } catch (error) { setErrors(fieldErrors(error)); setProblem(errorMessage(error)); }
    setBusy(false);
  };
  return { errors, problem, busy, onSubmit };
}

export default function SettingsPage() {
  const user = useAuthStore((state) => state.user);
  const updateProfile = useAuthStore((state) => state.updateProfile);
  // Sign-ins from before this version kept no phone or separate names, so read the account first.
  const [loaded, setLoaded] = useState<'no' | 'yes' | 'failed'>('no');
  useEffect(() => {
    authAPI.getProfile().then(({ data }) => { updateProfile(data.data); setLoaded('yes'); }, () => setLoaded('failed'));
  }, [updateProfile]);
  const profile = useForm(async (form) => {
    const { data } = await authAPI.updateProfile({ first_name: form.first_name, last_name: form.last_name, phone: form.phone });
    updateProfile(data.data);
  }, 'Details saved');
  const password = useForm((form) => authAPI.changePassword({ old_password: form.old_password, new_password: form.new_password, confirm_password: form.confirm_password }), 'Password changed');
  if (loaded === 'no') return <p className="text-gray-600">Loading</p>;
  if (loaded === 'failed') return <FormError>Your details did not load. Please refresh the page.</FormError>;
  return (
    <div className="max-w-2xl">
      <h1 className="section-heading">Settings</h1>
      <form onSubmit={profile.onSubmit} className="card space-y-5 p-6">
        <h2 className="text-xl font-semibold">Your details</h2>
        <p className="text-sm text-gray-600">You sign in with {user?.email}.</p>
        <div className="grid gap-5 sm:grid-cols-2">
          <Field label="First name" name="first_name" required defaultValue={user?.first_name} error={profile.errors.first_name} autoComplete="given-name" />
          <Field label="Last name" name="last_name" required defaultValue={user?.last_name} error={profile.errors.last_name} autoComplete="family-name" />
        </div>
        <Field label="Phone" name="phone" type="tel" defaultValue={user?.phone} error={profile.errors.phone} autoComplete="tel" />
        <FormError>{profile.problem}</FormError>
        <button className="btn-primary" disabled={profile.busy}>Save details</button>
      </form>
      <form onSubmit={password.onSubmit} className="card mt-8 space-y-5 p-6">
        <h2 className="text-xl font-semibold">Change password</h2>
        <Field label="Current password" name="old_password" type="password" required autoComplete="current-password" error={password.errors.old_password} />
        <Field label="New password" name="new_password" type="password" required minLength={8} autoComplete="new-password" error={password.errors.new_password} />
        <Field label="New password again" name="confirm_password" type="password" required autoComplete="new-password" error={password.errors.confirm_password} />
        <FormError>{password.problem}</FormError>
        <button className="btn-primary" disabled={password.busy}>Change password</button>
      </form>
    </div>
  );
}
