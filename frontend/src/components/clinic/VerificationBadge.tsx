import { BadgeCheck, CircleAlert, CircleDashed } from 'lucide-react';
import { day } from '@/lib/format';

const STATES: Record<string, { text: string; style: string; icon: typeof BadgeCheck }> = {
  verified: { text: 'Verified', style: 'bg-primary-100 text-primary-800', icon: BadgeCheck },
  partially_verified: { text: 'Partly verified', style: 'bg-cyan-100 text-cyan-700', icon: BadgeCheck },
  needs_update: { text: 'Details may be out of date', style: 'bg-amber-100 text-amber-800', icon: CircleAlert },
};

export default function VerificationBadge({ status, date }: { status: string; date?: string | null }) {
  const { text, style, icon: Icon } = STATES[status] ?? { text: 'Not yet verified', style: 'bg-gray-100 text-gray-700', icon: CircleDashed };
  return (
    <span className={`badge gap-1 ${style}`}>
      <Icon className="h-3.5 w-3.5" aria-hidden /> {text}{date && status === 'verified' ? ` ${day(date)}` : ''}
    </span>
  );
}
