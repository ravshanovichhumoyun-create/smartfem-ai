import { useState } from 'react'
import { ChevronLeft, ChevronRight, LogOut } from 'lucide-react'
import Logo from './Logo'
import { useAuth } from '../auth'

/** Panel qobig'i: chapda yig'iladigan sidebar, mobilda pastki menyu, yuqorida ism + chiqish. */
export default function PanelLayout({ items, active, onSelect, children }) {
  const { me, logout } = useAuth()
  const [open, setOpen] = useState(true)

  return (
    <div className="min-h-screen md:flex">
      <aside className={`sticky top-0 hidden h-screen shrink-0 flex-col border-r border-black/5 bg-surface p-3 transition-[width] duration-200 md:flex ${open ? 'w-56' : 'w-[68px]'}`}>
        <div className={`flex items-center py-2 ${open ? 'justify-between px-2' : 'justify-center'}`}>
          {open && <Logo />}
          <button onClick={() => setOpen(!open)} aria-label="Menyuni yig'ish" className="rounded-lg p-1.5 text-muted hover:bg-black/5">
            {open ? <ChevronLeft size={18} /> : <ChevronRight size={18} />}
          </button>
        </div>
        <nav className="mt-4 flex flex-col gap-1">
          {items.map(({ id, label, icon: Icon }) => (
            <button key={id} onClick={() => onSelect(id)} title={label} aria-current={active === id}
              className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${active === id ? 'bg-primary-light text-primary' : 'text-muted hover:bg-black/5'} ${open ? '' : 'justify-center'}`}>
              <Icon size={20} className="shrink-0" />{open && label}
            </button>
          ))}
        </nav>
      </aside>

      <div className="min-w-0 flex-1 pb-20 md:pb-0">
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-black/5 bg-bg/90 px-4 py-3 backdrop-blur md:px-8">
          <div className="md:hidden"><Logo /></div>
          <p className="hidden text-sm text-muted md:block">{me?.farm_name || me?.district_name || ''}</p>
          <div className="flex items-center gap-3">
            <span className="max-w-[40vw] truncate text-sm font-semibold">{me?.full_name || '…'}</span>
            <button onClick={logout} className="btn-ghost !px-3 !py-2"><LogOut size={16} /><span className="hidden sm:inline">Chiqish</span></button>
          </div>
        </header>
        <main className="mx-auto max-w-5xl px-4 py-6 md:px-8">{children}</main>
      </div>

      <nav className="fixed inset-x-0 bottom-0 z-30 flex border-t border-black/5 bg-surface md:hidden">
        {items.map(({ id, label, icon: Icon }) => (
          <button key={id} onClick={() => onSelect(id)} aria-current={active === id}
            className={`flex flex-1 flex-col items-center gap-0.5 py-2 text-[10px] font-semibold ${active === id ? 'text-primary' : 'text-muted'}`}>
            <Icon size={20} />{label}
          </button>
        ))}
      </nav>
    </div>
  )
}
