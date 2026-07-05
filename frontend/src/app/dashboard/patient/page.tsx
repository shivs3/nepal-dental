'use client';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import Link from 'next/link';
import {
  Calendar, Clock, Star, Heart, FileText, ChevronRight,
  Zap, CheckCircle2, XCircle, RotateCcw,
} from 'lucide-react';
import { api } from '@/lib/api';
import { useAuthStore } from '@/store/auth';
import { formatDate } from '@/lib/utils';

const STATUS_STYLES: Record<string, { color: string; label: string; icon: any }> = {
  pending:     { color: 'bg-yellow-100 text-yellow-700', label: 'Pending',     icon: Clock },
  confirmed:   { color: 'bg-blue-100 text-blue-700',    label: 'Confirmed',    icon: CheckCircle2 },
  in_progress: { color: 'bg-primary/10 text-primary',   label: 'In Progress',  icon: Zap },
  completed:   { color: 'bg-green-100 text-green-700',  label: 'Completed',    icon: CheckCircle2 },
  cancelled:   { color: 'bg-red-100 text-red-700',      label: 'Cancelled',    icon: XCircle },
  no_show:     { color: 'bg-gray-100 text-gray-700',    label: 'No Show',      icon: RotateCcw },
};

function AppointmentCard({ appt }: { appt: any }) {
  const s = STATUS_STYLES[appt.status] ?? STATUS_STYLES.pending;
  const Icon = s.icon;
  return (
    <div className="flex items-center gap-4 p-4 rounded-xl hover:bg-gray-50 transition-colors border border-transparent hover:border-gray-100">
      <div className="flex-shrink-0 w-12 h-12 bg-primary/10 rounded-xl flex flex-col items-center justify-center">
        <span className="text-xs font-bold text-primary">{new Date(appt.appointment_date).toLocaleDateString('en', { month: 'short' })}</span>
        <span className="text-lg font-bold text-primary leading-none">{new Date(appt.appointment_date).getDate()}</span>
      </div>
      <div className="flex-1 min-w-0">
        <p className="font-semibold text-gray-900 truncate">{appt.clinic?.name ?? 'Clinic'}</p>
        <p className="text-sm text-gray-500">{appt.dentist?.full_name ?? 'Dentist'} · {appt.appointment_time}</p>
      </div>
      <span className={`flex items-center gap-1.5 text-xs font-medium px-3 py-1.5 rounded-full flex-shrink-0 ${s.color}`}>
        <Icon className="w-3 h-3" /> {s.label}
      </span>
    </div>
  );
}

