import { clsx } from 'clsx';
interface Props { value: number; max?: number; color?: string; className?: string; size?: 'sm'|'md'; }

export function ProgressBar({ value, max=100, color='bg-gradient-to-r from-primary to-violet-DEFAULT', size='md', className }: Props) {
  const pct = Math.min(100, Math.round((value/max)*100));
  return (
    <div className={clsx('w-full bg-bg-2 rounded-full overflow-hidden', size==='sm'?'h-1.5':'h-[6px]', className)}>
      <div className={clsx('h-full rounded-full transition-all duration-700 ease-[cubic-bezier(.22,1,.36,1)]', color)} style={{width:`${pct}%`}}/>
    </div>
  );
}
