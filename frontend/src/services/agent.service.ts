import api from './api';
import type { CreateAgentPayload } from '@/types/agent.types';

export const agentService = {
  create:   (data: CreateAgentPayload) => api.post('/api/agents', data),
  list:     ()                          => api.get('/api/agents'),
  get:      (id: string)               => api.get(`/api/agents/${id}`),
  launch:   (id: string)               => api.put(`/api/agents/${id}/launch`),
  pause:    (id: string)               => api.put(`/api/agents/${id}/pause`),
  stats:    (id: string)               => api.get(`/api/agents/${id}/stats`),
  delete:   (id: string)               => api.delete(`/api/agents/${id}`),
};
