import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuthStore } from '@/store/authStore';
import { clsx } from 'clsx';

const steps = [
  { label:'Dashboard', path:'/dashboard' },
  { label:'New Agent', path:'/agents/new/step1' },
  { label:'Find Leads', path:'/agents/new/step2' },
  { label:'Agent Created', path:'/agents/new/step3' },
];

export function Navbar() {
  const { user, logout } = useAuthStore();
  const { pathname } = useLocation(); const nav = useNavigate();
  const stepIdx = steps.findIndex(s => pathname.startsWith(s.path));
  const isAgentFlow = pathname.includes('/agents/new');

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 h-[60px] flex items-center justify-between px-8 bg-white/90 backdrop-blur-xl border-b border-border">
      <Link to="/dashboard" className="flex items-center gap-2.5 no-underline">
        <div className="w-8 h-8 rounded-[10px] bg-gradient-to-br from-primary to-violet-DEFAULT flex items-center justify-center text-white text-base shadow-[0_4px_12px_rgba(37,99,235,.25)]">🎙</div>
        <span className="text-[16px] font-extrabold text-text">Voice<span className="text-primary">Agent</span> AI</span>
      </Link>

      {isAgentFlow && (
        <div className="flex items-center gap-1">
          {['Campaign Goal','Find Leads','Agent Created'].map((label, i) => {
            const active = pathname.includes(`step${i+1}`);
            const done   = stepIdx > i;
            return (
              <div key={i} className="flex items-center gap-1">
                {i>0 && <div className="w-5 h-px bg-border-2"/>}
                <button onClick={()=>nav(`/agents/new/step${i+1}`)}
                  className={clsx('flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition-all',
                    active&&'text-primary bg-primary-light border border-primary-mid',
                    done&&'text-success',
                    !active&&!done&&'text-text-3 hover:text-text-2 hover:bg-bg-2')}>
                  <span className={clsx('w-4 h-4 rounded-full border-[1.5px] flex items-center justify-center text-[9px] font-black',
                    active&&'bg-primary border-primary text-white',
                    done&&'bg-success border-success text-white',
                    !active&&!done&&'border-border-2')}>
                    {done ? '✓' : i+1}
                  </span>
                  {label}
                </button>
              </div>
            );
          })}
        </div>
      )}

      <div className="flex items-center gap-3">
        {user && <div className="text-[12px] text-text-3 font-medium hidden md:block">{user.business_name}</div>}
        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-primary to-violet-DEFAULT flex items-center justify-center text-white text-[11px] font-black">
          {user?.business_name?.charAt(0)?.toUpperCase() || 'U'}
        </div>
        <button onClick={()=>{logout();nav('/login');}} className="text-[12px] text-text-3 hover:text-danger transition-colors font-medium">Sign out</button>
      </div>
    </nav>
  );
}
