import api from './api';

export interface BusinessAnswer {
  questionId: number;
  answer: string;
}

export interface BusinessQuestion {
  id: number;
  question: string;
  placeholder: string;
  category: string;
}

export interface BusinessQuestionnaireCreate {
  answers: BusinessAnswer[];
}

export interface BusinessQuestionnaireResponse {
  id: string;
  userId: string;
  businessId?: string;
  answers: BusinessAnswer[];
  completedAt: string;
  createdAt: string;
  
  // AI Analysis Results
  industryCategory?: string;
  targetMarketSummary?: string;
  keyChallenges?: string[];
  recommendedAgentTypes?: string[];
  businessSizeEstimate?: string;
  salesMaturity?: string;
  priorityUseCases?: string[];
  estimatedMonthlyLeads?: string;
  automationReadiness?: string;
  keyValuePropositions?: string[];
  competitiveAdvantages?: string[];
  
  // SWOT Analysis
  swotStrengths?: string[];
  swotWeaknesses?: string[];
  swotOpportunities?: string[];
  swotThreats?: string[];
}

export interface QuestionsResponse {
  questions: BusinessQuestion[];
}

class QuestionnaireService {
  async getQuestions(): Promise<BusinessQuestion[]> {
    try {
      const response = await api.get<QuestionsResponse>('/business-questionnaire/questions');
      return response.data.questions;
    } catch (error) {
      console.error('Error fetching questions:', error);
      throw error;
    }
  }

  async submitQuestionnaire(data: BusinessQuestionnaireCreate): Promise<BusinessQuestionnaireResponse> {
    try {
      const response = await api.post<BusinessQuestionnaireResponse>('/business-questionnaire/', data);
      return response.data;
    } catch (error) {
      console.error('Error submitting questionnaire:', error);
      throw error;
    }
  }

  async getUserQuestionnaire(): Promise<BusinessQuestionnaireResponse | null> {
    try {
      const response = await api.get<BusinessQuestionnaireResponse>('/business-questionnaire/');
      return response.data;
    } catch (error: any) {
      if (error.response?.status === 404) {
        return null; // No questionnaire found
      }
      console.error('Error fetching user questionnaire:', error);
      throw error;
    }
  }

  async updateQuestionnaire(data: BusinessQuestionnaireCreate): Promise<BusinessQuestionnaireResponse> {
    try {
      const response = await api.put<BusinessQuestionnaireResponse>('/business-questionnaire/', data);
      return response.data;
    } catch (error) {
      console.error('Error updating questionnaire:', error);
      throw error;
    }
  }

  // Helper method to format agent type recommendations for display
  formatAgentTypeRecommendations(agentTypes: string[]): string[] {
    const typeMap: Record<string, string> = {
      'lead_qualification': 'Lead Qualification Agent',
      'appointment_setting': 'Appointment Setting Agent',
      'follow_up_nurturing': 'Follow-up & Nurturing Agent',
      'customer_support': '24/7 Customer Support Agent',
      'sales_outreach': 'Sales Outreach Agent',
      'event_promotion': 'Event Promotion Agent',
      'feedback_collection': 'Feedback Collection Agent'
    };

    return agentTypes.map(type => typeMap[type] || type);
  }

  // Helper method to get automation readiness description
  getAutomationReadinessDescription(level: string): string {
    const descriptions: Record<string, string> = {
      'low': 'Your business may benefit from starting with simple automation and gradually expanding.',
      'medium': 'Your business is well-positioned to implement AI voice agents with good success potential.',
      'high': 'Your business is ready for advanced AI automation and can maximize the benefits immediately.'
    };

    return descriptions[level] || 'Assessment pending';
  }
}

export const questionnaireService = new QuestionnaireService();