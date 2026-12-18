import { useState } from 'react'
import { Download, FileCheck2, FileText, MapPin, Undo2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { api } from '../../api'
import { usePoll } from '../../hooks'
import { useGov } from '../../gov/GovScope'
import { ErrorNote } from '../../components/ui'
import { Head, Stats, UnitTable } from './bits'

/** Hisobotlar: holatlar hududlar bo'yicha va tasdiqlanganlarini Agroportal CSV da yuklash (moliyasiz). */
export default function GovReports() {
  const { t } = useTranslation()
  const { url } = useGov()
  const [period, setPeriod] = useState('')
  const [err, setErr] = useState('')
  const { data, error } = usePoll(url('/api/gov/reports'))
  const st = data?.status
  const download = () => { setErr(''); api.download(url('/api/gov/reports/export', period ? `period=${period}` : ''), 'agroportal.csv').catch((e) => setErr(e.message)) }
  return (
    <div className="space-y-6">
      <Head icon={FileText} title={t('gov.rep.title')}>
        <div className="flex flex-wrap items-center gap-2">
          <select className="input !w-auto" value={period} onChange={(e) => setPeriod(e.target.value)} aria-label={t('gov.rep.period')}>
            <option value="">{t('gov.rep.allPeriods')}</option>
            {data?.periods.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
          <button className="btn-accent" onClick={download}><Download size={16} />{t('gov.rep.csv')}</button>
        </div>
      </Head>
      <ErrorNote text={error || err} />
      <Stats loading={!data} items={[[t('gov.rep.total'), data?.total, FileText], [t('gov.rep.submitted'), st?.submitted, FileText], [t('gov.rep.approved'), st?.approved, FileCheck2], [t('gov.rep.returned'), st?.returned, Undo2]]} />
      <UnitTable title={t('gov.byUnit')} data={data} emptyIcon={MapPin}
        cols={[['total', t('gov.rep.total')], ['submitted', t('gov.rep.submitted')], ['approved', t('gov.rep.approved')], ['returned', t('gov.rep.returned')]]} />
    </div>
  )
}
