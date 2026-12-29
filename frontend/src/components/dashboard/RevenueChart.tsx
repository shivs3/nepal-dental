'use client';

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { day, money } from '@/lib/format';

export default function RevenueChart({ rows }: { rows: { date: string; revenue: string }[] }) {
  // Days without a payment are drawn as gaps on a continuous 30-day axis.
  const byDate = new Map(rows.map((row) => [row.date, Number(row.revenue)]));
  const today = new Date();
  const data = Array.from({ length: 31 }, (_, index) => {
    const date = new Date(today.getTime() - (30 - index) * 86_400_000).toLocaleDateString('en-CA', { timeZone: 'Asia/Kathmandu' });
    return { date, revenue: byDate.get(date) ?? 0 };
  });
  const short = (value: string) => day(value).replace(/ \d{4}$/, '');
  return (
    <>
      <div className="h-56 text-gray-600" aria-hidden>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ left: 0, right: 0, top: 8 }} barCategoryGap={2}>
            <CartesianGrid vertical={false} stroke="currentColor" strokeOpacity={0.15} />
            <XAxis dataKey="date" tickFormatter={short} tick={{ fontSize: 12, fill: 'currentColor' }} tickLine={false} axisLine={false} minTickGap={32} />
            <YAxis width={56} tick={{ fontSize: 12, fill: 'currentColor' }} tickLine={false} axisLine={false} tickFormatter={(value: number) => value.toLocaleString('en-IN', { notation: 'compact' })} />
            <Tooltip cursor={{ fill: 'currentColor', fillOpacity: 0.08 }} content={({ active, payload }) => active && payload?.length
              ? <div className="rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm text-gray-900 shadow-soft"><strong>{money(payload[0].value as number)}</strong><br /><span className="text-gray-600">{day(payload[0].payload.date)}</span></div> : null} />
            <Bar dataKey="revenue" fill="#059669" radius={[4, 4, 0, 0]} maxBarSize={24} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <details className="mt-3 text-sm">
        <summary className="cursor-pointer text-gray-700">Show as a table</summary>
        <table className="mt-2 w-full"><thead><tr className="text-left text-gray-600"><th className="py-1 font-medium">Date</th><th className="py-1 text-right font-medium">Received</th></tr></thead>
          <tbody>{rows.map((row) => <tr key={row.date} className="border-t border-gray-100"><td className="py-1">{day(row.date)}</td><td className="py-1 text-right tabular-nums">{money(row.revenue)}</td></tr>)}</tbody></table>
      </details>
    </>
  );
}
