import { create } from 'zustand';
import type { BookingFormData, Clinic, Dentist, ClinicService } from '@/types';

interface BookingState {
  step: 1 | 2 | 3;
  clinic: Clinic | null;
  dentist: Dentist | null;
  service: ClinicService | null;
  selectedDate: string;
  selectedTime: string;
  notes: string;
  paymentMethod: BookingFormData['payment_method'];

  setStep: (step: 1 | 2 | 3) => void;
  setClinic: (clinic: Clinic) => void;
  setDentist: (dentist: Dentist) => void;
  setService: (service: ClinicService) => void;
  setDate: (date: string) => void;
  setTime: (time: string) => void;
  setNotes: (notes: string) => void;
  setPaymentMethod: (method: BookingFormData['payment_method']) => void;
  reset: () => void;
  nextStep: () => void;
  prevStep: () => void;
}

export const useBookingStore = create<BookingState>((set, get) => ({
  step: 1,
  clinic: null,
  dentist: null,
  service: null,
  selectedDate: '',
  selectedTime: '',
  notes: '',
  paymentMethod: 'khalti',

  setStep: (step) => set({ step }),
  setClinic: (clinic) => set({ clinic }),
  setDentist: (dentist) => set({ dentist }),
  setService: (service) => set({ service }),
  setDate: (selectedDate) => set({ selectedDate, selectedTime: '' }),
  setTime: (selectedTime) => set({ selectedTime }),
  setNotes: (notes) => set({ notes }),
  setPaymentMethod: (paymentMethod) => set({ paymentMethod }),

  nextStep: () => {
    const { step } = get();
    if (step < 3) set({ step: (step + 1) as 1 | 2 | 3 });
  },

  prevStep: () => {
    const { step } = get();
    if (step > 1) set({ step: (step - 1) as 1 | 2 | 3 });
  },

  reset: () =>
    set({
      step: 1,
      clinic: null,
      dentist: null,
      service: null,
      selectedDate: '',
      selectedTime: '',
      notes: '',
      paymentMethod: 'khalti',
    }),
}));
