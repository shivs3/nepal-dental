'use client';

import { useRouter, usePathname } from 'next/navigation';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Heart } from 'lucide-react';
import toast from 'react-hot-toast';
import { clinicsAPI, errorMessage } from '@/lib/api';
import { useAuthStore } from '@/store/auth';
import { cn } from '@/lib/utils';

export default function SaveButton({ id, name, withText = false }: { id: string; name: string; withText?: boolean }) {
  const router = useRouter();
  const pathname = usePathname();
  const client = useQueryClient();
  const signedIn = useAuthStore((state) => state.isAuthenticated);
  const { data } = useQuery({
    queryKey: ['saved-clinics'],
    queryFn: async () => (await clinicsAPI.saved()).data.data as { id: string }[],
    enabled: signedIn,
  });
  const saved = Boolean(signedIn && data?.some((clinic) => clinic.id === id));
  const change = useMutation({
    mutationFn: () => (saved ? clinicsAPI.unsave(id) : clinicsAPI.save(id)),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['saved-clinics'] });
      toast.success(saved ? 'Removed from your saved clinics' : 'Saved to your clinics');
    },
    onError: (error) => toast.error(errorMessage(error)),
  });

  return (
    <button
      type="button"
      aria-pressed={saved}
      aria-label={saved ? `Remove ${name} from saved clinics` : `Save ${name}`}
      disabled={change.isPending}
      onClick={() => (signedIn ? change.mutate() : router.push(`/login?next=${encodeURIComponent(pathname)}`))}
      className={cn(withText ? 'btn-secondary !px-4 !py-2.5 text-sm' : 'rounded-full p-2 text-gray-500 hover:bg-primary-50 hover:text-primary-700')}
    >
      <Heart className={cn('h-5 w-5', saved && 'fill-red-500 text-red-500')} aria-hidden /> {withText && (saved ? 'Saved' : 'Save')}
    </button>
  );
}
