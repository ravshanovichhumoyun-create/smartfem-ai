import { Bell as BellIcon } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { usePoll } from '../hooks'

/** Sarlavhadagi qo'ng'iroqcha: yangi kelgan buyruq/e'lonlar (respublikada — muddati o'tgan buyruqlar) soni. */
export default function Bell({ onClick }) {
  const { t } = useTranslation()
  const { data } = usePoll('/api/directives/unread-count')
  const n = data?.count || 0
  return (
    <button onClick={onClick} className="btn-ghost relative !px-3 !py-2" aria-label={t('dir.bell', { n })} title={t('dir.bell', { n })}>
      <BellIcon size={16} />
      {n > 0 && <span className="absolute -right-2 -top-2 min-w-5 rounded-full bg-bad px-1 text-center text-[11px] font-bold leading-5 text-white ring-2 ring-bg">{n}</span>}
    </button>
  )
}
