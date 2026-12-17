import { Building2, Globe, Mail, MapPin, Monitor, Moon, ShieldCheck, Sun } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../../auth'
import { LANGS, setLanguage } from '../../i18n'
import { useTheme } from '../../theme'
import Reveal from '../../components/Reveal'
import Segmented from '../../components/Segmented'
import { Skeleton } from '../../components/ui'

/** Bir qator: ikonka + yorliq + qiymat. */
function Item({ icon: Icon, label, children }) {
  return (
    <div className="flex items-start gap-3 text-sm">
      <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-primary-light text-brand"><Icon size={17} /></span>
      <div className="min-w-0"><p className="text-xs text-muted">{label}</p><div className="break-words font-semibold">{children}</div></div>
    </div>
  )
}

/** Xodim profili va sozlamalari: til (uz/ru/en) va qorong'i rejim. */
export default function StaffProfile() {
  const { t, i18n } = useTranslation()
  const { me } = useAuth()
  const { mode, setMode } = useTheme()
  return (
    <div className="space-y-6">
      <h1 className="text-2xl">{t('profile.title')}</h1>
      <Reveal inView={false} className="card space-y-5">
        {!me ? <Skeleton className="h-32" /> : (
          <>
            <h2 className="truncate text-xl">{me.full_name}</h2>
            <div className="grid gap-5 sm:grid-cols-2">
              <Item icon={Mail} label="Email">{me.email}</Item>
              <Item icon={ShieldCheck} label={t('dp.role')}>{t('panel.district')}</Item>
              <Item icon={Building2} label={t('profile.district')}>{me.district_name}</Item>
              <Item icon={MapPin} label={t('profile.region')}>{me.region_name}</Item>
            </div>
          </>
        )}
      </Reveal>
      <Reveal inView={false} className="card space-y-6">
        <h2 className="text-lg">{t('settings.title')}</h2>
        <Segmented label={t('settings.language')} icon={Globe} value={i18n.resolvedLanguage} onChange={setLanguage}
          options={LANGS.map((l) => ({ value: l.code, label: l.label }))} />
        <Segmented label={t('settings.theme')} icon={Moon} value={mode} onChange={setMode}
          options={[{ value: 'light', label: t('settings.light'), icon: Sun }, { value: 'dark', label: t('settings.dark'), icon: Moon }, { value: 'system', label: t('settings.system'), icon: Monitor }]} />
      </Reveal>
    </div>
  )
}
