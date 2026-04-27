import api from './api';

export const surveyService = {
  // Generate survey questions for an agent
  generate: (agentId: string) => 
    api.post(`/api/survey/generate/${agentId}`),
  
  // Get existing survey template
  getTemplate: (agentId: string) => 
    api.get(`/api/survey/template/${agentId}`),
  
  // Send survey to interested leads
  sendToLeads: (agentId: string) => 
    api.post(`/api/survey/send/${agentId}`),
  
  // Get survey status
  getStatus: (agentId: string) => 
    api.get(`/api/survey/status/${agentId}`),
  
  // Get survey responses
  getResponses: (agentId: string) => 
    api.get(`/api/survey/responses/${agentId}`),
  
  // Save survey response (webhook)
  saveResponse: (data: any) => 
    api.post('/api/survey/response', data)
};
