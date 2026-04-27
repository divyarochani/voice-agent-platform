import { ReactNode } from 'react';
import { clsx } from 'clsx';

interface Props { icon: string; value: string|number; label: string; delta?: string; deltaType?: 'up'|'neutral'; iconBg?: string; valueColor?: string; }

export function StatCard({ icon, value, label, delta, deltaType='up', iconBg='bg-primary-light', valueColor='text-primary' }: Props) {
  return (
    <div className="bg-white border border-border rounded-lg p-5 shadow-sm hover:shadow-md hover:border-border-2 transition-all duration-200">
      <div className={clsx('w-10 h-10 rounded-[10px] flex items-center justify-center text-lg mb-3.5', iconBg)}>{icon}</div>
      <div className={clsx('text-3xl font-extrabold tracking-[-0.5px] mb-0.5', valueColor)}>{value}</div>
      <div className="text-[11px] text-text-3 font-medium">{label}</div>
      {delta && <div className={clsx('inline-flex items-center gap-1 text-[10px] font-bold mt-1.5 px-1.5 py-0.5 rounded-full',
        deltaType==='up'?'bg-success-light text-success':'bg-bg-2 text-text-3')}>{delta}</div>}
    </div>
  );
}
