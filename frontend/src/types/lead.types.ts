export type LeadStatus  = 'queued'|'calling'|'done'|'failed';
export type LeadOutcome = 'interested'|'not_interested'|'callback'|'no_answer'|'voicemail';
export type LeadSource  = 'google_maps'|'justdial'|'csv_upload'|'manual';
export interface Lead {
  _id: string; agent_id: string; user_id: string;
  name: string; phone: string; city: string; email?: string;
  source: LeadSource; status: LeadStatus; outcome?: LeadOutcome;
  call_duration?: string; transcript?: string; sentiment?: string;
  callback_time?: string; notes?: string; created_at: string; called_at?: string;
}
export interface ScrapePayload { query: string; source: string; max_count: number; agent_id: string; }
