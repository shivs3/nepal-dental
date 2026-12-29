import type { Metadata } from 'next';
import SignedIn from '@/components/dashboard/SignedIn';

export const metadata: Metadata = { title: 'My account', robots: { index: false } };

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return <SignedIn><div className="container-page pt-8">{children}</div></SignedIn>;
}
