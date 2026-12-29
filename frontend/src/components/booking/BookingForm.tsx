'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useMutation, useQuery } from '@tanstack/react-query';
import SignedIn from '@/components/dashboard/SignedIn';
import { FormError } from '@/components/forms/Field';
import { appointmentsAPI, errorMessage } from '@/lib/api';
import { clock, day, priceText } from '@/lib/format';
import type { ClinicDetail } from '@/types/directory';

type Props = { clinic: Pick<ClinicDetail, 'id' | 'name' | 'slug' | 'services' | 'dentists'> };
interface Slot { id: string; start_time: string }

function Form({ clinic }: Props) {
  const [service, setService] = useState('');
  const [dentist, setDentist] = useState(clinic.dentists.length === 1 ? clinic.dentists[0].id : '');
  const [date, setDate] = useState('');
  const [time, setTime] = useState('');
  const [notes, setNotes] = useState('');
  const [today, setToday] = useState('');
  useEffect(() => setToday(new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Kathmandu' })), []);

  const slots = useQuery<Slot[]>({
    queryKey: ['slots', dentist, date], enabled: Boolean(dentist && date), staleTime: 0,
    queryFn: () => appointmentsAPI.slots(dentist, date).then((r) => r.data.data),
  });
  const book = useMutation({
    mutationFn: () => appointmentsAPI.create({ clinic: clinic.id, dentist, service: service || null, appointment_date: date, appointment_time: time, notes }).then((r) => r.data.data),
    onError: () => { setTime(''); slots.refetch(); },
  });

  if (book.isSuccess) {
    return (
      <section className="card p-6 md:p-8" role="status">
        <h2 className="text-2xl font-bold">{clinic.name} has your request</h2>
        <p className="mt-3 text-gray-700">You asked for {day(date)} at {clock(time)}. <strong>It is not confirmed yet.</strong> The clinic will confirm it or suggest another time.</p>
        <Link className="btn-primary mt-6 !px-5 !py-2.5 text-sm" href="/dashboard/patient/appointments">See my appointments</Link>
      </section>
    );
  }
  return (
    <form className="card space-y-6 p-6 md:p-8" onSubmit={(event) => { event.preventDefault(); book.mutate(); }}>
      {clinic.services.length > 0 && (
        <div>
          <label className="field-label" htmlFor="service">Treatment</label>
          <select id="service" className="input-field" value={service} onChange={(event) => setService(event.target.value)}>
            <option value="">Not sure yet</option>
            {clinic.services.map((item) => {
              const price = priceText({ ...item, price_type: 'range', currency: 'NPR', unit: '' });
              return <option key={item.id} value={item.id}>{item.name}{price && ` (${price})`}</option>;
            })}
          </select>
        </div>
      )}
      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label className="field-label" htmlFor="dentist">Dentist</label>
          <select id="dentist" required className="input-field" value={dentist} onChange={(event) => { setDentist(event.target.value); setTime(''); }}>
            <option value="">Choose</option>{clinic.dentists.map((item) => <option key={item.id} value={item.id}>{item.full_name}</option>)}
          </select>
        </div>
        <div>
          <label className="field-label" htmlFor="date">Date</label>
          <input id="date" type="date" required min={today} className="input-field" value={date} onChange={(event) => { setDate(event.target.value); setTime(''); }} />
        </div>
      </div>
      {dentist && date && (
        <fieldset>
          <legend className="field-label">Free times</legend>
          {slots.isFetching ? <p className="text-sm text-gray-600">Looking for free times</p>
            : slots.error ? <FormError>{errorMessage(slots.error)}</FormError>
              : slots.data?.length ? (
                <div className="flex flex-wrap gap-2">
                  {slots.data.map((slot) => (
                    <label key={slot.id} className="cursor-pointer">
                      <input type="radio" name="time" required className="peer sr-only" checked={time === slot.start_time} onChange={() => setTime(slot.start_time)} />
                      <span className="chip peer-checked:!bg-primary-700 peer-checked:!text-white peer-focus-visible:ring-2 peer-focus-visible:ring-primary-700">{clock(slot.start_time)}</span>
                    </label>
                  ))}
                </div>
              ) : <p className="text-sm text-gray-700">No free times that day. Try another date, or <Link className="text-link" href={`/request-appointment?clinic=${clinic.slug}`}>send a request</Link>.</p>}
        </fieldset>
      )}
      <div>
        <label className="field-label" htmlFor="notes">Message <span className="font-normal text-gray-600">(optional)</span></label>
        <textarea id="notes" rows={3} maxLength={500} className="input-field" value={notes} onChange={(event) => setNotes(event.target.value)} />
      </div>
      <FormError>{book.error ? errorMessage(book.error) : undefined}</FormError>
      <button className="btn-primary w-full" disabled={!time || book.isPending}>Ask for this time</button>
      <p className="text-center text-sm text-gray-600">Your appointment is only fixed once the clinic confirms it.</p>
    </form>
  );
}

export default function BookingForm(props: Props) {
  return <SignedIn><Form {...props} /></SignedIn>;
}
