import api from './api';

export const emailService = {
  // Send email follow-up messages to leads who didn't answer
  sendFollowUp: (agentId: string) => {
    return api.post(`/api/email/send-follow-up/${agentId}`);
  },

  // Get email status for an agent
  getStatus: (agentId: string) => {
    return api.get(`/api/email/status/${agentId}`);
  },

  // Send email campaign to all leads with email addresses
  sendCampaign: (agentId: string) => {
    return api.post(`/api/email/send-campaign/${agentId}`);
  },

  // Get email campaign status for an agent
  getCampaignStatus: (agentId: string) => {
    return api.get(`/api/email/campaign-status/${agentId}`);
  }
};