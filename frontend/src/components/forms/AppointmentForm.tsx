'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { Copy, ExternalLink, Loader2, Mail, MessageCircle, Phone } from 'lucide-react';
import Field, { FormError, Honeypot } from './Field';
import { directoryAPI, errorMessage, fieldErrors } from '@/lib/api';
import { track, type TrackEvent } from '@/lib/analytics';
import type { ContactChannel, Named } from '@/types/directory';

interface Sent {
  reference: string; clinic: Named; message_text: string; channels: ContactChannel[]; clinic_sees_request: boolean;
}

const CHANNELS: Record<ContactChannel['type'], { icon: typeof Mail; event: TrackEvent }> = {
  whatsapp: { icon: MessageCircle, event: 'whatsapp_click' },
  email: { icon: Mail, event: 'email_click' },
  phone: { icon: Phone, event: 'phone_click' },
  booking_url: { icon: ExternalLink, event: 'booking_link_click' },
};

export default function AppointmentForm({ clinic, treatments, treatment }: {
  clinic: Named; treatments: Named[]; treatment: string;
}) {
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [problem, setProblem] = useState('');
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState<Sent | null>(null);
  const [copied, setCopied] = useState(false);
  const [today, setToday] = useState('');
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => setToday(new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kathmandu' })), []);
  useEffect(() => { if (sent) heading.current?.focus(); }, [sent]);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (key: string) => String(form.get(key) ?? '').trim();
    setSending(true); setErrors({}); setProblem('');
    try {
      const { data } = await directoryAPI.requestAppointment({
        clinic: clinic.slug,
        treatment: text('treatment') || null,
        service_text: text('service_text'),
        name: text('name'), phone: text('phone'), email: text('email'),
        preferred_date: text('preferred_date') || null, preferred_time: text('preferred_time'),
        message: text('message'), consent: form.get('consent') === 'on', company_fax: text('company_fax'),
      });
      setSent(data.data);
      track('appointment_request_submitted', { clinic: clinic.slug, treatment: text('treatment') || undefined });
    } catch (error) {
      setErrors(fieldErrors(error));
      setProblem(errorMessage(error));
    } finally {
      setSending(false);
    }
  };

  if (sent) {
    const direct = sent.channels.filter((channel) => channel.type !== 'phone' || sent.channels.length === 1);
    return (
      <section className="card p-6 md:p-8">
        <h2 ref={heading} tabIndex={-1} className="text-2xl font-bold outline-none">
          {sent.channels.length > 0 ? `Now send it to ${sent.clinic.name}` : 'Your request is saved'}
        </h2>
        <p className="mt-2 text-gray-700">
          Your reference is <strong>{sent.reference}</strong>. <strong>This is not a confirmed appointment.</strong> The clinic has to confirm a time with you.
        </p>
        <p className="mt-2 text-gray-700">
          {sent.clinic_sees_request
            ? 'The clinic can see this request in its NepalDental account. Sending the message below usually gets a faster answer.'
            : 'The clinic cannot see this request yet. Send it the message below so that it reaches the clinic.'}
        </p>
        {sent.channels.length > 0 ? (
          <div className="mt-5 flex flex-wrap gap-3">
            {direct.map((channel, index) => {
              const { icon: Icon, event } = CHANNELS[channel.type];
              return (
                <a key={channel.type} href={channel.url} className={`${index === 0 ? 'btn-primary' : 'btn-secondary'} !px-5 !py-2.5 text-sm`}
                  {...(channel.url.startsWith('http') && { target: '_blank', rel: 'noopener noreferrer' })}
                  onClick={() => track(event, { clinic: sent.clinic.slug })}>
                  <Icon className="h-4 w-4" aria-hidden /> {channel.label}
                </a>
              );
            })}
          </div>
        ) : <p className="mt-4 rounded-xl bg-amber-50 p-4 text-sm text-gray-800">We have no contact details for this clinic, so you would need to visit it or choose another.</p>}
        <h3 className="mt-6 font-semibold">Your message</h3>
        <p className="text-sm text-gray-600">WhatsApp and email open with this text. Read it, change it if you like, then press send yourself.</p>
        <pre className="mt-2 whitespace-pre-wrap rounded-xl bg-gray-50 p-4 font-sans text-sm text-gray-800">{sent.message_text}</pre>
        <button type="button" className="btn-ghost mt-2 text-sm" onClick={async () => {
          try { await navigator.clipboard.writeText(sent.message_text); setCopied(true); } catch { setCopied(false); }
        }}><Copy className="h-4 w-4" /> <span role="status">{copied ? 'Copied' : 'Copy message'}</span></button>
        <p className="mt-6 text-sm"><Link className="text-link" href={`/clinics/${sent.clinic.slug}`}>Back to {sent.clinic.name}</Link></p>
      </section>
    );
  }

  return (
    <form onSubmit={submit} className="card relative space-y-5 p-6 md:p-8">
      <Honeypot />
      <div className="grid gap-5 sm:grid-cols-2">
        <Field label="Your name" name="name" required minLength={2} maxLength={120} autoComplete="name" error={errors.name} />
        <Field label="Phone number" name="phone" type="tel" required autoComplete="tel" maxLength={25} error={errors.phone} hint="So the clinic can reach you" />
      </div>
      <Field label="Email" name="email" type="email" autoComplete="email" error={errors.email} />
      <div className="grid gap-5 sm:grid-cols-2">
        <Field label="Treatment" name="treatment" as="select" defaultValue={treatment} error={errors.treatment}>
          <option value="">Not sure, or something else</option>
          {treatments.map((item) => <option key={item.slug} value={item.slug}>{item.name}</option>)}
        </Field>
        <Field label="Something else" name="service_text" maxLength={150} error={errors.service_text} />
        <Field label="Preferred date" name="preferred_date" type="date" min={today} error={errors.preferred_date} />
        <Field label="Preferred time" name="preferred_time" type="time" error={errors.preferred_time} />
      </div>
      <Field label="Message" name="message" as="textarea" rows={3} maxLength={1000} error={errors.message} hint="Please do not include detailed medical records here." />
      <div>
        <label className="flex items-start gap-3 text-sm text-gray-700">
          <input type="checkbox" name="consent" required className="mt-1 h-4 w-4 accent-primary-700" />
          <span>I agree that NepalDental stores these details to handle my request and shows them to this clinic. See the <Link className="text-link" href="/privacy" target="_blank">privacy policy</Link>.</span>
        </label>
        {errors.consent && <p className="mt-1 text-sm text-red-700">{errors.consent}</p>}
      </div>
      <FormError>{problem}</FormError>
      <button type="submit" disabled={sending} className="btn-primary w-full">
        {sending && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />} Save and prepare my message
      </button>
      <p className="text-center text-sm text-gray-600">This is a request. Your appointment is only fixed once the clinic confirms it.</p>
    </form>
  );
}
