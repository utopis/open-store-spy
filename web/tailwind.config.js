/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Geist', '-apple-system', 'BlinkMacSystemFont', 'SF Pro Text', 'system-ui', 'sans-serif'],
        serif: ['"Instrument Serif"', '"New York"', 'ui-serif', 'Georgia', 'serif'],
        mono: ['"Geist Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      colors: {
        alabaster: '#f8f9fb',
        canvas: '#f8f9fb',
        ink: '#111827',
        hairline: '#e4e7ec',
        obsidian: { 950: '#0d0f14', 900: '#111827', 850: '#181c24', 800: '#1f2430', 700: '#2d3444' },
        accent: { DEFAULT: '#d97706', hover: '#b45309', soft: '#fef3c7' },
      },
      boxShadow: {
        card: '0 1px 2px rgba(16, 24, 40, 0.05)',
      },
    },
  },
  plugins: [],
};
