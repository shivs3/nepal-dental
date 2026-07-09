'use client';
import { Suspense, useState } from 'react';
import { useSearchParams, useRouter } from 'next/navigation';
import { useQuery, useMutation } from '@tanstack/react-query';
import { motion, AnimatePresence } from 'framer-motion';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Check, ChevronRight, Calendar, Clock, CreditCard, Loader2, Stethoscope } from 'lucide-react';
import toast from 'react-hot-toast';
import { api } from '@/lib/api';
import { formatCurrency, formatDate } from '@/lib/utils';

const noteSchema = z.object({
  notes: z.string().max(500).optional(),
  chief_complaint: z.string().min(5, 'Please describe your main concern'),
});
type NoteForm = z.infer<typeof noteSchema>;

const STEPS = ['Choose Service', 'Pick Date & Time', 'Confirm & Pay'];

function StepIndicator({ current }: { current: number }) {
  return (
    <div className="flex items-center gap-0 mb-10">
      {STEPS.map((step, i) => (
        <div key={step} className="flex items-center flex-1 last:flex-none">
          <div className="flex flex-col items-center">
            <div className={`w-9 h-9 rounded-full flex items-center justify-center text-sm font-bold transition-all ${
              i < current ? 'bg-primary text-white' :
              i === current ? 'bg-primary text-white ring-4 ring-primary/20' :
              'bg-gray-100 text-gray-400'
            }`}>
              {i < current ? <Check className="w-4 h-4" /> : i + 1}
            </div>
            <span className={`text-xs mt-1.5 font-medium hidden sm:block ${i === current ? 'text-primary' : i < current ? 'text-gray-500' : 'text-gray-400'}`}>
              {step}
            </span>
          </div>
          {i < STEPS.length - 1 && (
            <div className={`flex-1 h-0.5 mx-2 mb-5 sm:mb-0 transition-colors ${i < current ? 'bg-primary' : 'bg-gray-200'}`} />
          )}
        </div>
      ))}
    </div>
  );
}

function BookingContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const clinicId = searchParams.get('clinic');
  const [step, setStep] = useState(0);
  const [selectedService, setSelectedService] = useState<any>(null);
  const [selectedDentist, setSelectedDentist] = useState<any>(null);
  const [selectedDate, setSelectedDate] = useState('');
  const [selectedSlot, setSelectedSlot] = useState<any>(null);
  const [selectedPayment, setSelectedPayment] = useState('khalti');

  const { register, handleSubmit, formState: { errors } } = useForm<NoteForm>({
    resolver: zodResolver(noteSchema),
  });

  const { data: clinic } = useQuery({
    queryKey: ['clinic-for-booking', clinicId],
    queryFn: () => api.clinics.get(clinicId!).then(r => r.data.data),
    enabled: !!clinicId,
  });

  const { data: slotsData, isFetching: loadingSlots } = useQuery({
    queryKey: ['slots', selectedDentist?.id, selectedDate],
    queryFn: () => api.appointments.getSlots(selectedDentist.id, selectedDate).then(r => r.data.data),
    enabled: !!selectedDentist && !!selectedDate,
  });

  const bookMutation = useMutation({
    mutationFn: (formData: NoteForm) => api.appointments.create({
      clinic: clinicId,
      dentist: selectedDentist.id,
      service: selectedService?.id,
      appointment_date: selectedDate,
      appointment_time: selectedSlot.start_time,
      notes: formData.notes,
      chief_complaint: formData.chief_complaint,
    }),
    onSuccess: (res) => {
      const appt = res.data.data;
      toast.success('Appointment booked! Ref: ' + appt.booking_reference);
      router.push('/dashboard/patient');
    },
    onError: (err: any) => {
      toast.error(err?.response?.data?.message || 'Booking failed. Please try again.');
    },
  });

  const today = new Date().toISOString().split('T')[0];

  return (
    <div className="min-h-screen bg-background pt-8 pb-20">
      <div className="max-w-2xl mx-auto px-4">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Book Appointment</h1>
          {clinic && <p className="text-gray-600 mt-1">at <span className="font-semibold text-primary">{clinic.name}</span></p>}
        </div>

        <StepIndicator current={step} />

        <AnimatePresence mode="wait">
          {/* STEP 0 — Service + Dentist */}
          {step === 0 && (
            <motion.div key="step0" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
              <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-6 space-y-6">
                {/* Services */}
                <div>
                  <h2 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                    <span className="w-7 h-7 bg-primary/10 text-primary rounded-lg flex items-center justify-center text-sm font-bold">1</span>
                    Select Service
                  </h2>
                  <div className="space-y-2">
                    {clinic?.services?.length ? clinic.services.map((service: any) => (
                      <button
                        key={service.id}
                        onClick={() => setSelectedService(service)}
                        className={`w-full flex items-center justify-between p-4 rounded-xl border-2 text-left transition-all ${
                          selectedService?.id === service.id
                            ? 'border-primary bg-primary/5'
                            : 'border-gray-200 hover:border-gray-300'
                        }`}
                      >
                        <div>
                          <p className={`font-medium ${selectedService?.id === service.id ? 'text-primary' : 'text-gray-900'}`}>
                            {service.name}
                          </p>
                          {service.duration_minutes && (
                            <p className="text-xs text-gray-500 mt-0.5">{service.duration_minutes} min</p>
                          )}
                        </div>
                        <div className="text-right">
                          <p className="font-semibold text-primary">
                            {service.price_min ? formatCurrency(service.price_min) : 'Consult'}
                          </p>
                          {selectedService?.id === service.id && (
                            <Check className="w-4 h-4 text-primary ml-auto mt-1" />
                          )}
                        </div>
                      </button>
                    )) : (
                      <p className="text-gray-500 text-sm">No specific services listed — book for general consultation.</p>
                    )}
                  </div>
                </div>

                {/* Dentists */}
                <div>
                  <h2 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                    <span className="w-7 h-7 bg-primary/10 text-primary rounded-lg flex items-center justify-center text-sm font-bold">2</span>
                    Select Dentist
                  </h2>
                  <div className="space-y-2">
                    {clinic?.dentists?.length ? clinic.dentists.map((dentist: any) => (
                      <button
                        key={dentist.id}
                        onClick={() => setSelectedDentist(dentist)}
                        className={`w-full flex items-center gap-4 p-4 rounded-xl border-2 text-left transition-all ${
                          selectedDentist?.id === dentist.id ? 'border-primary bg-primary/5' : 'border-gray-200 hover:border-gray-300'
                        }`}
                      >
                        <div className="w-12 h-12 bg-primary/10 rounded-xl flex items-center justify-center flex-shrink-0">
                          <Stethoscope className="w-5 h-5 text-primary" />
                        </div>
                        <div className="flex-1">
                          <p className={`font-medium ${selectedDentist?.id === dentist.id ? 'text-primary' : 'text-gray-900'}`}>
                            Dr. {dentist.full_name}
                          </p>
                          <p className="text-xs text-gray-500">{dentist.specializations?.join(', ')}</p>
                        </div>
                        {selectedDentist?.id === dentist.id && <Check className="w-5 h-5 text-primary flex-shrink-0" />}
                      </button>
                    )) : (
                      <p className="text-gray-500 text-sm">No specific dentist — any available dentist will be assigned.</p>
                    )}
                  </div>
                </div>

                <button
                  onClick={() => setStep(1)}
                  disabled={!selectedDentist && clinic?.dentists?.length > 0}
                  className="w-full bg-primary text-white font-semibold py-3.5 rounded-xl hover:bg-primary/90 disabled:opacity-40 transition-colors flex items-center justify-center gap-2"
                >
                  Continue <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </motion.div>
          )}

          {/* STEP 1 — Date + Time */}
          {step === 1 && (
            <motion.div key="step1" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
              <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-6 space-y-6">
                <div>
                  <h2 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                    <Calendar className="w-5 h-5 text-primary" /> Select Date
                  </h2>
                  <input
                    type="date"
                    min={today}
                    value={selectedDate}
                    onChange={e => { setSelectedDate(e.target.value); setSelectedSlot(null); }}
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary text-gray-900"
                  />
                </div>

                {selectedDate && (
                  <div>
                    <h2 className="font-bold text-gray-900 mb-4 flex items-center gap-2">
                      <Clock className="w-5 h-5 text-primary" /> Select Time Slot
                    </h2>
                    {loadingSlots ? (
                      <div className="grid grid-cols-4 gap-2">
                        {Array.from({ length: 8 }).map((_, i) => (
                          <div key={i} className="h-10 bg-gray-100 rounded-lg animate-pulse" />
                        ))}
                      </div>
                    ) : slotsData?.length ? (
                      <div className="grid grid-cols-4 gap-2">
                        {slotsData.map((slot: any) => (
                          <button
                            key={slot.start_time}
                            onClick={() => setSelectedSlot(slot)}
                            disabled={slot.is_booked}
                            className={`py-2.5 text-sm font-medium rounded-lg border transition-all ${
                              selectedSlot?.start_time === slot.start_time
                                ? 'bg-primary text-white border-primary'
                                : slot.is_booked
                                ? 'bg-gray-50 text-gray-300 border-gray-100 cursor-not-allowed'
                                : 'border-gray-200 text-gray-700 hover:border-primary hover:text-primary'
                            }`}
                          >
                            {slot.start_time}
                          </button>
                        ))}
                      </div>
                    ) : (
                      <p className="text-gray-500 text-sm">No slots available for this date. Try another day.</p>
                    )}
                  </div>
                )}

                <div className="flex gap-3">
                  <button onClick={() => setStep(0)} className="flex-1 py-3.5 border border-gray-200 text-gray-700 font-semibold rounded-xl hover:border-gray-300 transition-colors">
                    Back
                  </button>
                  <button
                    onClick={() => setStep(2)}
                    disabled={!selectedDate || !selectedSlot}
                    className="flex-1 bg-primary text-white font-semibold py-3.5 rounded-xl hover:bg-primary/90 disabled:opacity-40 transition-colors flex items-center justify-center gap-2"
                  >
                    Continue <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </motion.div>
          )}

          {/* STEP 2 — Confirm */}
          {step === 2 && (
            <motion.div key="step2" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
              <form onSubmit={handleSubmit(d => bookMutation.mutate(d))}>
                <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-6 space-y-5">
                  <h2 className="font-bold text-gray-900 text-lg">Confirm Appointment</h2>

                  {/* Summary */}
                  <div className="bg-primary/5 border border-primary/20 rounded-xl p-4 space-y-2 text-sm">
                    <div className="flex justify-between"><span className="text-gray-600">Clinic</span><span className="font-medium">{clinic?.name}</span></div>
                    {selectedService && <div className="flex justify-between"><span className="text-gray-600">Service</span><span className="font-medium">{selectedService.name}</span></div>}
                    {selectedDentist && <div className="flex justify-between"><span className="text-gray-600">Dentist</span><span className="font-medium">Dr. {selectedDentist.full_name}</span></div>}
                    <div className="flex justify-between"><span className="text-gray-600">Date</span><span className="font-medium">{formatDate(selectedDate)}</span></div>
                    <div className="flex justify-between"><span className="text-gray-600">Time</span><span className="font-medium">{selectedSlot?.start_time}</span></div>
                    {selectedService?.price_min && (
                      <div className="flex justify-between pt-2 border-t border-primary/20 font-semibold">
                        <span>Estimated Cost</span><span className="text-primary">{formatCurrency(selectedService.price_min)}</span>
                      </div>
                    )}
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1.5">Main Concern *</label>
                    <input {...register('chief_complaint')} placeholder="e.g. Toothache, routine checkup, broken tooth..."
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary/30 text-sm" />
                    {errors.chief_complaint && <p className="mt-1 text-xs text-red-500">{errors.chief_complaint.message}</p>}
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1.5">Additional Notes</label>
                    <textarea {...register('notes')} rows={2} placeholder="Any allergies, medications, or special requests..."
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary/30 text-sm resize-none" />
                  </div>

                  {/* Payment Method */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2 flex items-center gap-2">
                      <CreditCard className="w-4 h-4 text-primary" /> Payment Method
                    </label>
                    <div className="grid grid-cols-3 gap-2">
                      {[
                        { id: 'khalti', label: 'Khalti', emoji: '🟣' },
                        { id: 'esewa', label: 'eSewa', emoji: '🟢' },
                        { id: 'cash', label: 'At Clinic', emoji: '💵' },
                      ].map(pm => (
                        <button
                          key={pm.id}
                          type="button"
                          onClick={() => setSelectedPayment(pm.id)}
                          className={`flex flex-col items-center gap-1 p-3 rounded-xl border-2 transition-all ${
                            selectedPayment === pm.id ? 'border-primary bg-primary/5' : 'border-gray-200 hover:border-gray-300'
                          }`}
                        >
                          <span className="text-xl">{pm.emoji}</span>
                          <span className="text-xs font-semibold text-gray-700">{pm.label}</span>
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="flex gap-3 pt-2">
                    <button type="button" onClick={() => setStep(1)}
                      className="flex-1 py-3.5 border border-gray-200 text-gray-700 font-semibold rounded-xl hover:border-gray-300 transition-colors">
                      Back
                    </button>
                    <button
                      type="submit"
                      disabled={bookMutation.isPending}
                      className="flex-1 bg-primary text-white font-bold py-3.5 rounded-xl hover:bg-primary/90 disabled:opacity-60 transition-colors flex items-center justify-center gap-2 shadow-md shadow-primary/20"
                    >
                      {bookMutation.isPending && <Loader2 className="w-4 h-4 animate-spin" />}
                      Confirm Booking
                    </button>
                  </div>
                </div>
              </form>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

export default function BookingPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-background flex items-center justify-center"><div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin" /></div>}>
      <BookingContent />
    </Suspense>
  );
}
