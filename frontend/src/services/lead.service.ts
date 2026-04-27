import api from './api';
import type { ScrapePayload } from '@/types/lead.types';

export const leadService = {
  scrape:           (data: ScrapePayload)   => api.post('/api/leads/scrape', data),
  pollTask:         (taskId: string)        => api.get(`/api/leads/scrape/${taskId}`),
  upload:           (formData: FormData)    => api.post('/api/leads/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } }),
  byAgent:          (agentId: string)       => api.get(`/api/leads/${agentId}`),
  fixCallingStatus: ()                      => api.post('/api/leads/fix-calling-status'),
  callAgain:        (agentId: string)       => api.post(`/api/leads/call-again/${agentId}`),
};
