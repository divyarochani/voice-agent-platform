/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      colors: {
        primary: { 
          DEFAULT: '#2563EB', 
          dark: '#1D4ED8', 
          light: '#EFF4FF', 
          mid: '#DBEAFE' 
        },
        violet: { 
          DEFAULT: '#7C3AED', 
          light: '#F5F3FF' 
        },
        teal: { 
          DEFAULT: '#0891B2', 
          light: '#ECFEFF' 
        },
        success: { 
          DEFAULT: '#059669', 
          light: '#ECFDF5' 
        },
        warning: { 
          DEFAULT: '#D97706', 
          light: '#FFFBEB' 
        },
        danger: { 
          DEFAULT: '#DC2626', 
          light: '#FEF2F2' 
        },
        text: { 
          DEFAULT: '#0F1623', 
          2: '#4A5568', 
          3: '#8896AD' 
        },
        border: { 
          DEFAULT: '#E4E8F0', 
          2: '#CDD4E4' 
        },
        surface: '#FFFFFF',
        bg: { 
          DEFAULT: '#F7F8FC', 
          2: '#F0F2F8' 
        },
      },
      boxShadow: {
        sm: '0 1px 3px rgba(15,22,35,.06), 0 1px 2px rgba(15,22,35,.04)',
        md: '0 4px 16px rgba(15,22,35,.08), 0 1px 4px rgba(15,22,35,.04)',
        lg: '0 12px 40px rgba(15,22,35,.10), 0 4px 12px rgba(15,22,35,.06)',
        xl: '0 24px 64px rgba(15,22,35,.12), 0 8px 24px rgba(15,22,35,.08)',
        btn: '0 2px 8px rgba(37,99,235,.25)',
        'btn-hover': '0 4px 16px rgba(37,99,235,.3)',
      },
      borderRadius: {
        DEFAULT: '8px', 
        md: '12px', 
        lg: '16px', 
        xl: '20px',
      },
      animation: {
        'pulse-dot': 'pulseDot 1.2s ease-in-out infinite',
        'ring': 'ring 2s linear infinite',
        'wave': 'wave 0.9s ease-in-out infinite',
        'spin-slow': 'spin 0.8s linear infinite',
        'fade-up': 'fadeUp 0.38s cubic-bezier(.22,1,.36,1)',
        'count-up': 'countUp 1s ease-out',
      },
      keyframes: {
        pulseDot: { 
          '0%,100%': { opacity: 1, transform: 'scale(1)' }, 
          '50%': { opacity: 0.4, transform: 'scale(0.8)' } 
        },
        ring: { 
          '0%': { transform: 'scale(0.9)', opacity: 0.5 }, 
          '100%': { transform: 'scale(1.35)', opacity: 0 } 
        },
        wave: { 
          '0%,100%': { transform: 'scaleY(0.25)', opacity: 0.35 }, 
          '50%': { transform: 'scaleY(1)', opacity: 1 } 
        },
        fadeUp: { 
          from: { opacity: 0, transform: 'translateY(16px)' }, 
          to: { opacity: 1, transform: 'translateY(0)' } 
        },
        countUp: { 
          from: { opacity: 0 }, 
          to: { opacity: 1 } 
        },
      },
    },
  },
  plugins: [],
}
