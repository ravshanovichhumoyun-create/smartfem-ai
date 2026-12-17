import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Send, CheckCircle2 } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import Logo from '../components/Logo'
import LangSwitch from '../components/LangSwitch'
import Reveal from '../components/Reveal'
import { ErrorNote } from '../components/ui'
import { api } from '../api'
import { tr } from '../i18n'

const TYPES = ['fermer', "dehqon xo'jaligi", 'tomorqa']

/** Yangi fermer ro'yxatdan o'tishi. Keyin raqam bot orqali tasdiqlanadi. */
export default function Register() {
  const { t } = useTranslation()
  const [form, setForm] = useState({ phone: '+998', full_name: '', farm_name: '', region_id: '', district_id: '', producer_type: 'fermer' })
  const [regions, setRegions] = useState([])
  const [districts, setDistricts] = useState([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState(null)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  useEffect(() => { api.get('/api/regions').then(setRegions).catch((e) => setError(e.message)) }, [])
  useEffect(() => {
    setDistricts([])
    if (form.region_id) api.get(`/api/districts?region_id=${form.region_id}`).then(setDistricts).catch((e) => setError(e.message))
  }, [form.region_id])

  const submit = async (e) => {
    e.preventDefault()
    setError(''); setBusy(true)
    try {
      const { phone, full_name, farm_name, district_id, producer_type } = form
      setResult(await api.post('/api/auth/register', { phone, full_name, farm_name: farm_name || null, district_id: Number(district_id), producer_type }, { auth: false }))
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  return (
    <div className="grid min-h-screen place-items-center px-4 py-10">
      <Reveal inView={false} className="w-full max-w-md space-y-6">
        <div className="flex items-center justify-between gap-3"><Logo /><LangSwitch /></div>
        <div className="card">
          {result ? (
            <div className="space-y-4 text-center">
              <CheckCircle2 className="mx-auto text-ok" size={40} />
              <h1 className="text-2xl">{t('auth.done')}</h1>
              <p className="text-sm text-muted">{result.message}</p>
              {result.bot_url && <a href={result.bot_url} target="_blank" rel="noreferrer" className="btn-primary"><Send size={16} /> {t('auth.openBot')}</a>}
              <p><Link to="/login" className="text-sm font-semibold text-brand">{t('auth.loginPage')}</Link></p>
            </div>
          ) : (
            <form onSubmit={submit} className="space-y-4">
              <h1 className="text-2xl">{t('auth.register')}</h1>
              <div><label className="label" htmlFor="name">{t('auth.fullName')}</label><input id="name" required minLength={2} className="input" value={form.full_name} onChange={set('full_name')} /></div>
              <div><label className="label" htmlFor="phone">{t('auth.phone')}</label><input id="phone" required type="tel" className="input" value={form.phone} onChange={set('phone')} /></div>
              <div><label className="label" htmlFor="farm">{t('auth.farm')}</label><input id="farm" className="input" value={form.farm_name} onChange={set('farm_name')} /></div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div><label className="label" htmlFor="region">{t('auth.region')}</label>
                  <select id="region" required className="input" value={form.region_id} onChange={(e) => setForm({ ...form, region_id: e.target.value, district_id: '' })}>
                    <option value="">{t('common.choose')}</option>{regions.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
                  </select></div>
                <div><label className="label" htmlFor="district">{t('auth.district')}</label>
                  <select id="district" required className="input" value={form.district_id} onChange={set('district_id')} disabled={!districts.length}>
                    <option value="">{t('common.choose')}</option>{districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                  </select></div>
              </div>
              <div><label className="label" htmlFor="type">{t('auth.type')}</label>
                <select id="type" className="input" value={form.producer_type} onChange={set('producer_type')}>{TYPES.map((x) => <option key={x} value={x}>{tr('producer', x)}</option>)}</select></div>
              <ErrorNote text={error} />
              <button className="btn-primary w-full" disabled={busy}>{t('auth.register')}</button>
            </form>
          )}
        </div>
        {!result && <p className="text-center text-sm text-muted">{t('auth.haveAccount')} <Link to="/login" className="font-semibold text-brand">{t('auth.login')}</Link></p>}
      </Reveal>
    </div>
  )
}
