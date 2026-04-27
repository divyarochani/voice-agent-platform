export type AgentStatus = 'pending'|'ready'|'running'|'paused'|'completed';
export type VoiceEngine = 'azure_speech'|'deepgram'|'openai_tts'|'elevenlabs';
export interface CallSchedule { start_time: string; end_time: string; timezone: string; }
export interface Agent {
  _id: string; agent_id: string; user_id: string;
  campaign_name: string; goal_text: string; script: string;
  language: string; tone: string; voice_engine: VoiceEngine;
  voice_id?: string;
  status: AgentStatus; total_leads: number; retry_count: number;
  fallback_channel: string; call_schedule: CallSchedule;
  created_at: string; launched_at?: string;
}
export interface AgentStats {
  total: number; called: number; interested: number;
  not_interested: number; callback: number; no_answer: number;
}
export interface CreateAgentPayload {
  campaign_name: string; goal_text: string;
  language: string; tone: string; voice_engine: VoiceEngine;
  voice_id?: string;
  script?: string;  // Add script field
}
