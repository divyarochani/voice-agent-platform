import { ReactNode } from 'react';
import { Navbar } from './Navbar';
import { clsx } from 'clsx';

interface Props { children: ReactNode; className?: string; noNav?: boolean; fullWidth?: boolean; }

export function PageWrapper({ children, className, noNav, fullWidth }: Props) {
  return (
    <div className="min-h-screen bg-bg">
      {!noNav && <Navbar />}
      <main className={clsx(!noNav&&'pt-[60px]', !fullWidth&&'max-w-[1140px] mx-auto px-8 py-10', 'animate-fade-up', className)}>
        {children}
      </main>
    </div>
  );
}
