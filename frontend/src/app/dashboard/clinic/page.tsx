'use client';
import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import Link from 'next/link';
import {
  Calendar, DollarSign, Users, Star, TrendingUp, Clock,
  ChevronRight, CheckCircle2, XCircle, AlertCircle,
} from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';
import { api } from '@/lib/api';
import { formatCurrency } from '@/lib/utils';

const STATUS_DOT: Record<string, string> = {
  pending:   'bg-yellow-400',
  confirmed: 'bg-blue-500',
  completed: 'bg-green-500',
  cancelled: 'bg-red-400',
};

function StatCard({ label, value, icon: Icon, color, sub }: { label: string; value: any; icon: any; color: string; sub?: string }) {
  return (
    <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-5">
      <div className={`w-10 h-10 ${color} rounded-xl flex items-center justify-center mb-4`}>
        <Icon className="w-5 h-5" />
      </div>
      <div className="text-2xl font-bold text-gray-900 mb-0.5">{value}</div>
      <div className="text-xs text-gray-500">{label}</div>
      {sub && <div className="text-xs text-green-600 font-medium mt-1">{sub}</div>}
    </div>
  );
}

export default function ClinicDashboardPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['clinic-dashboard'],
    queryFn: () => api.dashboard.clinic().then(r => r.data.data),
    staleTime: 60000,
  });

  return (
    <div className="min-h-screen bg-background pt-8 pb-16">
      <div className="max-w-6xl mx-auto px-4">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Clinic Dashboard</h1>
            <p className="text-gray-600 text-sm mt-1">Manage your appointments and track performance</p>
          </div>
          <Link
            href="/dashboard/clinic/appointments"
            className="flex items-center gap-2 bg-primary text-white px-5 py-2.5 rounded-xl font-semibold text-sm hover:bg-primary/90 transition-colors shadow-md shadow-primary/20"
          >
            <Calendar className="w-4 h-4" /> Today's Schedule
          </Link>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard
            label="This Month Revenue"
            value={isLoading ? '—' : formatCurrency(data?.this_month_revenue ?? 0)}
            icon={DollarSign}
            color="text-primary bg-primary/10"
            sub={data?.revenue_growth ? `+${data.revenue_growth}% vs last month` : undefined}
          />
          <StatCard
            label="Total Patients"
            value={isLoading ? '—' : data?.total_patients ?? 0}
            icon={Users}
            color="text-blue-600 bg-blue-100"
          />
          <StatCard
            label="Average Rating"
            value={isLoading ? '—' : `${(data?.average_rating ?? 0).toFixed(1)}★`}
            icon={Star}
            color="text-yellow-600 bg-yellow-100"
          />
          <StatCard
            label="Today's Appointments"
            value={isLoading ? '—' : data?.today_appointments ?? 0}
            icon={Calendar}
            color="text-accent bg-accent/10"
          />
        </div>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* Revenue Chart */}
          <div className="lg:col-span-2 bg-white rounded-2xl shadow-card border border-gray-100 p-6">
            <div className="flex items-center justify-between mb-6">
              <h2 className="font-bold text-gray-900">Revenue (Last 30 Days)</h2>
              <TrendingUp className="w-5 h-5 text-primary" />
            </div>
            {isLoading ? (
              <div className="h-48 bg-gray-50 rounded-xl animate-pulse" />
            ) : (
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={data?.revenue_chart ?? []} margin={{ left: -20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} tickFormatter={d => new Date(d).getDate().toString()} />
                  <YAxis tick={{ fontSize: 10 }} tickFormatter={v => `${(v/1000).toFixed(0)}k`} />
                  <Tooltip
                    formatter={(v: any) => [formatCurrency(v), 'Revenue']}
                    labelFormatter={l => new Date(l).toLocaleDateString()}
                    contentStyle={{ borderRadius: '12px', border: '1px solid #e5e7eb', fontSize: '12px' }}
                  />
                  <Bar dataKey="revenue" fill="#10B981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Appointment Status Breakdown */}
          <div className="bg-white rounded-2xl shadow-card border border-gray-100 p-6">
            <h2 className="font-bold text-gray-900 mb-5">Appointment Status</h2>
            {isLoading ? (
              <div className="space-y-3">{[1,2,3,4].map(i => <div key={i} className="h-10 bg-gray-100 rounded-lg animate-pulse" />)}</div>
            ) : (
              <div className="space-y-3">
                {Object.entries(data?.appointment_by_status ?? {}).map(([status, count]) => (
                  <div key={status} className="flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <div className={`w-2.5 h-2.5 rounded-full ${STATUS_DOT[status] ?? 'bg-gray-400'}`} />
                      <span className="text-sm text-gray-700 capitalize">{status.replace('_', ' ')}</span>
                    </div>
                    <span className="font-bold text-gray-900 text-sm">{count as number}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Recent Appointments */}
        <div className="mt-6 bg-white rounded-2xl shadow-card border border-gray-100 p-6">
          <div className="flex items-center justify-between mb-5">
            <h2 className="font-bold text-gray-900">Recent Appointments</h2>
            <Link href="/dashboard/clinic/appointments" className="text-sm text-primary hover:underline flex items-center gap-1">
              View all <ChevronRight className="w-4 h-4" />
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-100">
                  <th className="text-left py-2.5 pr-4 text-xs font-semibold text-gray-500 uppercase tracking-wide">Patient</th>
                  <th className="text-left py-2.5 pr-4 text-xs font-semibold text-gray-500 uppercase tracking-wide">Dentist</th>
                  <th className="text-left py-2.5 pr-4 text-xs font-semibold text-gray-500 uppercase tracking-wide">Date & Time</th>
                  <th className="text-left py-2.5 text-xs font-semibold text-gray-500 uppercase tracking-wide">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {isLoading ? (
                  [1,2,3,4,5].map(i => (
                    <tr key={i}><td colSpan={4}><div className="h-10 bg-gray-50 animate-pulse rounded my-1" /></td></tr>
                  ))
                ) : data?.recent_appointments?.map((a: any) => (
                  <tr key={a.id} className="hover:bg-gray-50 transition-colors">
                    <td className="py-3 pr-4 font-medium text-gray-900">{a.patient?.full_name ?? '—'}</td>
                    <td className="py-3 pr-4 text-gray-600">{a.dentist?.full_name ?? '—'}</td>
                    <td className="py-3 pr-4 text-gray-600">{a.appointment_date} · {a.appointment_time}</td>
                    <td className="py-3">
                      <span className={`inline-flex items-center gap-1 text-xs font-medium px-2.5 py-1 rounded-full ${
                        a.status === 'completed' ? 'bg-green-100 text-green-700' :
                        a.status === 'confirmed' ? 'bg-blue-100 text-blue-700' :
                        a.status === 'cancelled' ? 'bg-red-100 text-red-700' :
                        'bg-yellow-100 text-yellow-700'
                      }`}>
                        {a.status.replace('_', ' ')}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!isLoading && !data?.recent_appointments?.length && (
              <div className="text-center py-10 text-gray-500 text-sm">No appointments yet</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
