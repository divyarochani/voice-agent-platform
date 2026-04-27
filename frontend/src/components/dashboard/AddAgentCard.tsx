import { useNavigate } from 'react-router-dom';

export function AddAgentCard() {
  const nav = useNavigate();
  return (
    <button onClick={()=>nav('/agents/new/step1')}
      className="bg-white border-2 border-dashed border-border-2 rounded-lg p-7 flex flex-col items-center justify-center gap-2.5 cursor-pointer transition-all duration-200 hover:border-primary hover:bg-primary-light hover:-translate-y-0.5 min-h-[185px] w-full text-center group">
      <div className="w-11 h-11 rounded-[12px] bg-primary-light border-[1.5px] border-primary-mid flex items-center justify-center text-xl group-hover:bg-primary group-hover:text-white transition-all duration-200">+</div>
      <div className="text-[14px] font-extrabold text-text-2 group-hover:text-primary transition-colors">Create New Agent</div>
      <div className="text-[12px] text-text-3">Define a campaign — AI does the rest</div>
    </button>
  );
}
