import { useMemo } from 'react'

/** WMO kodi -> animatsiya turi. */
export function kindOf(code) {
  if (code == null) return 'clear'
  if (code <= 1) return 'clear'
  if (code === 2) return 'partly'
  if (code === 3) return 'cloudy'
  if (code === 45 || code === 48) return 'fog'
  if (code >= 95) return 'thunder'
  if ((code >= 71 && code <= 77) || code === 85 || code === 86) return 'snow'
  if ((code >= 51 && code <= 67) || (code >= 80 && code <= 82)) return 'rain'
  return 'cloudy'
}

// [kunduz, tun] gradientlar. Matn oq: to'q-o'rta ranglar.
const SKY = {
  clear: ['linear-gradient(160deg,#2E7CC4 0%,#4C97D8 55%,#E3A94B 130%)', 'linear-gradient(160deg,#0A1736,#17305E)'],
  partly: ['linear-gradient(160deg,#3B82C4,#7FB0DC)', 'linear-gradient(160deg,#0C1A3A,#1E3566)'],
  cloudy: ['linear-gradient(160deg,#5E7A95,#8EA3B8)', 'linear-gradient(160deg,#141E33,#2A3855)'],
  rain: ['linear-gradient(160deg,#37506B,#5C7692)', 'linear-gradient(160deg,#0D1626,#22314A)'],
  snow: ['linear-gradient(160deg,#6F8AA6,#A9BDD0)', 'linear-gradient(160deg,#18233A,#34466A)'],
  fog: ['linear-gradient(160deg,#7C8E9A,#A9B6BE)', 'linear-gradient(160deg,#1C2638,#37445A)'],
  thunder: ['linear-gradient(160deg,#2B3A55,#4B5C7A)', 'linear-gradient(160deg,#0A1020,#1D2740)'],
}
const rnd = (i, m) => ((i * 7919 + 13) % m) / m // deterministik "tasodifiy"

/** Ob-havo kartasi orqa foni: weather_code va kunduz/tunga qarab yengil CSS animatsiya (canvas yo'q, ~30 element). */
export default function WeatherFx({ code, isDay = true, className = '' }) {
  const kind = kindOf(code)
  const items = useMemo(() => {
    const n = kind === 'rain' || kind === 'thunder' ? 26 : kind === 'snow' ? 20 : 0
    return Array.from({ length: n }, (_, i) => ({ left: `${rnd(i + 1, 97) * 100}%`, delay: `${-rnd(i + 5, 53) * 5}s`,
      dur: kind === 'snow' ? `${6 + rnd(i, 7) * 5}s` : `${0.7 + rnd(i, 5) * 0.5}s`, size: 3 + rnd(i, 4) * 4 }))
  }, [kind])
  const stars = useMemo(() => Array.from({ length: 22 }, (_, i) => ({ left: `${rnd(i + 3, 89) * 100}%`, top: `${rnd(i + 9, 61) * 70}%`, delay: `${-rnd(i, 11) * 3}s` })), [])
  const night = !isDay
  const cloudy = ['partly', 'cloudy', 'rain', 'thunder', 'snow'].includes(kind)

  return (
    <div className={`wx ${night ? 'wx-dark' : ''} ${className}`} style={{ background: SKY[kind][night ? 1 : 0] }} aria-hidden="true">
      {night && ['clear', 'partly', 'fog'].includes(kind) && stars.map((s, i) => <i key={i} className="wx-star" style={{ left: s.left, top: s.top, animationDelay: s.delay }} />)}
      {kind === 'clear' || kind === 'partly' ? (night ? <i className="wx-moon" /> : <><i className="wx-rays" /><i className="wx-sun" /></>) : null}
      {cloudy && (
        <>
          <i className="wx-cloud" style={{ top: '3%', width: '34%', animationDuration: '46s', animationDelay: '-12s' }} />
          <i className="wx-cloud" style={{ top: '70%', width: '26%', animationDuration: '62s', animationDelay: '-40s', opacity: 0.8 }} />
          {kind !== 'partly' && <i className="wx-cloud" style={{ top: '84%', width: '44%', animationDuration: '54s', animationDelay: '-30s' }} />}
        </>
      )}
      {kind === 'fog' && [8, 34, 60].map((t, i) => <i key={t} className="wx-fog" style={{ top: `${t}%`, animationDelay: `${-i * 3}s` }} />)}
      {(kind === 'rain' || kind === 'thunder') && items.map((d, i) => <i key={i} className="wx-drop" style={{ left: d.left, animationDelay: d.delay, animationDuration: d.dur }} />)}
      {kind === 'snow' && items.map((d, i) => <i key={i} className="wx-flake" style={{ left: d.left, width: d.size, height: d.size, animationDelay: d.delay, animationDuration: d.dur }} />)}
      {kind === 'thunder' && <i className="wx-flash" />}
      <div className="absolute inset-0 bg-gradient-to-t from-black/25 to-transparent" />
    </div>
  )
}
