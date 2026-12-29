import { cn, getStatusColor } from '@/lib/utils';
import { label } from '@/lib/format';
import { errorMessage } from '@/lib/api';

export function Status({ value }: { value: string }) {
  return <span className={cn('rounded-full px-2.5 py-1 text-xs font-medium', getStatusColor(value))}>{label(value)}</span>;
}

/** Shows loading, failure and "nothing here" the same way everywhere. */
export function State({ query, empty, children }: {
  query: { isLoading: boolean; error: unknown; refetch: () => unknown }; empty?: React.ReactNode; children: React.ReactNode;
}) {
  if (query.isLoading) return <p className="text-gray-600" role="status">Loading</p>;
  if (query.error) {
    return <div role="alert" className="card p-6 text-gray-700"><p>{errorMessage(query.error)}</p><button className="btn-ghost mt-3 text-sm" onClick={() => query.refetch()}>Try again</button></div>;
  }
  return <>{empty ? <div className="card p-6 text-gray-700">{empty}</div> : children}</>;
}

export function Stat({ name, value }: { name: string; value: React.ReactNode }) {
  return <div className="card p-5"><dt className="text-sm text-gray-600">{name}</dt><dd className="mt-1 text-2xl font-bold text-gray-900">{value}</dd></div>;
}

export const when = (value: string) => new Date(value).toLocaleString('en-GB', {
  weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit', hour12: true, timeZone: 'Asia/Kathmandu',
});
