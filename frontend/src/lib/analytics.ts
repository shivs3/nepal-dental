/**
 * Visit statistics. Nothing is sent unless the visitor accepted it, and events carry only
 * page addresses without their query, public clinic names and place or treatment names:
 * never a name, phone, email, message, typed search or position.
 */
export type TrackEvent =
  | 'clinic_search' | 'clinic_profile_view' | 'whatsapp_click' | 'email_click' | 'phone_click'
  | 'directions_click' | 'website_click' | 'booking_link_click' | 'appointment_request_submitted' | 'clinic_submission_sent';

type Details = { clinic?: string; treatment?: string; location?: string; results?: number; kind?: string };

declare global {
  interface Window { dataLayer?: unknown[]; gtag?: (...args: unknown[]) => void }
}

export const CONSENT_KEY = 'nepaldental-analytics';

export function hasConsent(): boolean {
  try {
    return localStorage.getItem(CONSENT_KEY) === 'yes';
  } catch {
    return false;
  }
}

export function track(event: TrackEvent, details: Details = {}) {
  if (typeof window === 'undefined' || !hasConsent()) return;
  if (window.gtag) window.gtag('event', event, details);
  else window.dataLayer?.push({ event, ...details });
}
