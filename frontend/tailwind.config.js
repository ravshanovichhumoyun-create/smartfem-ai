/** Ranglar CLAUDE.md 9.1 bo'yicha. Yorug' va qorong'i qiymatlar CSS o'zgaruvchilarda (src/index.css). */
const v = (name) => `rgb(var(--c-${name}) / <alpha-value>)`

export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        primary: { DEFAULT: '#1F7A4D', light: v('primary-light') },
        brand: v('brand'), // yashil matn: qorong'i rejimda ochroq
        accent: '#F2A93B',
        bg: v('bg'),
        surface: v('surface'),
        text: v('text'),
        muted: v('muted'),
        ink: v('ink'), // yupqa chiziq va fon qatlamlari (yorug'da qora, qorong'ida oq)
        ok: '#22A06B',
        warn: '#E8A317',
        bad: '#D64545',
      },
      fontFamily: { sans: ['Manrope', 'Inter', 'system-ui', 'sans-serif'] },
    },
  },
  plugins: [],
}
