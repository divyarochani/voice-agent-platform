import { forwardRef, ButtonHTMLAttributes } from 'react';
import { clsx } from 'clsx';

interface Props extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary'|'ghost'|'ghost-blue'|'success'|'warning'|'danger';
  size?: 'sm'|'md'|'lg'; loading?: boolean; fullWidth?: boolean;
}

export const Button = forwardRef<HTMLButtonElement, Props>(({
  variant='primary', size='md', loading, fullWidth, children, className, disabled, ...rest
}, ref) => {
  const base = 'inline-flex items-center justify-center gap-2 font-semibold cursor-pointer border-none rounded-lg transition-all duration-200 select-none disabled:opacity-60 disabled:cursor-not-allowed disabled:transform-none';
  const sizes = { 
    sm: 'px-3 py-2 text-sm', 
    md: 'px-4 py-2 text-sm', 
    lg: 'px-6 py-3 text-base' 
  };
  const variants = {
    primary: 'bg-blue-600 text-white shadow-lg hover:bg-blue-700 hover:shadow-xl hover:-translate-y-0.5 active:scale-95',
    ghost: 'bg-transparent border border-gray-300 text-gray-700 hover:border-gray-400 hover:text-gray-900 hover:bg-gray-50',
    'ghost-blue': 'bg-transparent border border-blue-200 text-blue-600 hover:bg-blue-50',
    success: 'bg-green-600 text-white shadow-lg hover:bg-green-700 hover:-translate-y-0.5',
    warning: 'bg-yellow-600 text-white hover:bg-yellow-700 hover:-translate-y-0.5',
    danger: 'bg-red-600 text-white hover:bg-red-700 hover:-translate-y-0.5',
  };
  
  return (
    <button 
      ref={ref} 
      disabled={disabled||loading} 
      className={clsx(base, sizes[size], variants[variant], fullWidth&&'w-full', className)} 
      {...rest}
    >
      {loading && (
        <svg className="animate-spin w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2}>
          <path d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" opacity={0.2}/>
          <path d="M21 12a9 9 0 00-9-9"/>
        </svg>
      )}
      {children}
    </button>
  );
});
