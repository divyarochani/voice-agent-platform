import { useNavigate } from 'react-router-dom';

interface Props { bizName: string; agentCount: number; todayCalls: number; }

export function DashboardHero({ bizName, agentCount, todayCalls }: Props) {
  const nav = useNavigate();
  return (
    <div className="relative overflow-hidden rounded-xl bg-gradient-to-br from-primary to-violet-DEFAULT p-7 mb-6 text-white">
      <div className="absolute -top-10 -right-10 w-52 h-52 rounded-full bg-white/[.06]"/>
      <div className="absolute -bottom-16 left-1/3 w-44 h-44 rounded-full bg-white/[.04]"/>
      <div className="relative z-10">
        <div className="text-[11px] font-bold uppercase tracking-[.08em] text-white/70 mb-1.5">Welcome back</div>
        <h1 className="text-[26px] font-extrabold tracking-[-0.5px] mb-1.5">{bizName || 'Your Business'}</h1>
        <p className="text-white/75 text-[14px] mb-5">{agentCount} agent{agentCount!==1?'s':''} ready · {todayCalls} calls made today</p>
        <button onClick={()=>nav('/agents/new/step1')}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-[13px] font-bold bg-white/[.15] text-white border border-white/25 backdrop-blur-sm hover:bg-white/25 transition-all duration-200">
          + Create New Agent
        </button>
      </div>
    </div>
  );
}
