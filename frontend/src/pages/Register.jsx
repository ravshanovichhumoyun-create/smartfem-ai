import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Send, CheckCircle2 } from 'lucide-react'
import Logo from '../components/Logo'
import Reveal from '../components/Reveal'
import { ErrorNote } from '../components/ui'
import { api } from '../api'

const TYPES = ['fermer', "dehqon xo'jaligi", 'tomorqa']

/** Yangi fermer ro'yxatdan o'tishi. Keyin raqam bot orqali tasdiqlanadi. */
export default function Register() {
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
        <div className="text-center"><Logo /></div>
        <div className="card">
          {result ? (
            <div className="space-y-4 text-center">
              <CheckCircle2 className="mx-auto text-ok" size={40} />
              <h1 className="text-2xl">Tayyor</h1>
              <p className="text-sm text-muted">{result.message}</p>
              {result.bot_url && <a href={result.bot_url} target="_blank" rel="noreferrer" className="btn-primary"><Send size={16} /> Botni ochish</a>}
              <p><Link to="/login" className="text-sm font-semibold text-primary">Kirish sahifasi</Link></p>
            </div>
          ) : (
            <form onSubmit={submit} className="space-y-4">
              <h1 className="text-2xl">Ro'yxatdan o'tish</h1>
              <div><label className="label" htmlFor="name">Ism familiya</label><input id="name" required minLength={2} className="input" value={form.full_name} onChange={set('full_name')} /></div>
              <div><label className="label" htmlFor="phone">Telefon raqam</label><input id="phone" required type="tel" className="input" value={form.phone} onChange={set('phone')} /></div>
              <div><label className="label" htmlFor="farm">Xo'jalik nomi</label><input id="farm" className="input" value={form.farm_name} onChange={set('farm_name')} /></div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div><label className="label" htmlFor="region">Viloyat</label>
                  <select id="region" required className="input" value={form.region_id} onChange={(e) => setForm({ ...form, region_id: e.target.value, district_id: '' })}>
                    <option value="">Tanlang</option>{regions.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
                  </select></div>
                <div><label className="label" htmlFor="district">Tuman</label>
                  <select id="district" required className="input" value={form.district_id} onChange={set('district_id')} disabled={!districts.length}>
                    <option value="">Tanlang</option>{districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                  </select></div>
              </div>
              <div><label className="label" htmlFor="type">Turi</label>
                <select id="type" className="input" value={form.producer_type} onChange={set('producer_type')}>{TYPES.map((t) => <option key={t}>{t}</option>)}</select></div>
              <ErrorNote text={error} />
              <button className="btn-primary w-full" disabled={busy}>Ro'yxatdan o'tish</button>
            </form>
          )}
        </div>
        {!result && <p className="text-center text-sm text-muted">Akkaunt bormi? <Link to="/login" className="font-semibold text-primary">Kirish</Link></p>}
      </Reveal>
    </div>
  )
}
