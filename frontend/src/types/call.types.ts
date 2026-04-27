export type CallStatus = 'initiated'|'ringing'|'in-progress'|'completed'|'failed';
export interface CallLog {
  _id: string; lead_id: string; agent_id: string; user_id: string;
  twilio_call_sid: string; direction: 'outbound'; status: CallStatus;
  duration: number; recording_url?: string; transcript?: string;
  outcome?: string; created_at: string;
}
export interface LiveCallUpdate {
  agent_id: string; lead_id: string; lead_name: string; lead_phone: string;
  status: CallStatus; transcript_chunk?: string; duration?: number; outcome?: string;
}
