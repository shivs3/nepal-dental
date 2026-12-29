import Image from 'next/image';
import { cn, getInitials } from '@/lib/utils';

/** The clinic's own logo, or its initials when it has not given one. */
export default function ClinicLogo({ name, url, className = 'h-14 w-14 text-lg' }: { name: string; url: string | null; className?: string }) {
  return url ? (
    <Image src={url} alt={`${name} logo`} width={96} height={96} className={cn('flex-none rounded-xl border border-gray-100 bg-white object-contain', className)} />
  ) : (
    <span aria-hidden className={cn('flex flex-none items-center justify-center rounded-xl bg-primary-100 font-bold text-primary-800', className)}>
      {getInitials(name)}
    </span>
  );
}
