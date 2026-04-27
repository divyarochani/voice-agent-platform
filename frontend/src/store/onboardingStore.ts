import { create } from 'zustand';
import type { BusinessProfile } from '@/types/business.types';

interface OnboardingStore {
  step:   number;
  data:   Partial<BusinessProfile>;
  setStep:(step: number) => void;
  setData:(data: Partial<BusinessProfile>) => void;
  reset:  () => void;
}

export const useOnboardingStore = create<OnboardingStore>((set) => ({
  step: 1, data: {},
  setStep: (step) => set({ step }),
  setData: (data) => set(s => ({ data: { ...s.data, ...data } })),
  reset:   ()     => set({ step: 1, data: {} }),
}));
