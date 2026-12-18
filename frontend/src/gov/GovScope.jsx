import { createContext, useCallback, useContext, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import { usePoll } from '../hooks'
import { useAuth } from '../auth'

const Ctx = createContext(null)
/** Joriy hudud filtri: { qs, regionId, districtId, setRegion, setDistrict, tab, setTab, options, url }. */
export const useGov = () => useContext(Ctx)

/** Viloyat/tuman filtri URL da saqlanadi (?region=&district=&tab=). Viloyat xodimida viloyat tanlovi yo'q. */
export function GovScopeProvider({ children }) {
  const { auth } = useAuth()
  const [params, setParams] = useSearchParams()
  const options = usePoll('/api/gov/scope', 60000).data
  const isRegion = auth?.role === 'REGION'
  const regionId = isRegion ? '' : params.get('region') || ''
  const districtId = params.get('district') || ''
  const tab = params.get('tab') || 'overview'

  const patch = useCallback((changes) => {
    const next = new URLSearchParams(params)
    Object.entries(changes).forEach(([k, v]) => (v ? next.set(k, v) : next.delete(k)))
    setParams(next, { replace: true })
  }, [params, setParams])

  const value = useMemo(() => {
    const q = new URLSearchParams()
    if (regionId) q.set('region_id', regionId)
    if (districtId) q.set('district_id', districtId)
    const qs = q.toString()
    const districts = (options?.districts || []).filter((d) => !regionId || String(d.region_id) === regionId)
    return {
      qs: qs ? `?${qs}` : '', regionId, districtId, tab, options, districts, isRegion,
      /** Yo'lga filtrni qo'shadi: url('/api/gov/x', 'period=live') */
      url: (path, extra = '') => `${path}?${[qs, extra].filter(Boolean).join('&')}`,
      setTab: (id) => patch({ tab: id === 'overview' ? '' : id }),
      setRegion: (id) => patch({ region: id, district: '' }),
      setDistrict: (id) => {
        const d = options?.districts.find((x) => String(x.id) === id)
        patch({ district: id, region: id && d && !isRegion ? String(d.region_id) : regionId })
      },
    }
  }, [regionId, districtId, tab, options, isRegion, patch])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
