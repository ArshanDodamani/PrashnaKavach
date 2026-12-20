/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        page: '#F4F6FA',
        card: '#FFFFFF',
        navy: {
          900: '#0F1A2A',
          DEFAULT: '#192B45', // Primary text
          text: '#192B45',
          700: '#233A5E',
          600: '#334E75',
          500: '#476591',
        },
        slate: {
          subtle: '#F8FAFC',
          border: '#E2E8F0', // Borders
          muted: '#64748B',  // Secondary text
          light: '#94A3B8',
        },
        brand: {
          DEFAULT: '#465CC8', // Primary actions
          hover: '#3A4EB0',
          active: '#304299',
          light: '#EEF2FF',
          border: '#C7D2FE',
          subtle: '#F5F7FF',
        },
        teal: {
          brand: '#168477', // Secondary accent (security/verified)
          hover: '#126C62',
          light: '#E6F5F3',
          border: '#A7DCD6',
          text: '#0F5C53',
        },
        amber: {
          brand: '#D99532', // Warning
          light: '#FDF6EC',
          border: '#F5D6A5',
          text: '#9A6318',
        },
        danger: {
          brand: '#C44747', // Muted red (errors / leaks)
          hover: '#A83838',
          light: '#FDF2F2',
          border: '#F5C2C2',
          text: '#8F2828',
        }
      },
      fontFamily: {
        serif: ['"Instrument Serif"', '"EB Garamond"', 'Georgia', 'serif'],
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', 'monospace'],
      },
      boxShadow: {
        subtle: '0 1px 3px 0 rgba(25, 43, 69, 0.04), 0 1px 2px -1px rgba(25, 43, 69, 0.03)',
        card: '0 1px 4px 0 rgba(25, 43, 69, 0.06)',
        dropdown: '0 4px 16px -2px rgba(25, 43, 69, 0.08), 0 2px 6px -2px rgba(25, 43, 69, 0.04)',
      }
    },
  },
  plugins: [],
}
