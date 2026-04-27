import api from './api';

export const whatsappService = {
  // Send WhatsApp callback templates to leads who didn't answer
  sendCallbackTemplates: (agentId: string) => {
    return api.post(`/api/whatsapp/send-callback-templates/${agentId}`);
  },

  // Get WhatsApp callback status for an agent
  getCallbackStatus: (agentId: string) => {
    return api.get(`/api/whatsapp/callback-status/${agentId}`);
  },

  // Retry sending to failed leads
  sendToFailed: (agentId: string) => {
    return api.post(`/api/whatsapp/retry-failed/${agentId}`);
  },

  // Send regular WhatsApp follow-up messages
  sendFollowUp: (agentId: string) => {
    return api.post(`/api/whatsapp/send-follow-up/${agentId}`);
  },

  // Get regular WhatsApp status
  getStatus: (agentId: string) => {
    return api.get(`/api/whatsapp/status/${agentId}`);
  },

  // Send template messages (original functionality)
  sendTemplates: (agentId: string) => {
    return api.post(`/api/whatsapp/send-template/${agentId}`);
  },

  // Get template status (original functionality)
  getTemplateStatus: (agentId: string) => {
    return api.get(`/api/whatsapp/template-status/${agentId}`);
  }
};