import { ReactNode, HTMLAttributes } from 'react';
import { clsx } from 'clsx';

interface Props extends HTMLAttributes<HTMLDivElement> { children: ReactNode; hover?: boolean; glow?: 'blue'|'green'; }

export function Card({ children, hover=true, glow, className, ...rest }: Props) {
  return (
    <div className={clsx('card', hover&&'hover:shadow-md hover:border-border-2 hover:-translate-y-0.5',
      glow==='blue'&&'border-primary-mid shadow-[0_0_0_3px_rgba(37,99,235,.06)]',
      glow==='green'&&'border-emerald-200 shadow-[0_0_0_3px_rgba(5,150,105,.06)]',
      className)} {...rest}>
      {children}
    </div>
  );
}
