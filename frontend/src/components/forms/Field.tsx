import { useId } from 'react';
import { cn } from '@/lib/utils';

type Props = {
  label: string; name: string; error?: string; hint?: string; as?: 'input' | 'textarea' | 'select';
  children?: React.ReactNode; className?: string;
} & Omit<React.InputHTMLAttributes<HTMLInputElement>, 'name' | 'className'> & { rows?: number };

/** A labelled input whose error is announced and shown beside it. */
export default function Field({ label, name, error, hint, as: Tag = 'input', className, required, ...rest }: Props) {
  const id = useId();
  const described = [hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ') || undefined;
  return (
    <div className={className}>
      <label htmlFor={id} className="field-label">{label}{!required && <span className="font-normal text-gray-600"> (optional)</span>}</label>
      <Tag
        id={id} name={name} required={required} aria-invalid={Boolean(error)} aria-describedby={described}
        className={cn('input-field', error && '!border-red-500')}
        {...(rest as object)}
      />
      {hint && <p id={`${id}-hint`} className="mt-1 text-xs text-gray-600">{hint}</p>}
      {error && <p id={`${id}-error`} className="mt-1 text-sm text-red-700">{error}</p>}
    </div>
  );
}

/** Left empty by people; filled in by many spam programs. */
export function Honeypot() {
  return (
    <div aria-hidden className="absolute -left-[9999px] h-0 overflow-hidden">
      <label>Company fax<input name="company_fax" tabIndex={-1} autoComplete="off" /></label>
    </div>
  );
}

export function FormError({ children }: { children?: string }) {
  if (!children) return null;
  return <p role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">{children}</p>;
}
