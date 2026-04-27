import { create } from 'zustand';
import type { LiveCallUpdate } from '@/types/call.types';
import type { Lead } from '@/types/lead.types';

interface CallStore {
  isLive:      boolean;
  currentCall: LiveCallUpdate | null;
  transcript:  string[];
  queue:       Lead[];
  stats:       { total: number; called: number; interested: number; not_interested: number; callback: number; no_answer: number };
  setLive:        (v: boolean) => void;
  setCurrentCall: (c: LiveCallUpdate | null) => void;
  addTranscript:  (line: string) => void;
  setQueue:       (q: Lead[]) => void;
  updateStats:    (outcome: string) => void;
  reset:          () => void;
}

const defaultStats = { total: 0, called: 0, interested: 0, not_interested: 0, callback: 0, no_answer: 0 };

export const useCallStore = create<CallStore>((set) => ({
  isLive: false, currentCall: null, transcript: [], queue: [], stats: defaultStats,
  setLive:        (v) => set({ isLive: v }),
  setCurrentCall: (c) => set({ currentCall: c, transcript: [] }),
  addTranscript:  (l) => set(s => ({ transcript: [...s.transcript, l] })),
  setQueue:       (q) => set({ queue: q }),
  updateStats:    (o) => set(s => ({
    stats: { ...s.stats, called: s.stats.called+1,
      interested:    o==='interested'    ? s.stats.interested+1    : s.stats.interested,
      not_interested:o==='not_interested'? s.stats.not_interested+1: s.stats.not_interested,
      callback:      o==='callback'      ? s.stats.callback+1      : s.stats.callback,
      no_answer:     o==='no_answer'     ? s.stats.no_answer+1     : s.stats.no_answer,
    }
  })),
  reset: () => set({ isLive: false, currentCall: null, transcript: [], queue: [], stats: defaultStats }),
}));
