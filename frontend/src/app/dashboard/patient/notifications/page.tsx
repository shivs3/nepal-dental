'use client';

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { State, when } from '@/components/dashboard/parts';
import { errorMessage, notificationsAPI } from '@/lib/api';
import { cn } from '@/lib/utils';

interface Item { id: string; title: string; body: string; is_read: boolean; created_at: string }

export default function NotificationsPage() {
  const [page, setPage] = useState(1);
  const client = useQueryClient();
  const query = useQuery<{ results: Item[]; unread_count: number; total_pages: number }>({
    queryKey: ['notifications', page], queryFn: () => notificationsAPI.list(page).then((r) => r.data.data),
  });
  const options = { onSuccess: () => client.invalidateQueries({ queryKey: ['notifications'] }), onError: (error: unknown) => { toast.error(errorMessage(error)); } };
  const one = useMutation({ mutationFn: (id: string) => notificationsAPI.markRead(id), ...options });
  const all = useMutation({ mutationFn: () => notificationsAPI.markAllRead(), ...options });
  const items = query.data?.results ?? [];
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="section-heading">Notifications</h1>
        {Boolean(query.data?.unread_count) && <button className="btn-ghost text-sm" onClick={() => all.mutate()}>Mark all as read</button>}
      </div>
      <State query={query} empty={items.length === 0 && 'You have no notifications.'}>
        <ul className="space-y-3">
          {items.map((item) => (
            <li key={item.id} className={cn('card p-5', !item.is_read && 'border-l-4 !border-l-primary-700')}>
              <p className="font-semibold">{item.title}{!item.is_read && <span className="sr-only"> (unread)</span>}</p>
              <p className="mt-1 text-gray-700">{item.body}</p>
              <p className="mt-2 flex flex-wrap gap-4 text-xs text-gray-600">{when(item.created_at)}{!item.is_read && <button className="text-link" onClick={() => one.mutate(item.id)}>Mark as read</button>}</p>
            </li>
          ))}
        </ul>
        {(query.data?.total_pages ?? 1) > 1 && <div className="mt-6 flex gap-4"><button className="btn-ghost" disabled={page === 1} onClick={() => setPage(page - 1)}>Newer</button><button className="btn-ghost" disabled={page >= query.data!.total_pages} onClick={() => setPage(page + 1)}>Older</button></div>}
      </State>
    </>
  );
}
