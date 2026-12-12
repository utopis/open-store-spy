/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      colors: {
        obsidian: {
          950: '#0b0b0f',
          900: '#111118',
          850: '#161620',
          800: '#1d1d29',
          700: '#272736',
        },
        accent: {
          DEFAULT: '#7c5cff',
          hover: '#6a47f5',
          soft: 'rgba(124, 92, 255, 0.14)',
        },
      },
    },
  },
  plugins: [],
};
