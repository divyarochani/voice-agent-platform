import api from './api';
import type { SignupPayload, LoginPayload } from '@/types/auth.types';

export const authService = {
  signup: (data: SignupPayload) => api.post('/api/auth/signup', data),
  login:  (data: LoginPayload)  => api.post('/api/auth/login', data),
  me:     ()                    => api.get('/api/auth/me'),
  logout: () => { localStorage.removeItem('va_token'); },
};
