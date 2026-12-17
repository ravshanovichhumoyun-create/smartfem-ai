import { CloudRain, Droplets, Thermometer, Wind } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import WeatherFx from './WeatherFx'

/** Jonli ob-havo kartasi: orqa fonda animatsiya, ustida oq matn. children — o'ng tomondagi blok (maslahat). */
export default function WeatherCard({ data, children }) {
  const { t } = useTranslation()
  const w = data?.weather
  return (
    <div className="relative grid gap-5 overflow-hidden rounded-2xl p-6 text-white shadow-md shadow-forest/20 md:grid-cols-2">
      <WeatherFx code={w?.weather_code} isDay={w ? w.is_day !== false : true} />
      <div className="relative">
        <p className="text-sm font-semibold text-white/85">{data.district_name}, {data.region_name}</p>
        {w ? (
          <>
            <p className="mt-2 text-6xl font-extrabold leading-none drop-shadow">{Math.round(w.temperature_c)}°</p>
            <p className="mt-2 font-semibold drop-shadow">{t(`weather.${w.condition}`, { defaultValue: w.condition })}</p>
            <div className="mt-4 flex flex-wrap gap-x-4 gap-y-1 text-sm text-white/90">
              <span className="flex items-center gap-1"><Thermometer size={14} />{Math.round(w.today.t_min)}…{Math.round(w.today.t_max)}°</span>
              <span className="flex items-center gap-1"><Droplets size={14} />{w.humidity}%</span>
              <span className="flex items-center gap-1"><Wind size={14} />{w.wind_ms} m/s</span>
              <span className="flex items-center gap-1"><CloudRain size={14} />{w.rain_next_48h_mm} mm</span>
            </div>
          </>
        ) : <p className="mt-2 text-sm text-white/85">{t('today.noWeather')}</p>}
      </div>
      <div className="relative rounded-xl bg-black/25 p-5 backdrop-blur-sm">{children}</div>
    </div>
  )
}
