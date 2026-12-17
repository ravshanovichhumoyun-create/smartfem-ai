import { useEffect, useState } from 'react'
import { ImageOff } from 'lucide-react'
import { getAuth } from '../api'

/** Token talab qiladigan rasm: fetch bilan olib, brauzerda ko'rsatadi (<img> sarlavha yubora olmaydi). */
export default function AuthImage({ src, alt, className = '' }) {
  const [url, setUrl] = useState(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let alive = true
    let objectUrl = null
    setUrl(null); setFailed(false)
    fetch(src, { headers: { Authorization: `Bearer ${getAuth()?.token}` } })
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error('rasm'))))
      .then((b) => { objectUrl = URL.createObjectURL(b); if (alive) setUrl(objectUrl) })
      .catch(() => alive && setFailed(true))
    return () => { alive = false; if (objectUrl) URL.revokeObjectURL(objectUrl) }
  }, [src])

  if (failed) return <div className={`grid place-items-center bg-ink/5 text-muted ${className}`}><ImageOff size={22} /></div>
  if (!url) return <div className={`animate-pulse bg-ink/5 motion-reduce:animate-none ${className}`} />
  return <img src={url} alt={alt} className={`object-cover ${className}`} />
}
