'use client';
import { Suspense, useRef, useState, useEffect, ClipboardEvent, KeyboardEvent } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { Loader2, Mail, RefreshCw, CheckCircle2 } from 'lucide-react';
import toast from 'react-hot-toast';
import { authAPI } from '@/lib/api';

const OTP_LENGTH = 6;
const RESEND_COOLDOWN = 60;

function VerifyOTPContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const email = searchParams.get('email') ?? '';

  const [digits, setDigits] = useState<string[]>(Array(OTP_LENGTH).fill(''));
  const [isVerifying, setIsVerifying] = useState(false);
  const [isResending, setIsResending] = useState(false);
  const [cooldown, setCooldown] = useState(0);
  const [verified, setVerified] = useState(false);
  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);

  // Start cooldown timer on mount so user can't immediately resend
  useEffect(() => {
    setCooldown(RESEND_COOLDOWN);
  }, []);

  useEffect(() => {
    if (cooldown <= 0) return;
    const id = setTimeout(() => setCooldown(c => c - 1), 1000);
    return () => clearTimeout(id);
  }, [cooldown]);

  // If no email param, redirect to register
  useEffect(() => {
    if (!email) router.replace('/register');
  }, [email, router]);

  function focusNext(index: number) {
    inputRefs.current[index + 1]?.focus();
  }

  function focusPrev(index: number) {
    inputRefs.current[index - 1]?.focus();
  }

  function handleChange(index: number, value: string) {
    const char = value.replace(/\D/g, '').slice(-1);
    const next = [...digits];
    next[index] = char;
    setDigits(next);
    if (char) focusNext(index);
  }

  function handleKeyDown(index: number, e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Backspace' && !digits[index]) focusPrev(index);
    if (e.key === 'ArrowLeft') focusPrev(index);
    if (e.key === 'ArrowRight') focusNext(index);
  }

  function handlePaste(e: ClipboardEvent<HTMLInputElement>) {
    e.preventDefault();
    const pasted = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, OTP_LENGTH);
    if (!pasted) return;
    const next = [...digits];
    for (let i = 0; i < pasted.length; i++) next[i] = pasted[i];
    setDigits(next);
    inputRefs.current[Math.min(pasted.length, OTP_LENGTH - 1)]?.focus();
  }

  const otp = digits.join('');
  const isComplete = otp.length === OTP_LENGTH;

  async function handleVerify() {
    if (!isComplete || isVerifying) return;
    setIsVerifying(true);
    try {
      await authAPI.verifyOTP({ email, otp_code: otp, otp_type: 'email' });
      setVerified(true);
      toast.success('Email verified!');
      setTimeout(() => {
        router.push('/login?verified=true&email=' + encodeURIComponent(email));
      }, 1500);
    } catch (err: any) {
      const msg =
        err?.response?.data?.message ||
        err?.response?.data?.errors?.otp_code?.[0] ||
        'Invalid or expired OTP. Try again.';
      toast.error(msg);
      // Clear digits on wrong code
      setDigits(Array(OTP_LENGTH).fill(''));
      inputRefs.current[0]?.focus();
    } finally {
      setIsVerifying(false);
    }
  }

  async function handleResend() {
    if (cooldown > 0 || isResending) return;
    setIsResending(true);
    try {
      await authAPI.resendOTP({ email, otp_type: 'email' });
      toast.success('New OTP sent to your email.');
      setCooldown(RESEND_COOLDOWN);
      setDigits(Array(OTP_LENGTH).fill(''));
      inputRefs.current[0]?.focus();
    } catch (err: any) {
      const msg = err?.response?.data?.message || 'Could not resend OTP. Please try again.';
      toast.error(msg);
    } finally {
      setIsResending(false);
    }
  }

  if (verified) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center px-4">
        <div className="text-center">
          <div className="w-16 h-16 bg-primary/10 rounded-full flex items-center justify-center mx-auto mb-4">
            <CheckCircle2 className="w-8 h-8 text-primary" />
          </div>
          <h2 className="text-xl font-bold text-gray-900 mb-2">Email Verified!</h2>
          <p className="text-gray-500 text-sm">Redirecting you to sign in…</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <Link href="/" className="inline-flex items-center gap-2 text-2xl font-bold text-primary">
            🦷 <span>NepalDental</span>
          </Link>
          <div className="mt-6 mb-1 flex items-center justify-center gap-2">
            <div className="w-10 h-10 bg-primary/10 rounded-full flex items-center justify-center">
              <Mail className="w-5 h-5 text-primary" />
            </div>
          </div>
          <h1 className="text-2xl font-bold text-gray-900 mt-3 mb-1">Check your email</h1>
          <p className="text-gray-500 text-sm">
            We sent a 6-digit code to<br />
            <span className="font-semibold text-gray-700">{email}</span>
          </p>
        </div>

        <div className="bg-white rounded-2xl shadow-card p-8 border border-gray-100">
          {/* OTP digit inputs */}
          <div className="flex gap-2.5 justify-center mb-6" onPaste={handlePaste}>
            {digits.map((d, i) => (
              <input
                key={i}
                ref={el => { inputRefs.current[i] = el; }}
                type="text"
                inputMode="numeric"
                maxLength={1}
                value={d}
                autoFocus={i === 0}
                onChange={e => handleChange(i, e.target.value)}
                onKeyDown={e => handleKeyDown(i, e)}
                className={`
                  w-11 h-14 text-center text-xl font-bold border-2 rounded-xl
                  focus:outline-none focus:border-primary transition-colors
                  ${d ? 'border-primary bg-primary/5 text-gray-900' : 'border-gray-200 text-gray-900'}
                `}
              />
            ))}
          </div>

          {/* Verify button */}
          <button
            onClick={handleVerify}
            disabled={!isComplete || isVerifying}
            className="w-full bg-primary text-white font-semibold py-3.5 rounded-xl hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2 shadow-md shadow-primary/20"
          >
            {isVerifying && <Loader2 className="w-4 h-4 animate-spin" />}
            {isVerifying ? 'Verifying…' : 'Verify Email'}
          </button>

          {/* Resend */}
          <div className="mt-5 text-center">
            <p className="text-sm text-gray-500 mb-2">Didn't receive the code?</p>
            <button
              onClick={handleResend}
              disabled={cooldown > 0 || isResending}
              className="inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline disabled:opacity-50 disabled:cursor-not-allowed disabled:no-underline"
            >
              {isResending
                ? <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Sending…</>
                : cooldown > 0
                ? <><RefreshCw className="w-3.5 h-3.5" /> Resend in {cooldown}s</>
                : <><RefreshCw className="w-3.5 h-3.5" /> Resend code</>
              }
            </button>
          </div>
        </div>

        <p className="text-center text-sm text-gray-500 mt-5">
          Wrong email?{' '}
          <Link href="/register" className="text-primary font-semibold hover:underline">
            Go back to register
          </Link>
        </p>
      </div>
    </div>
  );
}

export default function VerifyOTPPage() {
  return (
    <Suspense fallback={null}>
      <VerifyOTPContent />
    </Suspense>
  );
}
