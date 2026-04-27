import { create } from 'zustand';
import type { Agent, CreateAgentPayload } from '@/types/agent.types';

interface AgentStore {
  agents: Agent[];
  currentAgent: Partial<Agent & { leads_count: number }> | null;
  draftCampaign: Partial<CreateAgentPayload & { leads_count?: number; leads_source?: string }>;
  setAgents:       (agents: Agent[]) => void;
  setCurrentAgent: (agent: Partial<Agent> | null) => void;
  setDraftCampaign:(d: Partial<CreateAgentPayload & { leads_count?: number; leads_source?: string }>) => void;
  clearDraft:      () => void;
}

export const useAgentStore = create<AgentStore>((set) => ({
  agents: [], currentAgent: null, draftCampaign: {},
  setAgents:       (agents) => set({ agents }),
  setCurrentAgent: (agent)  => set({ currentAgent: agent }),
  setDraftCampaign:(d)      => set(s => ({ draftCampaign: { ...s.draftCampaign, ...d } })),
  clearDraft:      ()       => set({ draftCampaign: {}, currentAgent: null }),
}));
