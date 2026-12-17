import { useState } from 'react'
import { motion } from 'framer-motion'
import { ChevronLeft, ChevronRight, LogOut, User } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import Logo from './Logo'
import { useAuth } from '../auth'

/** Menyu tugmasi (sidebar uchun). Tanlangan bo'limda indikator layoutId bilan siljib o'tadi. */
function SideButton({ item, active, open, onSelect }) {
  const { id, label, icon: Icon } = item
  const on = active === id
  return (
    <button onClick={() => onSelect(id)} title={label} aria-current={on}
      className={`relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition-colors ${on ? 'text-forest' : 'text-white/75 hover:bg-white/10 hover:text-white'} ${open ? '' : 'justify-center'}`}>
      {on && <motion.span layoutId="side-indicator" className="absolute inset-0 rounded-xl bg-gradient-to-r from-[#DCFCE7] to-[#BBF7D0] shadow-md shadow-black/20"
        transition={{ type: 'spring', stiffness: 420, damping: 36 }} />}
      <span className="relative shrink-0"><Icon size={20} />{item.badge > 0 && <i className="absolute -right-1 -top-1 h-2.5 w-2.5 rounded-full bg-bad ring-2 ring-forest" />}</span>
      <span className={open ? 'relative min-w-0 flex-1 truncate text-left' : 'sr-only'}>{label}</span>
      {open && item.badge > 0 && <span className="relative rounded-full bg-bad px-1.5 text-[11px] font-bold leading-5 text-white">{item.badge}</span>}
    </button>
  )
}

/** Panel qobig'i: chapda yig'iladigan to'q yashil sidebar (pastida footerItems, masalan Profil), mobilda pastki menyu,
 * yuqorida ism (bosilsa profil) + chiqish. */
export default function PanelLayout({ items, footerItems = [], active, onSelect, onProfile, wide = false, children }) {
  const { t } = useTranslation()
  const { me, logout } = useAuth()
  const [open, setOpen] = useState(true)
  const name = me?.full_name || '…'

  return (
    <div className="min-h-screen md:flex">
      <aside className={`sticky top-0 hidden h-screen shrink-0 flex-col bg-gradient-to-b from-[#14532D] via-[#124a28] to-[#0B2E18] p-3 text-white shadow-xl shadow-forest/20 transition-[width] duration-200 md:flex ${open ? 'w-60' : 'w-[68px]'}`}>
        <div className={`flex items-center py-2 ${open ? 'justify-between px-2' : 'flex-col gap-2'}`}>
          <Logo light size={open ? 38 : 36} name={open} />
          <button onClick={() => setOpen(!open)} aria-label={t('panel.collapse')} className="rounded-lg p-1.5 text-white/70 transition hover:bg-white/10 hover:text-white">
            {open ? <ChevronLeft size={18} /> : <ChevronRight size={18} />}
          </button>
        </div>
        <nav className="mt-4 flex flex-col gap-1">
          {items.map((item) => <SideButton key={item.id} item={item} active={active} open={open} onSelect={onSelect} />)}
        </nav>
        {footerItems.length > 0 && (
          <nav className="mt-auto flex flex-col gap-1 border-t border-white/10 pt-3">
            {footerItems.map((item) => <SideButton key={item.id} item={item} active={active} open={open} onSelect={onSelect} />)}
          </nav>
        )}
      </aside>

      <div className="min-w-0 flex-1 pb-20 md:pb-0">
        <header className="sticky top-0 z-20 flex items-center justify-between gap-2 border-b border-primary/15 bg-gradient-to-r from-primary-light/90 via-bg/90 to-bg/90 px-4 py-3 backdrop-blur md:px-8">
          <div className="md:hidden"><Logo size={32} /></div>
          <p className="hidden truncate text-sm font-semibold text-brand md:block">{me?.farm_name || me?.district_name || ''}</p>
          <div className="flex min-w-0 items-center gap-2 sm:gap-3">
            {onProfile ? (
              <button onClick={onProfile} title={t('panel.openProfile')} aria-label={t('panel.openProfile')}
                className="flex min-w-0 items-center gap-2 rounded-xl px-2 py-1.5 text-sm font-semibold transition hover:bg-primary/10">
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-gradient-to-br from-primary to-forest text-white"><User size={15} /></span>
                <span className="hidden max-w-[30vw] truncate min-[420px]:inline sm:max-w-[16rem]">{name}</span>
              </button>
            ) : <span className="max-w-[40vw] truncate text-sm font-semibold">{name}</span>}
            <button onClick={logout} className="btn-ghost !px-3 !py-2" aria-label={t('panel.logout')}><LogOut size={16} /><span className="hidden sm:inline">{t('panel.logout')}</span></button>
          </div>
        </header>
        <main className={`mx-auto px-4 py-6 md:px-8 ${wide ? 'max-w-6xl' : 'max-w-5xl'}`}>{children}</main>
      </div>

      <nav className="fixed inset-x-0 bottom-0 z-30 flex overflow-x-auto bg-gradient-to-r from-[#14532D] to-[#0B2E18] text-white shadow-[0_-4px_16px_rgba(0,0,0,0.15)] md:hidden">
        {items.map(({ id, label, icon: Icon, badge }) => (
          <button key={id} onClick={() => onSelect(id)} aria-current={active === id}
            className={`relative flex min-w-0 flex-1 flex-col items-center gap-0.5 px-0.5 py-2 text-[10px] font-semibold ${items.length > 7 ? 'min-w-[68px]' : ''} ${active === id ? 'text-accent' : 'text-white/70'}`}>
            {active === id && <motion.span layoutId="bottom-indicator" className="absolute inset-x-3 top-0 h-0.5 rounded-full bg-accent" transition={{ type: 'spring', stiffness: 420, damping: 36 }} />}
            <span className="relative"><Icon size={20} />{badge > 0 && <i className="absolute -right-1.5 -top-0.5 h-2.5 w-2.5 rounded-full bg-bad ring-2 ring-forest" />}</span>
            <span className="w-full truncate text-center">{label}</span>
          </button>
        ))}
      </nav>
    </div>
  )
}
