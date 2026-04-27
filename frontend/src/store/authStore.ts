import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { User } from '@/types/auth.types';

interface AuthStore {
  user: User | null; token: string | null; isAuthenticated: boolean;
  setAuth:  (user: User, token: string) => void;
  clearAuth: () => void;
  logout: () => void;
  setUser:  (user: User) => void;
}

export const useAuthStore = create<AuthStore>()(persist(
  (set) => ({
    user: null, token: null, isAuthenticated: false,
    setAuth:  (user, token) => { localStorage.setItem('va_token', token); set({ user, token, isAuthenticated: true }); },
    clearAuth: () => { localStorage.removeItem('va_token'); set({ user: null, token: null, isAuthenticated: false }); },
    logout: () => { 
      // Clear from localStorage
      localStorage.removeItem('va_token'); 
      // Clear from store state
      set({ user: null, token: null, isAuthenticated: false }); 
    },
    setUser:  (user) => set({ user }),
  }),
  { name: 'va_auth', partialize: (s) => ({ user: s.user, token: s.token, isAuthenticated: s.isAuthenticated }) }
));
