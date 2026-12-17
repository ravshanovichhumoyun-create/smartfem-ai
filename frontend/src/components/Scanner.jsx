import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'

/** Tahlil paytida rasm ustida yurib turuvchi skaner chizig'i (harakatni kamaytirish yoqilgan bo'lsa, chiziq qotib turadi). */
export default function Scanner({ file, className = 'h-56' }) {
  const { t } = useTranslation()
  const [url, setUrl] = useState(null)
  useEffect(() => {
    if (!file) return undefined
    const u = URL.createObjectURL(file)
    setUrl(u)
    return () => URL.revokeObjectURL(u)
  }, [file])
  return (
    <div className={`relative w-full overflow-hidden rounded-2xl bg-forest/90 ${className}`}>
      {url && <img src={url} alt="" className="h-full w-full object-cover opacity-80" />}
      <div className="scan-line absolute inset-x-0 h-16 bg-gradient-to-b from-transparent via-primary/40 to-transparent" />
      {['left-3 top-3 border-l-2 border-t-2', 'right-3 top-3 border-r-2 border-t-2', 'bottom-3 left-3 border-b-2 border-l-2', 'bottom-3 right-3 border-b-2 border-r-2']
        .map((c) => <i key={c} className={`absolute h-6 w-6 rounded-sm border-accent ${c}`} />)}
      <p className="absolute inset-x-0 bottom-3 text-center text-xs font-semibold text-white drop-shadow">{t('doctor.analyzing')}</p>
    </div>
  )
}
