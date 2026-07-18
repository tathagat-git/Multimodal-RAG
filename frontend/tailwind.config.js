/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      // Custom palette for this project instead of default Tailwind colors -
      // a teal "grounding" accent (the idea of an answer being anchored to a
      // real source) plus an amber accent for scores/highlights.
      colors: {
        ink: '#171A21',
        paper: '#F6F6F3',
        panel: '#FFFFFF',
        line: '#E4E4E0',
        muted: '#6B7076',
        grounded: {
          50: '#EDFBF7',
          100: '#D2F5EC',
          400: '#1FAE8F',
          500: '#128A70',
          600: '#0D6D59',
        },
        signal: {
          400: '#F0A63A',
          500: '#DB8B1E',
        },
        sidebar: '#12151B',
      },
      fontFamily: {
        sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      borderRadius: {
        xl: '10px',
      },
    },
  },
  plugins: [],
}
