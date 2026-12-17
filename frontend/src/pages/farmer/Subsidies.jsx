import { useState } from 'react'
import { BadgeCheck, Droplets, Fuel, Sprout, Wallet } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { dateTime } from '../../format'
import FormModal, { Row } from '../../components/FormModal'
import Reveal from '../../components/Reveal'
import SubsidyStatus from '../../components/SubsidyStatus'
import { DemoNote, Empty, ErrorNote, Skeleton } from '../../components/ui'

const ICON = { water: Droplets, diesel: Fuel, seed: Sprout }

/** Ariza formasi: gektar + izoh. */
function ApplyForm({ id, program, onClose, onSaved }) {
  const { t } = useTranslation()
  const [ha, setHa] = useState('')
  const [note, setNote] = useState('')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    if (!(Number(ha) > 0)) return setErr(t('survey.haError'))
    setErr(''); setBusy(true)
    try {
      await api.post(`/api/farmers/${id}/subsidies`, { program_id: program.id, area_ha: Number(ha), note: note.trim() || null }, { ok: 'toast.sent' })
      onSaved()
    } catch (x) { setErr(x.message); setBusy(false) }
  }
  return (
    <FormModal title={t(`subsidy.p_${program.code}`, { defaultValue: program.name })} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Row label={t('survey.area')}><input type="number" min="0.1" step="0.1" required className="input" value={ha} onChange={(e) => setHa(e.target.value)} /></Row>
        <Row label={t('subsidy.note')}><input className="input" maxLength={500} placeholder={t('common.optional')} value={note} onChange={(e) => setNote(e.target.value)} /></Row>
        <ErrorNote text={err} />
        <DemoNote />
        <button className="btn-primary w-full" disabled={busy}>{t('subsidy.apply')}</button>
      </form>
    </FormModal>
  )
}

/** Fermer: subsidiya dasturlari va "Arizalarim". */
export default function Subsidies({ id }) {
  const { t } = useTranslation()
  const { data, error, reload } = usePoll(`/api/farmers/${id}/subsidies`)
  const [program, setProgram] = useState(null)
  const name = (code, fallback) => t(`subsidy.p_${code}`, { defaultValue: fallback })

  return (
    <div className="space-y-6">
      <h2 className="text-lg font-bold">{t('subsidy.title')}</h2>
      <DemoNote />
      <ErrorNote text={error} />
      {!data ? <Skeleton className="h-40" /> : (
        <>
          <div className="grid gap-6 sm:grid-cols-3">
            {data.programs.map((p, i) => {
              const Icon = ICON[p.code] || Wallet
              return (
                <Reveal key={p.id} delay={i * 0.04} inView={false} className="card flex flex-col">
                  <span className="icon-chip h-11 w-11"><Icon size={22} /></span>
                  <p className="mt-3 font-bold">{name(p.code, p.name)}</p>
                  <p className="mt-1 flex-1 text-sm text-muted">{t(`subsidy.d_${p.code}`, { defaultValue: p.description })}</p>
                  {p.eligible && <p className="mt-3 flex items-center gap-1 text-sm font-semibold text-ok"><BadgeCheck size={16} />{t('subsidy.fits')}</p>}
                  <button className="btn-primary mt-4" onClick={() => setProgram(p)}>{t('subsidy.apply')}</button>
                </Reveal>
              )
            })}
          </div>
          <div className="card">
            <h3 className="text-base">{t('subsidy.mine')}</h3>
            {data.applications.length === 0 ? <Empty icon={Wallet} text={t('subsidy.emptyMine')} /> : (
              <ul className="mt-4 divide-y divide-ink/5">
                {data.applications.map((a) => (
                  <li key={a.id} className="space-y-2 py-3 text-sm">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="font-semibold">{name(a.program_code, a.program_name)} · {a.area_ha} {t('common.ga')}</p>
                      <span className="text-xs text-muted">{dateTime(a.created_at)}</span>
                    </div>
                    <SubsidyStatus status={a.status} />
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}
      {program && <ApplyForm id={id} program={program} onClose={() => setProgram(null)} onSaved={() => { setProgram(null); reload() }} />}
    </div>
  )
}
