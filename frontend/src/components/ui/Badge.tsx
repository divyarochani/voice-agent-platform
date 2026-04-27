import { ReactNode } from 'react';
import { clsx } from 'clsx';

type Variant = 'blue'|'green'|'amber'|'red'|'teal'|'violet'|'gray';
interface Props { variant?: Variant; children: ReactNode; dot?: boolean; className?: string; }

const map: Record<Variant,string> = {
  blue:'tag-blue', green:'tag-green', amber:'tag-amber',
  red:'tag-red', teal:'tag-teal', violet:'tag-violet', gray:'tag-gray',
};

export function Badge({ variant='blue', children, dot, className }: Props) {
  return (
    <span className={clsx('tag', map[variant], className)}>
      {dot && <span className="w-1.5 h-1.5 rounded-full bg-current animate-pulse-dot"/>}
      {children}
    </span>
  );
}
