import { useState } from 'react'
import { ChevronLeft, ChevronRight, LogOut, User } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import Logo from './Logo'
import { useAuth } from '../auth'

/** Menyu tugmasi (sidebar uchun). */
function SideButton({ item, active, open, onSelect }) {
  const { id, label, icon: Icon } = item
  return (
    <button onClick={() => onSelect(id)} title={label} aria-current={active === id}
      className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${active === id ? 'bg-primary-light text-brand' : 'text-muted hover:bg-ink/5'} ${open ? '' : 'justify-center'}`}>
      <Icon size={20} className="shrink-0" /><span className={open ? 'truncate' : 'sr-only'}>{label}</span>
    </button>
  )
}

/** Panel qobig'i: chapda yig'iladigan sidebar (pastida footerItems, masalan Profil), mobilda pastki menyu,
 * yuqorida ism (bosilsa profil) + chiqish. */
export default function PanelLayout({ items, footerItems = [], active, onSelect, onProfile, children }) {
  const { t } = useTranslation()
  const { me, logout } = useAuth()
  const [open, setOpen] = useState(true)
  const name = me?.full_name || '…'

  return (
    <div className="min-h-screen md:flex">
      <aside className={`sticky top-0 hidden h-screen shrink-0 flex-col border-r border-ink/5 bg-surface p-3 transition-[width] duration-200 md:flex ${open ? 'w-56' : 'w-[68px]'}`}>
        <div className={`flex items-center py-2 ${open ? 'justify-between px-2' : 'justify-center'}`}>
          {open && <Logo />}
          <button onClick={() => setOpen(!open)} aria-label={t('panel.collapse')} className="rounded-lg p-1.5 text-muted hover:bg-ink/5">
            {open ? <ChevronLeft size={18} /> : <ChevronRight size={18} />}
          </button>
        </div>
        <nav className="mt-4 flex flex-col gap-1">
          {items.map((item) => <SideButton key={item.id} item={item} active={active} open={open} onSelect={onSelect} />)}
        </nav>
        {footerItems.length > 0 && (
          <nav className="mt-auto flex flex-col gap-1 border-t border-ink/5 pt-3">
            {footerItems.map((item) => <SideButton key={item.id} item={item} active={active} open={open} onSelect={onSelect} />)}
          </nav>
        )}
      </aside>

      <div className="min-w-0 flex-1 pb-20 md:pb-0">
        <header className="sticky top-0 z-20 flex items-center justify-between gap-2 border-b border-ink/5 bg-bg/90 px-4 py-3 backdrop-blur md:px-8">
          <div className="md:hidden"><Logo /></div>
          <p className="hidden truncate text-sm text-muted md:block">{me?.farm_name || me?.district_name || ''}</p>
          <div className="flex min-w-0 items-center gap-2 sm:gap-3">
            {onProfile ? (
              <button onClick={onProfile} title={t('panel.openProfile')} aria-label={t('panel.openProfile')}
                className="flex min-w-0 items-center gap-2 rounded-xl px-2 py-1.5 text-sm font-semibold transition hover:bg-ink/5">
                <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-primary-light text-brand"><User size={15} /></span>
                <span className="max-w-[30vw] truncate sm:max-w-[16rem]">{name}</span>
              </button>
            ) : <span className="max-w-[40vw] truncate text-sm font-semibold">{name}</span>}
            <button onClick={logout} className="btn-ghost !px-3 !py-2" aria-label={t('panel.logout')}><LogOut size={16} /><span className="hidden sm:inline">{t('panel.logout')}</span></button>
          </div>
        </header>
        <main className="mx-auto max-w-5xl px-4 py-6 md:px-8">{children}</main>
      </div>

      <nav className="fixed inset-x-0 bottom-0 z-30 flex border-t border-ink/5 bg-surface md:hidden">
        {items.map(({ id, label, icon: Icon }) => (
          <button key={id} onClick={() => onSelect(id)} aria-current={active === id}
            className={`flex min-w-0 flex-1 flex-col items-center gap-0.5 px-0.5 py-2 text-[10px] font-semibold ${active === id ? 'text-brand' : 'text-muted'}`}>
            <Icon size={20} /><span className="w-full truncate text-center">{label}</span>
          </button>
        ))}
      </nav>
    </div>
  )
}
