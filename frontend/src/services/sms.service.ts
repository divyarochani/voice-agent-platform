import api from './api';

export const smsService = {
  // Send SMS follow-up messages to leads who didn't answer
  sendFollowUp: (agentId: string) => {
    return api.post(`/api/sms/send-follow-up/${agentId}`);
  },

  // Get SMS status for an agent
  getStatus: (agentId: string) => {
    return api.get(`/api/sms/status/${agentId}`);
  },

  // Send hybrid WhatsApp + SMS follow-up (try WhatsApp first, fallback to SMS)
  sendHybridFollowUp: (agentId: string) => {
    return api.post(`/api/sms/send-hybrid/${agentId}`);
  }
};