import api from './api';
import type { BusinessProfile } from '@/types/business.types';

export const businessService = {
  save:    (data: Partial<BusinessProfile>) => api.post('/api/business/profile', data),
  get:     ()                               => api.get('/api/business/profile'),
  update:  (data: Partial<BusinessProfile>) => api.put('/api/business/profile', data),
  upload:  (formData: FormData)             => api.post('/api/business/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } }),
};
