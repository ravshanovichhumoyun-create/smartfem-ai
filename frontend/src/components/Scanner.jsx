import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'

/** Tahlil paytida rasm ustida: yorug' yashil chiziq (glow) yuqoridan pastga va qaytib yuradi, orqasida yengil to'r,
 * burchaklarda skaner ramkasi. Matn bosqichma-bosqich o'zgaradi. Harakatni kamaytirish yoqilgan bo'lsa chiziq qotadi. */
export default function Scanner({ file, className = 'h-56' }) {
  const { t } = useTranslation()
  const [url, setUrl] = useState(null)
  const [step, setStep] = useState(0)
  useEffect(() => {
    if (!file) return undefined
    const u = URL.createObjectURL(file)
    setUrl(u)
    return () => URL.revokeObjectURL(u)
  }, [file])
  useEffect(() => {
    const timer = setInterval(() => setStep((s) => Math.min(s + 1, 2)), 2200)
    return () => clearInterval(timer)
  }, [])
  return (
    <div className={`relative w-full overflow-hidden rounded-2xl bg-forest/90 ${className}`}>
      {url && <img src={url} alt="" className="h-full w-full object-cover opacity-85" />}
      <div className="scan-grid" />
      <div className="scan-bar" />
      {['left-3 top-3 border-l-2 border-t-2', 'right-3 top-3 border-r-2 border-t-2', 'bottom-3 left-3 border-b-2 border-l-2', 'bottom-3 right-3 border-b-2 border-r-2']
        .map((c) => <i key={c} className={`absolute h-7 w-7 rounded-sm border-[#6EE7A8] ${c}`} />)}
      <p className="absolute inset-x-0 bottom-3 mx-auto w-fit rounded-full bg-black/55 px-3 py-1 text-xs font-semibold text-white" aria-live="polite">{t(`doctor.step${step + 1}`)}</p>
    </div>
  )
}
