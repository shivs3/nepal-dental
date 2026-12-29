'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { Loader2 } from 'lucide-react';
import type { AxiosError } from 'axios';
import Field, { FormError, Honeypot } from './Field';
import { directoryAPI, errorMessage, fieldErrors } from '@/lib/api';
import { track } from '@/lib/analytics';
import { DAYS } from '@/lib/format';
import { useAuthStore } from '@/store/auth';
import type { DayHours, Named, Suggestion } from '@/types/directory';

export type Kind = 'new' | 'claim' | 'update' | 'removal';

const PROVINCES = ['Koshi', 'Madhesh', 'Bagmati', 'Gandaki', 'Lumbini', 'Karnali', 'Sudurpashchim'];
const TEXT = ['name', 'name_ne', 'description', 'address', 'city', 'area', 'municipality', 'ward', 'province', 'phone', 'phone_alt',
  'whatsapp', 'email', 'website', 'facebook_url', 'instagram_url', 'booking_url', 'registration_number'];
const FLAGS: [string, string][] = [
  ['is_emergency_available', 'Sees dental emergencies'], ['parking_available', 'Has parking'],
  ['accepts_insurance', 'Accepts insurance'], ['accepts_online_requests', 'Wants appointment requests through NepalDental'],
];
const withScheme = (value: string) => (value && !/^https?:\/\//i.test(value) ? `https://${value}` : value);

function ClinicPicker({ onPick }: { onPick: (clinic: Named) => void }) {
  const [text, setText] = useState('');
  const [found, setFound] = useState<Suggestion[] | null>(null);
  useEffect(() => {
    if (text.trim().length < 2) { setFound(null); return; }
    const control = new AbortController();
    const timer = setTimeout(() => directoryAPI.autocomplete(text.trim(), control.signal)
      .then(({ data }) => setFound(data.data.filter((item) => item.type === 'clinic')))
      .catch(() => undefined), 250);
    return () => { clearTimeout(timer); control.abort(); };
  }, [text]);
  return (
    <div className="card p-6">
      <Field label="Which clinic?" name="find" required value={text} onChange={(event) => setText(event.target.value)} placeholder="Type the clinic’s name" autoComplete="off" />
      <ul className="mt-3 divide-y divide-gray-100" aria-live="polite">
        {found?.map((item) => (
          <li key={item.value}><button type="button" className="w-full py-3 text-left text-gray-900 hover:text-primary-700" onClick={() => onPick({ name: item.label, slug: item.value })}>{item.label}</button></li>
        ))}
        {found?.length === 0 && <li className="py-3 text-sm text-gray-600">No listed clinic has that name. <Link className="text-link" href="/for-clinics/register?kind=new">Add it</Link></li>}
      </ul>
    </div>
  );
}

export default function ClinicForm({ kind, initial, treatments }: { kind: Kind; initial: Named | null; treatments: Named[] }) {
  const [clinic, setClinic] = useState(initial);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [problem, setProblem] = useState('');
  const [sending, setSending] = useState(false);
  const [done, setDone] = useState(false);
  const [mounted, setMounted] = useState(false);
  const user = useAuthStore((state) => state.user);
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => setMounted(true), []);
  useEffect(() => { if (done) heading.current?.focus(); }, [done]);

  if (kind !== 'new' && !clinic) return <ClinicPicker onPick={setClinic} />;

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (key: string) => String(form.get(key) ?? '').trim();
    const details: Record<string, unknown> = {};
    TEXT.forEach((key) => { if (text(key)) details[key] = /website|_url$/.test(key) ? withScheme(text(key)) : text(key); });
    if (text('established_year')) details.established_year = Number(text('established_year'));
    const hours: Record<string, DayHours> = {};
    DAYS.forEach(({ key }) => {
      if (form.get(`${key}_closed`)) hours[key] = { is_closed: true };
      else if (text(`${key}_open`) && text(`${key}_close`)) hours[key] = { open: text(`${key}_open`), close: text(`${key}_close`), is_closed: false };
    });
    if (Object.keys(hours).length) details.opening_hours = hours;
    // Only ticked boxes are sent: an empty box may mean "not answered".
    FLAGS.forEach(([key]) => { if (form.get(key)) details[key] = true; });
    const picked = form.getAll('treatments');
    if (picked.length) details.treatments = picked;

    setSending(true); setErrors({}); setProblem('');
    try {
      await directoryAPI.submit({
        kind, clinic: clinic?.slug ?? null, contact_name: text('contact_name'), contact_role: text('contact_role'),
        contact_phone: text('contact_phone'), contact_email: text('contact_email'), message: text('message'),
        company_fax: text('company_fax'), details,
      });
      track('clinic_submission_sent', { kind });
      setDone(true);
    } catch (error) {
      const nested = (error as AxiosError<{ errors?: { details?: unknown } }>).response?.data?.errors?.details;
      setErrors({ ...fieldErrors(error), ...(nested ? fieldErrors({ response: { data: { errors: nested } } }) : {}) });
      setProblem(errorMessage(error));
    } finally {
      setSending(false);
    }
  };

  if (done) {
    return (
      <section className="card p-6 md:p-8">
        <h2 ref={heading} tabIndex={-1} className="text-2xl font-bold outline-none">We have it</h2>
        <p className="mt-3 text-gray-700">Someone will check what you sent. Nothing changes on the site until then. We may call or write to confirm.</p>
        <p className="mt-5"><Link className="text-link" href={clinic ? `/clinics/${clinic.slug}` : '/'}>{clinic ? `Back to ${clinic.name}` : 'Go to the homepage'}</Link></p>
      </section>
    );
  }

  const isNew = kind === 'new';
  const owner = mounted && user?.role === 'clinic_owner';
  const input = (name: string, title: string, props: Partial<React.ComponentProps<typeof Field>> = {}) =>
    <Field name={name} label={title} error={errors[name]} {...props} />;

  return (
    <form onSubmit={submit} className="card relative space-y-8 p-6 md:p-8">
      <Honeypot />
      {clinic && (
        <p className="rounded-xl bg-gray-50 p-4 text-gray-800">About <strong>{clinic.name}</strong>.{' '}
          <button type="button" className="text-link" onClick={() => setClinic(null)}>Choose another</button></p>
      )}
      {mounted && !owner && (isNew || kind === 'claim') && (
        <p className="rounded-xl bg-primary-50 p-4 text-sm text-gray-800">
          To manage this clinic’s requests on NepalDental, <Link className="text-link" href="/register?role=clinic_owner">create a clinic account</Link> or{' '}
          <Link className="text-link" href={`/login?next=${encodeURIComponent(`/for-clinics/register?kind=${kind}${clinic ? `&clinic=${clinic.slug}` : ''}`)}`}>sign in</Link> before you send this.
        </p>
      )}

      <fieldset className="space-y-5">
        <legend className="mb-3 text-lg font-semibold">About you</legend>
        <div className="grid gap-5 sm:grid-cols-2">
          {input('contact_name', 'Your name', { required: true, autoComplete: 'name' })}
          {input('contact_role', 'Your role at the clinic', { placeholder: 'Owner, dentist, manager' })}
          {input('contact_phone', 'Your phone', { required: true, type: 'tel', autoComplete: 'tel' })}
          {input('contact_email', 'Your email', { type: 'email', autoComplete: 'email' })}
        </div>
        <p className="text-sm text-gray-600">Used only to check this with you. It is not published.</p>
      </fieldset>

      {(isNew || kind === 'update') && (
        <>
          <fieldset className="space-y-5">
            <legend className="mb-3 text-lg font-semibold">{isNew ? 'The clinic' : 'What should change'}</legend>
            {!isNew && <p className="text-sm text-gray-600">Fill in only what is wrong or missing.</p>}
            <div className="grid gap-5 sm:grid-cols-2">
              {input('name', 'Clinic name', { required: isNew })}
              {input('name_ne', 'Name in Nepali')}
              {input('address', 'Street address')}
              {input('area', 'Area or neighbourhood', { placeholder: 'Baneshwor' })}
              {input('city', 'City', { required: isNew })}
              <Field as="select" name="province" label="Province" error={errors.province}>
                <option value="">Choose</option>{PROVINCES.map((name) => <option key={name} value={name.toLowerCase()}>{name}</option>)}
              </Field>
              {input('phone', 'Clinic phone', { required: isNew, type: 'tel' })}
              {input('whatsapp', 'WhatsApp number', { type: 'tel', hint: 'Only if the clinic answers patients there' })}
              {input('email', 'Clinic email', { type: 'email' })}
              {input('website', 'Website')}
              {input('facebook_url', 'Facebook page')}
              {input('booking_url', 'Your own booking page')}
              {input('established_year', 'Year opened', { type: 'number', min: 1900, max: new Date().getFullYear() })}
              {input('registration_number', 'Registration number')}
            </div>
            <Field as="textarea" rows={4} name="description" label="About the clinic" error={errors.description} />
          </fieldset>
          <fieldset>
            <legend className="mb-3 text-lg font-semibold">Opening hours</legend>
            <div className="space-y-3">
              {DAYS.map(({ key, name }) => (
                <div key={key} className="flex flex-wrap items-center gap-3 text-sm">
                  <span className="w-24 text-gray-800">{name}</span>
                  <input type="time" name={`${key}_open`} aria-label={`${name} opens`} className="input-field !w-32 !py-2" />
                  <span className="text-gray-600">to</span>
                  <input type="time" name={`${key}_close`} aria-label={`${name} closes`} className="input-field !w-32 !py-2" />
                  <label className="flex items-center gap-2 text-gray-700"><input type="checkbox" name={`${key}_closed`} className="h-4 w-4 accent-primary-700" /> Closed</label>
                </div>
              ))}
            </div>
            {errors.opening_hours && <p className="mt-2 text-sm text-red-700">{errors.opening_hours}</p>}
          </fieldset>
          {treatments.length > 0 && (
            <fieldset>
              <legend className="mb-3 text-lg font-semibold">Treatments the clinic offers</legend>
              <div className="grid gap-2 sm:grid-cols-2">
                {treatments.map((item) => <label key={item.slug} className="flex items-center gap-2 text-sm text-gray-700"><input type="checkbox" name="treatments" value={item.slug} className="h-4 w-4 accent-primary-700" /> {item.name}</label>)}
              </div>
            </fieldset>
          )}
          <fieldset>
            <legend className="mb-3 text-lg font-semibold">Other details</legend>
            <div className="grid gap-2 sm:grid-cols-2">
              {FLAGS.map(([key, title]) => <label key={key} className="flex items-center gap-2 text-sm text-gray-700"><input type="checkbox" name={key} className="h-4 w-4 accent-primary-700" /> {title}</label>)}
            </div>
          </fieldset>
        </>
      )}

      <Field as="textarea" rows={4} name="message" maxLength={2000} error={errors.message} required={kind === 'removal'}
        label={{ new: 'Prices or anything else', claim: 'How can we confirm you work there?', update: 'Prices, corrections or anything else', removal: 'Why should it be removed?' }[kind]} />
      <p className="text-sm text-gray-600">We keep what you send so that we can check it. See the <Link href="/privacy" className="text-link">privacy policy</Link>.</p>
      <FormError>{problem}</FormError>
      <button type="submit" disabled={sending} className="btn-primary w-full">{sending && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />} Send for checking</button>
    </form>
  );
}
