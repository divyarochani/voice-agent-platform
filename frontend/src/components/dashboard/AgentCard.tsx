import { Agent } from '@/types/agent.types';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { initials } from '@/utils/formatters';

interface Props { 
  agent: Agent & { leads_count?: number; interested_count?: number }; 
  onLaunch: () => void; 
  onPause: () => void;
  onDetails: () => void; 
}

const statusVariant: Record<string,'blue'|'green'|'amber'|'red'|'gray'> = {
  pending:'blue', ready:'teal' as any, running:'green', paused:'amber', completed:'gray',
};

export function AgentCard({ agent, onLaunch, onPause, onDetails }: Props) {
  const pct = agent.leads_count ? Math.round(((agent.interested_count||0)/agent.leads_count)*100) : 0;
  
  const canLaunch = agent.status === 'ready' || agent.status === 'pending';
  const canPause = agent.status === 'running';
  const canResume = agent.status === 'paused';
  
  return (
    <div className="bg-white border border-border rounded-lg p-5 shadow-sm hover:shadow-md hover:border-border-2 hover:-translate-y-0.5 transition-all duration-200 cursor-pointer">
      <div className="flex items-center gap-3 mb-4">
        <div className="w-11 h-11 rounded-[12px] bg-gradient-to-br from-primary to-violet-DEFAULT flex items-center justify-center text-white text-lg shadow-[0_4px_12px_rgba(37,99,235,.2)] flex-shrink-0">🤖</div>
        <div className="flex-1 min-w-0">
          <div className="text-[14px] font-extrabold text-text truncate">{agent.agent_id}</div>
          <div className="text-[11px] text-text-3 mt-0.5 truncate">{agent.campaign_name} · {agent.language}</div>
        </div>
        <Badge variant={statusVariant[agent.status]||'gray'} dot={agent.status==='running'}>
          {agent.status.charAt(0).toUpperCase()+agent.status.slice(1)}
        </Badge>
      </div>
      <div className="grid grid-cols-3 gap-2 mb-4">
        {[['📞', agent.leads_count||0, 'Leads'], ['✅', agent.interested_count||0, 'Interested'], ['🎙', agent.voice_engine==='azure_speech'?'Azure':'TTS', 'Voice']].map(([icon,val,lbl]) => (
          <div key={String(lbl)} className="bg-bg border border-border rounded-[10px] p-2.5 text-center">
            <div className="text-[17px] font-extrabold text-primary">{val}</div>
            <div className="text-[10px] text-text-3 font-semibold mt-0.5">{lbl}</div>
          </div>
        ))}
      </div>
      {(agent.status==='running' || agent.status==='paused') && (
        <div className="mb-4">
          <ProgressBar value={pct} size="sm"/>
          <div className="text-[10px] text-text-3 mt-1">{pct}% called</div>
        </div>
      )}
      <div className="flex gap-2">
        <Button variant="ghost" size="sm" fullWidth onClick={onDetails}>Details</Button>
        
        {canLaunch && (
          <Button variant="primary" size="sm" fullWidth onClick={onLaunch}>
            ▶ Launch
          </Button>
        )}
        
        {canPause && (
          <Button variant="warning" size="sm" fullWidth onClick={onPause}>
            ⏸ Pause
          </Button>
        )}
        
        {canResume && (
          <Button variant="primary" size="sm" fullWidth onClick={onPause}>
            ▶ Resume
          </Button>
        )}
        
        {agent.status === 'completed' && (
          <Button variant="gray" size="sm" fullWidth disabled>
            ✓ Completed
          </Button>
        )}
      </div>
    </div>
  );
}
