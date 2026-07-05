'use client';
import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import Link from 'next/link';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Zap, MapPin, Phone, Clock, AlertTriangle, Loader2, CheckCircle2 } from 'lucide-react';
import toast from 'react-hot-toast';
import { api } from '@/lib/api';

const schema = z.object({
  patient_name: z.string().min(2, 'Name required'),
  patient_phone: z.string().min(10, 'Valid phone required'),
  description: z.string().min(10, 'Please describe your emergency (10+ characters)'),
  location_text: z.string().min(3, 'Location required'),
  urgency_level: z.enum(['critical', 'high', 'medium']),
});
type FormData = z.infer<typeof schema>;

const URGENCY_OPTIONS = [
  { value: 'critical', label: '🚨 Critical — Severe pain / knocked-out tooth', color: 'border-red-400 bg-red-50 text-red-700' },
  { value: 'high', label: '🔶 High — Broken tooth / severe swelling', color: 'border-orange-400 bg-orange-50 text-orange-700' },
  { value: 'medium', label: '⚠ Moderate — Toothache / bleeding gums', color: 'border-yellow-400 bg-yellow-50 text-yellow-700' },
];

export default function EmergencyPage() {
  const [submitted, setSubmitted] = useState(false);
  const [nearestClinics, setNearestClinics] = useState<any[]>([]);

  const { register, handleSubmit, watch, setValue, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: { urgency_level: 'high' },
  });
  const urgency = watch('urgency_level');

  const mutation = useMutation({
    mutationFn: (data: FormData) => api.emergency.create(data),
    onSuccess: (res) => {
      setNearestClinics(res.data.data?.nearest_clinics ?? []);
      setSubmitted(true);
    },
    onError: () => toast.error('Failed to submit. Please call 102 directly.'),
  });

  const { data: emergencyClinics } = useQuery({
    queryKey: ['emergency-clinics'],
    queryFn: () => api.emergency.clinics().then(r => r.data.data?.results ?? r.data.data ?? []),
    staleTime: 300000,
  });

  return (
    <div className="min-h-screen bg-red-50/30 pt-8 pb-20">
      <div className="max-w-4xl mx-auto px-4">
        {/* Header */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="text-center mb-10">
          <div className="inline-flex items-center gap-2 bg-red-100 text-red-600 text-sm font-semibold px-4 py-1.5 rounded-full mb-4">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-500 opacity-75" />
              <span className="relative inline-flex rounded-full h-2 w-2 bg-red-500" />
            </span>
            Dental Emergency Line
          </div>
          <h1 className="text-4xl font-bold text-gray-900 mb-3">Emergency Dental Care</h1>
          <p className="text-gray-600 text-lg">
            Get immediate help from verified emergency dental clinics across Nepal
          </p>
          <a href="tel:102" className="mt-4 inline-flex items-center gap-2 bg-red-600 text-white px-8 py-3.5 rounded-xl font-bold text-lg hover:bg-red-700 transition-colors shadow-lg">
            <Phone className="w-5 h-5" /> Call 102 Now
          </a>
        </motion.div>

        {!submitted ? (
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
            <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-8">
              <h2 className="text-xl font-bold text-gray-900 mb-6">Request Emergency Clinic</h2>
              <form onSubmit={handleSubmit(d => mutation.mutate(d))} className="space-y-5">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Urgency Level *</label>
                  <div className="space-y-3">
                    {URGENCY_OPTIONS.map(opt => (
                      <button
                        key={opt.value}
                        type="button"
                        onClick={() => setValue('urgency_level', opt.value as any)}
                        className={`w-full text-left px-4 py-3.5 rounded-xl border-2 transition-all font-medium text-sm ${
                          urgency === opt.value ? opt.color + ' border-2' : 'border-gray-200 text-gray-700 hover:border-gray-300'
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="grid sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1.5">Your Name *</label>
                    <input {...register('patient_name')} placeholder="Ramesh Shrestha"
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-red-300 focus:border-red-400 text-sm" />
                    {errors.patient_name && <p className="mt-1 text-xs text-red-500">{errors.patient_name.message}</p>}
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1.5">Phone Number *</label>
                    <input {...register('patient_phone')} type="tel" placeholder="+977 98XXXXXXXX"
                      className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-red-300 focus:border-red-400 text-sm" />
                    {errors.patient_phone && <p className="mt-1 text-xs text-red-500">{errors.patient_phone.message}</p>}
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Your Location *</label>
                  <input {...register('location_text')} placeholder="e.g. Thamel, Kathmandu / near Boudha"
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-red-300 focus:border-red-400 text-sm" />
                  {errors.location_text && <p className="mt-1 text-xs text-red-500">{errors.location_text.message}</p>}
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1.5">Describe your emergency *</label>
                  <textarea {...register('description')} rows={3}
                    placeholder="e.g. Severe toothache since last night, pain spreading to jaw..."
                    className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-red-300 focus:border-red-400 text-sm resize-none" />
                  {errors.description && <p className="mt-1 text-xs text-red-500">{errors.description.message}</p>}
                </div>

                <button
                  type="submit"
                  disabled={mutation.isPending}
                  className="w-full flex items-center justify-center gap-2 bg-red-600 text-white font-bold py-4 rounded-xl hover:bg-red-700 disabled:opacity-60 transition-colors text-lg shadow-lg"
                >
                  {mutation.isPending ? <Loader2 className="w-5 h-5 animate-spin" /> : <Zap className="w-5 h-5" />}
                  Find Emergency Clinic Now
                </button>
              </form>
            </div>
          </motion.div>
        ) : (
          <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }}
            className="bg-white rounded-2xl shadow-card border border-gray-100 p-8 text-center">
            <CheckCircle2 className="w-16 h-16 text-green-500 mx-auto mb-4" />
            <h2 className="text-2xl font-bold text-gray-900 mb-2">Emergency Request Submitted!</h2>
            <p className="text-gray-600 mb-8">Nearby emergency clinics have been notified. Here are the closest ones:</p>
            <div className="space-y-4 text-left">
              {nearestClinics.map((clinic: any) => (
                <Link key={clinic.id} href={`/clinics/${clinic.slug}`}
                  className="flex items-center gap-4 p-4 rounded-xl border border-gray-200 hover:border-red-300 hover:bg-red-50 transition-all">
                  <div className="w-12 h-12 bg-red-100 rounded-xl flex items-center justify-center text-2xl flex-shrink-0">🏥</div>
                  <div className="flex-1">
                    <p className="font-bold text-gray-900">{clinic.name}</p>
                    <p className="text-sm text-gray-600">{clinic.address}</p>
                    {clinic.phone && <p className="text-sm text-red-600 font-medium mt-1">📞 {clinic.phone}</p>}
                  </div>
                </Link>
              ))}
            </div>
            {!nearestClinics.length && (
              <p className="text-gray-500">We're finding the nearest clinic. Please call 102 if you need immediate help.</p>
            )}
          </motion.div>
        )}

        {/* Emergency Clinics List */}
        {!submitted && (
          <div className="mt-10">
            <h2 className="text-xl font-bold text-gray-900 mb-5">Emergency Clinics Near You</h2>
            <div className="grid md:grid-cols-2 gap-4">
              {(emergencyClinics ?? []).slice(0, 6).map((clinic: any) => (
                <Link key={clinic.id} href={`/clinics/${clinic.slug}`}
                  className="bg-white rounded-2xl border border-gray-200 hover:border-red-300 shadow-card p-5 flex items-start gap-4 transition-all hover:shadow-hover-card">
                  <div className="w-12 h-12 bg-red-50 rounded-xl flex items-center justify-center text-2xl flex-shrink-0">🏥</div>
                  <div className="min-w-0">
                    <p className="font-bold text-gray-900 truncate">{clinic.name}</p>
                    <p className="text-sm text-gray-500 flex items-center gap-1 mt-1"><MapPin className="w-3.5 h-3.5" />{clinic.city}</p>
                    <div className="flex items-center gap-3 mt-2">
                      <span className="flex items-center gap-1 text-xs text-red-600 font-medium bg-red-50 px-2.5 py-1 rounded-full"><Zap className="w-3 h-3" /> Emergency</span>
                      {clinic.phone && <span className="text-xs text-gray-600">{clinic.phone}</span>}
                    </div>
                  </div>
                </Link>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