export default function PatientDashboardPage() {
  const { user } = useAuthStore();
  const { data, isLoading } = useQuery({
    queryKey: ['patient-dashboard'],
    queryFn: () => api.dashboard.patient().then(r => r.data.data),
    staleTime: 60000,
  });

  const stats = [
    { label: 'Total Appointments', value: data?.total_appointments ?? '—', icon: Calendar, color: 'text-primary bg-primary/10' },
    { label: 'Upcoming', value: data?.upcoming_count ?? '—', icon: Clock, color: 'text-blue-600 bg-blue-100' },
    { label: 'Pending Reviews', value: data?.pending_reviews ?? '—', icon: Star, color: 'text-yellow-600 bg-yellow-100' },
    { label: 'Saved Clinics', value: data?.saved_clinics_count ?? '—', icon: Heart, color: 'text-red-500 bg-red-100' },
  ];

  return (
    <div className="min-h-screen bg-background pt-8 pb-16">
      <div className="max-w-5xl mx-auto px-4">
        {/* Welcome */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900">
            Good {new Date().getHours() < 12 ? 'morning' : 'afternoon'}, {user?.first_name ?? 'there'}! 👋
          </h1>
          <p className="text-gray-600 mt-1">Here's a summary of your dental health activity.</p>
        </motion.div>

        {/* Quick Actions */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Link href="/clinics" className="bg-primary text-white rounded-2xl p-5 flex flex-col gap-2 hover:bg-primary/90 transition-colors shadow-md shadow-primary/20">
            <Calendar className="w-6 h-6" />
            <span className="font-semibold text-sm">Book Appointment</span>
          </Link>
          <Link href="/ai-assistant" className="bg-white text-gray-900 rounded-2xl p-5 flex flex-col gap-2 hover:bg-gray-50 transition-colors shadow-card border border-gray-100">
            <span className="text-2xl">🤖</span>
            <span className="font-semibold text-sm">AI Assistant</span>
          </Link>
          <Link href="/emergency" className="bg-red-50 text-red-700 rounded-2xl p-5 flex flex-col gap-2 hover:bg-red-100 transition-colors shadow-card border border-red-100">
            <Zap className="w-6 h-6" />
            <span className="font-semibold text-sm">Emergency</span>
          </Link>
          <Link href="/dashboard/patient/records" className="bg-white text-gray-900 rounded-2xl p-5 flex flex-col gap-2 hover:bg-gray-50 transition-colors shadow-card border border-gray-100">
            <FileText className="w-6 h-6 text-primary" />
            <span className="font-semibold text-sm">My Records</span>
          </Link>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {stats.map((stat, i) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: i * 0.07 }}
              className="bg-white rounded-2xl p-5 shadow-card border border-gray-100"
            >
              <div className={`w-10 h-10 ${stat.color} rounded-xl flex items-center justify-center mb-3`}>
                <stat.icon className="w-5 h-5" />
              </div>
              <div className={`text-2xl font-bold text-gray-900 mb-0.5 ${isLoading ? 'animate-pulse bg-gray-200 h-7 w-12 rounded' : ''}`}>
                {!isLoading && stat.value}
              </div>
              <div className="text-xs text-gray-500">{stat.label}</div>
            </motion.div>
          ))}
        </div>

        <div className="grid md:grid-cols-5 gap-6">
          {/* Upcoming Appointments */}
          <div className="md:col-span-3 bg-white rounded-2xl shadow-card border border-gray-100 p-6">
            <div className="flex items-center justify-between mb-5">
              <h2 className="font-bold text-gray-900">Upcoming Appointments</h2>
              <Link href="/dashboard/patient/appointments" className="text-sm text-primary hover:underline flex items-center gap-1">
                View all <ChevronRight className="w-4 h-4" />
              </Link>
            </div>
            {isLoading ? (
              <div className="space-y-3">{[1,2,3].map(i => <div key={i} className="h-16 bg-gray-100 rounded-xl animate-pulse" />)}</div>
            ) : data?.upcoming_appointments?.length ? (
              <div className="space-y-1">
                {data.upcoming_appointments.map((a: any) => <AppointmentCard key={a.id} appt={a} />)}
              </div>
            ) : (
              <div className="text-center py-10 text-gray-500">
                <Calendar className="w-10 h-10 text-gray-200 mx-auto mb-3" />
                <p className="text-sm">No upcoming appointments</p>
                <Link href="/clinics" className="mt-3 inline-block text-primary text-sm font-medium hover:underline">
                  Book your first appointment →
                </Link>
              </div>
            )}
          </div>

          {/* Saved Clinics */}
          <div className="md:col-span-2 bg-white rounded-2xl shadow-card border border-gray-100 p-6">
            <div className="flex items-center justify-between mb-5">
              <h2 className="font-bold text-gray-900">Saved Clinics</h2>
              <Link href="/dashboard/patient/saved" className="text-sm text-primary hover:underline">See all</Link>
            </div>
            {isLoading ? (
              <div className="space-y-3">{[1,2,3].map(i => <div key={i} className="h-14 bg-gray-100 rounded-xl animate-pulse" />)}</div>
            ) : data?.saved_clinics?.length ? (
              <div className="space-y-3">
                {data.saved_clinics.map((c: any) => (
                  <Link key={c.id} href={`/clinics/${c.slug}`}
                    className="flex items-center gap-3 p-3 rounded-xl hover:bg-gray-50 transition-colors border border-transparent hover:border-gray-100">
                    <div className="w-10 h-10 bg-primary/10 rounded-xl flex items-center justify-center text-lg flex-shrink-0">🦷</div>
                    <div className="min-w-0">
                      <p className="font-medium text-gray-900 text-sm truncate">{c.name}</p>
                      <p className="text-xs text-gray-500">{c.city}</p>
                    </div>
                    <Heart className="w-4 h-4 text-red-400 flex-shrink-0" />
                  </Link>
                ))}
              </div>
            ) : (
              <div className="text-center py-10 text-gray-500">
                <Heart className="w-10 h-10 text-gray-200 mx-auto mb-3" />
                <p className="text-sm">No saved clinics yet</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
