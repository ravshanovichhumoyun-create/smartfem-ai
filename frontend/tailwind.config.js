/** Ranglar CLAUDE.md 9.1 bo'yicha. Yorug' va qorong'i qiymatlar CSS o'zgaruvchilarda (src/index.css). */
const v = (name) => `rgb(var(--c-${name}) / <alpha-value>)`

export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        primary: { DEFAULT: '#1F7A4D', light: v('primary-light'), dark: '#14532D' },
        forest: '#14532D', // logodagi to'q yashil
        brand: v('brand'), // yashil matn: qorong'i rejimda ochroq
        accent: '#E8A93B', // oltin aksent (logodan)
        bg: v('bg'),
        surface: v('surface'),
        text: v('text'),
        muted: v('muted'),
        ink: v('ink'), // yupqa chiziq va fon qatlamlari (yorug'da qora, qorong'ida oq)
        income: '#1E8E5A', // kirim (yashil raqam)
        outgo: '#A8432E', // chiqim (qizil-jigarrang raqam)
        gold: '#B9811A', // kutilayotgan (oltin raqam)
        ok: '#22A06B',
        warn: '#E8A317',
        bad: '#D64545',
      },
      keyframes: {
        shimmer: { '100%': { transform: 'translateX(100%)' } },
        breathe: { '0%,100%': { transform: 'scale(1)' }, '50%': { transform: 'scale(1.05)' } },
        rise: { from: { opacity: 0, transform: 'translateY(10px)' }, to: { opacity: 1, transform: 'none' } },
        ripple: { to: { transform: 'scale(4)', opacity: 0 } },
      },
      animation: { breathe: 'breathe 4s ease-in-out infinite', ripple: 'ripple 500ms ease-out forwards' },
      fontFamily: { sans: ['Manrope', 'Inter', 'system-ui', 'sans-serif'] },
    },
  },
  plugins: [],
}
