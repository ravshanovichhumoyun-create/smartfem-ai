/** Ranglar CLAUDE.md 9.1 bo'yicha */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        primary: { DEFAULT: '#1F7A4D', light: '#E8F5EE' },
        accent: '#F2A93B',
        bg: '#F7F8F6',
        surface: '#FFFFFF',
        text: '#1C2421',
        muted: '#6B7570',
        ok: '#22A06B',
        warn: '#E8A317',
        bad: '#D64545',
      },
      fontFamily: { sans: ['Manrope', 'Inter', 'system-ui', 'sans-serif'] },
    },
  },
  plugins: [],
}
