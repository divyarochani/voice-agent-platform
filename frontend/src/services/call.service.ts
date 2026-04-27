import api from './api';

export const callService = {
  byAgent:    (agentId: string) => api.get(`/api/calls/${agentId}`),
  liveStatus: (agentId: string) => api.get(`/api/calls/${agentId}/live`),
  dashboard:  ()                => api.get('/api/dashboard'),
  
  // Live transcript endpoints
  getActiveTranscripts: () => api.get('/api/live-transcripts/active'),
  getCallTranscript: (callSid: string) => api.get(`/api/live-transcripts/call/${callSid}`),
  getAgentTranscripts: (agentId: string, hours: number = 24) => api.get(`/api/live-transcripts/agent/${agentId}?hours=${hours}`),
  getFullCallTranscript: (callSid: string) => api.get(`/api/live-transcripts/call/${callSid}/full`),
  getTranscriptStats: (hours: number = 24) => api.get(`/api/live-transcripts/stats?hours=${hours}`),
  endTranscriptSession: (callSid: string, outcome: string = 'completed') => api.post(`/api/live-transcripts/call/${callSid}/end`, { outcome }),
};
