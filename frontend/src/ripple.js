/** Barcha .btn tugmalarida bosilganda yumshoq ripple (harakat o'chiq bo'lsa ishlamaydi). */
export function initRipple() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  document.addEventListener('pointerdown', (e) => {
    const el = e.target.closest?.('.btn')
    if (!el || el.disabled) return
    const r = el.getBoundingClientRect()
    const size = Math.max(r.width, r.height)
    const dot = document.createElement('span')
    dot.className = 'ripple-dot'
    Object.assign(dot.style, { width: `${size}px`, height: `${size}px`, left: `${e.clientX - r.left - size / 2}px`, top: `${e.clientY - r.top - size / 2}px` })
    el.appendChild(dot)
    setTimeout(() => dot.remove(), 520)
  })
}
